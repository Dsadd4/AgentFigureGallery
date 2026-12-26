"""Self-evolving visual taste memory engine for AgentFigureGallery.

Turns human like / reject / select choices, lightweight reason tags, and post-plot
figure verdicts (approve / revise) into a continuously evolving taste profile:

  1. User-scoped persistent storage under ~/.agentfiguregallery/ (overridable via
     AFG_PROFILE_DIR), decoupled from git so `git pull` never conflicts with memory.
  2. Online metadata + lightweight Pillow visual-feature preference learning that
     generalizes across unseen candidates in the 16k+ public pool.
  3. Automatic distillation into a versioned LIVING_STYLE_GUIDE.md (Gen N) that
     coding agents read before writing plotting code.
  4. Post-plot feedback loop (`approve` -> personal approved anchor gallery;
     `revise` -> persistent anti-pattern rules).
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .taxonomy import candidate_facets

_PROFILE_LOCK = threading.RLock()
_LOCK_DEPTH = threading.local()


@contextmanager
def _profile_lock(root: Path | None = None) -> Iterator[None]:
    """Re-entrant thread + cross-process lock protecting ~/.agentfiguregallery/ RMW cycles."""
    depth = getattr(_LOCK_DEPTH, "count", 0)
    with _PROFILE_LOCK:
        if depth > 0:
            _LOCK_DEPTH.count = depth + 1
            try:
                yield
            finally:
                _LOCK_DEPTH.count = depth
            return

        lock_path = profile_dir(root) / ".profile.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        handle = lock_path.open("a+b")
        locked_mode = ""
        try:
            # Ensure lock file has at least 1 byte so Windows msvcrt region locking never hits EOF
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\x00")
                handle.flush()
            try:
                import fcntl  # POSIX cross-process lock
            except ImportError:
                fcntl = None  # type: ignore[assignment]

            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
                locked_mode = "fcntl"
            else:
                import msvcrt  # Windows cross-process lock (fail closed on operational error)

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
                locked_mode = "msvcrt"

            _LOCK_DEPTH.count = 1
            try:
                yield
            finally:
                _LOCK_DEPTH.count = 0
                if locked_mode == "fcntl" and fcntl is not None:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                elif locked_mode == "msvcrt":
                    import msvcrt

                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        finally:
            handle.close()


POSITIVE_REASON_TAGS: dict[str, str] = {
    "clean_palette": "Prefer low-saturation, publication-grade color palettes with clear semantic roles.",
    "high_density": "Prefer high information density with rich real data rather than sparse filler panels.",
    "clear_hierarchy": "Maintain a strong visual anchor panel and subordinate supporting panels.",
    "zoom_detail": "Include overview-to-zoom insets with crisp leader lines where fine structure matters.",
    "direct_labels": "Use clean direct labels instead of bulky boxed legends that crowd the plot.",
    "compact_layout": "Use balanced multi-panel spacing with aligned panel letters and tight margins.",
}

NEGATIVE_REASON_TAGS: dict[str, str] = {
    "harsh_colors": "Avoid harsh default/rainbow color schemes and clashing high-saturation fills.",
    "too_sparse": "Avoid sparse panels with excessive empty whitespace or oversized bars for few numbers.",
    "cluttered": "Avoid overcrowded overlays, redundant callouts, or tangled visual elements.",
    "label_overlap": "Never allow text labels, tick labels, or legends to collide with points, lines, or borders.",
    "heavy_grid": "Avoid heavy background gridlines, dark bar outlines, and boxed legend frames.",
    "monotone_style": "Avoid repeating the same chart type across consecutive panels or rows.",
}

ALL_REASON_TAGS: dict[str, str] = {**POSITIVE_REASON_TAGS, **NEGATIVE_REASON_TAGS}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def profile_dir(root: Path | None = None) -> Path:
    """Return persistent user profile directory outside the git repo."""
    del root
    override = os.environ.get("AFG_PROFILE_DIR", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return (Path.home() / ".agentfiguregallery").resolve()


def preferences_file(root: Path | None = None) -> Path:
    return profile_dir(root) / "preferences.json"


def taste_profile_file(root: Path | None = None) -> Path:
    return profile_dir(root) / "taste_profile.json"


def living_style_guide_file(root: Path | None = None) -> Path:
    return profile_dir(root) / "LIVING_STYLE_GUIDE.md"


def taste_tokens_file(root: Path | None = None) -> Path:
    return profile_dir(root) / "taste_tokens.json"


def visual_cache_file(root: Path | None = None) -> Path:
    return profile_dir(root) / "visual_features_cache.json"


def approved_gallery_dir(root: Path | None = None) -> Path:
    return profile_dir(root) / "approved_gallery"


def _is_under(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _read_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return json.loads(json.dumps(default))
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        # Preserve corrupt file before falling back so history is never silently wiped
        try:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            backup = path.with_suffix(f"{path.suffix}.corrupt.{stamp}")
            if not backup.exists():
                shutil.copy2(path, backup)
        except OSError:
            pass
        return json.loads(json.dumps(default))


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    _atomic_write_text(path, json.dumps(payload, indent=2, ensure_ascii=True) + "\n")


def initial_preferences() -> dict[str, Any]:
    return {
        "schema_version": "agentfiguregallery.reference_global_preferences.v2",
        "scope": {"level": "global"},
        "liked": [],
        "rejected": [],
        "items": {},
        "notes": {},
        "tags": {},
        "updated_at": utc_now(),
    }


def initial_taste_profile() -> dict[str, Any]:
    return {
        "schema_version": "agentfiguregallery.taste_profile.v1",
        "generation": 1,
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "stats": {
            "total_likes": 0,
            "total_rejects": 0,
            "total_selects": 0,
            "total_signals": 0,
            "user_interactions": 0,
            "approved_figures": 0,
            "revise_events": 0,
        },
        "source_weights": {},
        "library_weights": {},
        "facet_weights": {},
        "plot_type_counts": {},
        "positive_tag_counts": {},
        "negative_tag_counts": {},
        "visual_memory": {
            "liked_count": 0,
            "liked_sum": {"white_ratio": 0.0, "mean_saturation": 0.0, "ink_density": 0.0, "dark_ratio": 0.0},
            "rejected_count": 0,
            "rejected_sum": {"white_ratio": 0.0, "mean_saturation": 0.0, "ink_density": 0.0, "dark_ratio": 0.0},
        },
        "anti_patterns": [],
        "approved_anchors": [],
        "recent_events": [],
    }


def ensure_migrated_preferences(root: Path) -> Path:
    """Migrate legacy repo-local data/reference_global_preferences.json once into ~/.agentfiguregallery/."""
    target = preferences_file(root)
    if target.exists():
        return target
    legacy = root / "data" / "reference_global_preferences.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    if legacy.exists():
        data = _read_json(legacy, initial_preferences())
        data.setdefault("liked", [])
        data.setdefault("rejected", [])
        data.setdefault("items", {})
        data.setdefault("notes", {})
        data.setdefault("tags", {})
        _write_json(target, data)
    else:
        _write_json(target, initial_preferences())
    return target


def load_user_preferences(root: Path) -> dict[str, Any]:
    with _profile_lock(root):
        path = ensure_migrated_preferences(root)
        prefs = _read_json(path, initial_preferences())
        prefs.setdefault("liked", [])
        prefs.setdefault("rejected", [])
        prefs.setdefault("items", {})
        prefs.setdefault("notes", {})
        prefs.setdefault("tags", {})
        return prefs


def save_user_preferences(root: Path, prefs: dict[str, Any]) -> None:
    with _profile_lock(root):
        prefs["updated_at"] = utc_now()
        _write_json(preferences_file(root), prefs)


def _clamp(value: float, low: float = -12.0, high: float = 15.0) -> float:
    return max(low, min(high, round(value, 4)))


def extract_visual_signature(root: Path, candidate: dict[str, Any], cache: dict[str, Any] | None = None) -> dict[str, float] | None:
    """Compute a fast, deterministic 4D visual signature for a candidate preview using Pillow."""
    raw_path = candidate.get("preview_path") or candidate.get("preview_path_rel")
    if not raw_path:
        return None
    path = Path(str(raw_path))
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    if not (_is_under(path, root) or _is_under(path, profile_dir(root))):
        return None
    if not path.exists() or not path.is_file():
        return None
    try:
        stat = path.stat()
        cache_key = f"{path.as_posix()}:{stat.st_mtime_ns}:{stat.st_size}"
    except OSError:
        return None
    if cache is not None and cache_key in cache:
        return cache[cache_key]
    try:
        from PIL import Image
    except Exception:
        return None
    try:
        image = Image.open(path).convert("RGB")
        image.thumbnail((96, 96))
        pixels = list(image.getdata())
        total = max(1, len(pixels))
        white_count = 0
        dark_count = 0
        nonwhite_count = 0
        sat_sum = 0.0
        for r, g, b in pixels:
            gray = (r + g + b) / 3.0
            mx = max(r, g, b)
            mn = min(r, g, b)
            sat = (mx - mn) / 255.0
            if gray >= 242 and sat < 0.08:
                white_count += 1
            else:
                nonwhite_count += 1
                sat_sum += sat
            if gray < 28:
                dark_count += 1
        sig = {
            "white_ratio": round(white_count / total, 4),
            "mean_saturation": round(sat_sum / max(1, nonwhite_count), 4),
            "ink_density": round(nonwhite_count / total, 4),
            "dark_ratio": round(dark_count / total, 4),
        }
    except Exception:
        return None
    if cache is not None:
        cache[cache_key] = sig
    return sig


def _load_visual_cache(root: Path) -> dict[str, Any]:
    return _read_json(visual_cache_file(root), {})


def _save_visual_cache(root: Path, cache: dict[str, Any]) -> None:
    if len(cache) > 25000:
        # Keep cache bounded
        keys = list(cache.keys())[-20000:]
        cache = {k: cache[k] for k in keys}
    _write_json(visual_cache_file(root), cache)


def _update_visual_memory(profile: dict[str, Any], sig: dict[str, float] | None, positive: bool) -> None:
    if not sig:
        return
    vm = profile.setdefault(
        "visual_memory",
        {
            "liked_count": 0,
            "liked_sum": {"white_ratio": 0.0, "mean_saturation": 0.0, "ink_density": 0.0, "dark_ratio": 0.0},
            "rejected_count": 0,
            "rejected_sum": {"white_ratio": 0.0, "mean_saturation": 0.0, "ink_density": 0.0, "dark_ratio": 0.0},
        },
    )
    count_key = "liked_count" if positive else "rejected_count"
    sum_key = "liked_sum" if positive else "rejected_sum"
    vm[count_key] = int(vm.get(count_key, 0)) + 1
    sums = vm.setdefault(sum_key, {"white_ratio": 0.0, "mean_saturation": 0.0, "ink_density": 0.0, "dark_ratio": 0.0})
    for dim in ["white_ratio", "mean_saturation", "ink_density", "dark_ratio"]:
        sums[dim] = round(float(sums.get(dim, 0.0)) + float(sig.get(dim, 0.0)), 6)


def _visual_centroid(vm: dict[str, Any], positive: bool) -> dict[str, float] | None:
    count = int(vm.get("liked_count" if positive else "rejected_count", 0))
    if count < 2:
        return None
    sums = vm.get("liked_sum" if positive else "rejected_sum") or {}
    return {dim: float(sums.get(dim, 0.0)) / count for dim in ["white_ratio", "mean_saturation", "ink_density", "dark_ratio"]}


def _visual_distance(a: dict[str, float], b: dict[str, float]) -> float:
    dims = ["white_ratio", "mean_saturation", "ink_density", "dark_ratio"]
    return math.sqrt(sum((float(a.get(d, 0.0)) - float(b.get(d, 0.0))) ** 2 for d in dims) / len(dims))


def _upsert_anti_pattern(profile: dict[str, Any], rule: str, plot_type: str = "all", source: str = "feedback") -> None:
    clean = " ".join(rule.strip().split())
    if not clean:
        return
    patterns = profile.setdefault("anti_patterns", [])
    for entry in patterns:
        if entry.get("rule", "").lower() == clean.lower() and entry.get("plot_type", "all") == (plot_type or "all"):
            entry["count"] = int(entry.get("count", 1)) + 1
            entry["updated_at"] = utc_now()
            return
    patterns.append(
        {
            "rule": clean,
            "plot_type": plot_type or "all",
            "source": source,
            "count": 1,
            "updated_at": utc_now(),
        }
    )


def _bootstrap_profile_from_preferences(root: Path) -> dict[str, Any]:
    """Build an initial taste profile from any migrated preferences.json items."""
    profile = initial_taste_profile()
    prefs = load_user_preferences(root)
    liked_set = set(prefs.get("liked", []))
    rejected_set = set(prefs.get("rejected", []))
    items = prefs.get("items") or {}
    if not liked_set and not rejected_set:
        return profile

    cache = _load_visual_cache(root)
    cache_dirty = False
    for key, candidate in items.items():
        if not isinstance(candidate, dict):
            continue
        if key in liked_set:
            action = "global_like"
            delta = 2.0
            profile["stats"]["total_likes"] += 1
        elif key in rejected_set:
            action = "global_reject"
            delta = -2.0
            profile["stats"]["total_rejects"] += 1
        else:
            continue
        profile["stats"]["total_signals"] += 1
        _apply_candidate_weights(root, profile, candidate, delta, cache=cache, visual_positive=(delta > 0))
        cache_dirty = True
    if cache_dirty:
        _save_visual_cache(root, cache)
    profile["generation"] = 1
    return profile


def _apply_candidate_weights(
    root: Path,
    profile: dict[str, Any],
    candidate: dict[str, Any],
    delta: float,
    *,
    cache: dict[str, Any] | None = None,
    visual_positive: bool | None = None,
) -> None:
    source = str(candidate.get("source_repo") or candidate.get("repo") or "").strip()
    if source and source != "unknown":
        sw = profile.setdefault("source_weights", {})
        sw[source] = _clamp(float(sw.get(source, 0.0)) + delta)

    lw = profile.setdefault("library_weights", {})
    for lib in candidate.get("plot_libraries") or []:
        lib_name = str(lib).strip().lower()
        if lib_name:
            lw[lib_name] = _clamp(float(lw.get(lib_name, 0.0)) + delta * 0.6)

    fw = profile.setdefault("facet_weights", {})
    facets = candidate.get("facets") or candidate_facets(candidate)
    for facet_key, values in facets.items():
        if facet_key == "implementation_context":
            continue
        for value in values or []:
            token = f"{facet_key}:{value}"
            fw[token] = _clamp(float(fw.get(token, 0.0)) + delta * 0.5)

    plot_type = str(candidate.get("plot_type") or candidate.get("primary_plot_type") or candidate.get("last_seen_plot_type") or "")
    if plot_type:
        ptc = profile.setdefault("plot_type_counts", {})
        bucket = ptc.setdefault(plot_type, {"liked": 0, "rejected": 0})
        if delta > 0:
            bucket["liked"] = int(bucket.get("liked", 0)) + 1
        elif delta < 0:
            bucket["rejected"] = int(bucket.get("rejected", 0)) + 1

    if visual_positive is not None:
        sig = extract_visual_signature(root, candidate, cache=cache)
        _update_visual_memory(profile, sig, positive=visual_positive)


def peek_taste_profile(root: Path) -> dict[str, Any]:
    """Read-only view of the taste profile (never creates files or migrates state)."""
    path = taste_profile_file(root)
    if not path.exists():
        return initial_taste_profile()
    profile = _read_json(path, initial_taste_profile())
    base = initial_taste_profile()
    for key, val in base.items():
        profile.setdefault(key, val)
    for key, val in base["stats"].items():
        profile["stats"].setdefault(key, val)
    return profile


def load_taste_profile(root: Path) -> dict[str, Any]:
    with _profile_lock(root):
        path = taste_profile_file(root)
        if not path.exists():
            profile = _bootstrap_profile_from_preferences(root)
            _write_json(path, profile)
            write_living_style_guide(root, profile)
            return profile
        profile = _read_json(path, initial_taste_profile())
        base = initial_taste_profile()
        for key, val in base.items():
            profile.setdefault(key, val)
        for key, val in base["stats"].items():
            profile["stats"].setdefault(key, val)
        return profile


def save_taste_profile(root: Path, profile: dict[str, Any]) -> None:
    with _profile_lock(root):
        profile["updated_at"] = utc_now()
        _write_json(taste_profile_file(root), profile)


def record_preference_signal(
    root: Path,
    *,
    action: str,
    candidates: list[dict[str, Any]],
    tags: list[str] | None = None,
    note: str = "",
    plot_type: str = "",
) -> dict[str, Any]:
    """Update the online taste profile immediately when the human gives feedback."""
    action_deltas = {
        "select": 2.4,
        "global_like": 2.2,
        "like": 1.4,
        "reject": -1.4,
        "global_reject": -2.4,
    }
    if action not in action_deltas and not tags and not note.strip():
        return load_taste_profile(root)

    with _profile_lock(root):
        profile = load_taste_profile(root)
        delta = action_deltas.get(action, 0.0)
        cache = _load_visual_cache(root)
        cache_dirty = False

        for candidate in candidates:
            if delta != 0.0:
                _apply_candidate_weights(
                    root,
                    profile,
                    candidate,
                    delta,
                    cache=cache,
                    visual_positive=(delta > 0),
                )
                cache_dirty = True
                profile["stats"]["total_signals"] = int(profile["stats"].get("total_signals", 0)) + 1
                if action == "select":
                    profile["stats"]["total_selects"] = int(profile["stats"].get("total_selects", 0)) + 1
                    profile["stats"]["total_likes"] = int(profile["stats"].get("total_likes", 0)) + 1
                elif delta > 0:
                    profile["stats"]["total_likes"] = int(profile["stats"].get("total_likes", 0)) + 1
                elif delta < 0:
                    profile["stats"]["total_rejects"] = int(profile["stats"].get("total_rejects", 0)) + 1

        clean_tags = [str(t).strip().lower() for t in (tags or []) if str(t).strip()]
        for tag in clean_tags:
            if tag in POSITIVE_REASON_TAGS:
                pt = profile.setdefault("positive_tag_counts", {})
                pt[tag] = int(pt.get(tag, 0)) + 1
            elif tag in NEGATIVE_REASON_TAGS:
                nt = profile.setdefault("negative_tag_counts", {})
                nt[tag] = int(nt.get(tag, 0)) + 1
                _upsert_anti_pattern(profile, NEGATIVE_REASON_TAGS[tag], plot_type=plot_type or "all", source="tag")

        if note.strip() and action in {"reject", "global_reject"}:
            _upsert_anti_pattern(profile, note.strip(), plot_type=plot_type or "all", source="note")

        events = profile.setdefault("recent_events", [])
        events.append(
            {
                "timestamp": utc_now(),
                "action": action,
                "plot_type": plot_type,
                "candidate_ids": [c.get("candidate_id") for c in candidates[:5]],
                "tags": clean_tags,
                "note": note.strip()[:200],
            }
        )
        profile["recent_events"] = events[-50:]

        # Increment generation continuously using persistent user_interactions counter
        profile["stats"]["user_interactions"] = int(profile["stats"].get("user_interactions", 0)) + 1
        user_interactions = profile["stats"]["user_interactions"]
        expected_gen = (
            1
            + user_interactions // 5
            + int(profile["stats"].get("approved_figures", 0))
            + int(profile["stats"].get("revise_events", 0))
        )
        if expected_gen > int(profile.get("generation", 1)):
            profile["generation"] = expected_gen

        if cache_dirty:
            _save_visual_cache(root, cache)
        save_taste_profile(root, profile)
        write_living_style_guide(root, profile)
        return profile


def score_candidate_with_taste(
    root: Path,
    candidate: dict[str, Any],
    profile: dict[str, Any],
    *,
    visual_cache: dict[str, Any] | None = None,
    enable_visual: bool = True,
) -> tuple[float, list[str]]:
    """Generalize learned personal taste to any candidate (including unseen ones)."""
    boost = 0.0
    reasons: list[str] = []

    source = str(candidate.get("source_repo") or candidate.get("repo") or "").strip()
    sw = float((profile.get("source_weights") or {}).get(source, 0.0))
    if abs(sw) >= 0.5:
        contrib = max(-8.0, min(10.0, sw * 1.25))
        boost += contrib
        reasons.append(f"taste_source:{source}({contrib:+.1f})")

    lw = profile.get("library_weights") or {}
    lib_contrib = 0.0
    for lib in candidate.get("plot_libraries") or []:
        lib_contrib += float(lw.get(str(lib).strip().lower(), 0.0)) * 0.4
    if abs(lib_contrib) >= 0.5:
        lib_contrib = max(-4.0, min(4.0, lib_contrib))
        boost += lib_contrib
        reasons.append(f"taste_lib({lib_contrib:+.1f})")

    fw = profile.get("facet_weights") or {}
    facets = candidate.get("facets") or candidate_facets(candidate)
    facet_contrib = 0.0
    for facet_key, values in facets.items():
        if facet_key == "implementation_context":
            continue
        for value in values or []:
            facet_contrib += float(fw.get(f"{facet_key}:{value}", 0.0)) * 0.35
    if abs(facet_contrib) >= 0.5:
        facet_contrib = max(-5.0, min(6.0, facet_contrib))
        boost += facet_contrib
        reasons.append(f"taste_facet({facet_contrib:+.1f})")

    if enable_visual:
        vm = profile.get("visual_memory") or {}
        liked_c = _visual_centroid(vm, positive=True)
        rejected_c = _visual_centroid(vm, positive=False)
        if liked_c or rejected_c:
            sig = extract_visual_signature(root, candidate, cache=visual_cache)
            if sig:
                vis_score = 0.0
                if liked_c:
                    dist_like = _visual_distance(sig, liked_c)
                    vis_score += max(-3.0, min(6.0, (0.28 - dist_like) * 18.0))
                if rejected_c:
                    dist_rej = _visual_distance(sig, rejected_c)
                    if dist_rej < 0.22:
                        vis_score -= (0.22 - dist_rej) * 16.0
                if abs(vis_score) >= 0.6:
                    boost += vis_score
                    reasons.append(f"taste_visual({vis_score:+.1f})")

    return round(boost, 3), reasons


def record_figure_feedback(
    root: Path,
    *,
    figure_path: Path,
    verdict: str,
    plot_type: str = "multi_panel_figure",
    reason: str = "",
    tags: list[str] | None = None,
    code_path: Path | None = None,
) -> dict[str, Any]:
    """Close the post-plot loop: approve -> personal anchor gallery; revise -> anti-pattern."""
    if verdict not in {"approve", "revise"}:
        raise ValueError(f"verdict must be 'approve' or 'revise', got {verdict!r}")
    fig_resolved = figure_path.expanduser().resolve()
    if not fig_resolved.exists() or not fig_resolved.is_file():
        raise FileNotFoundError(f"Figure file not found: {fig_resolved}")

    safe_plot_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(plot_type or "figure")).strip("_") or "figure"

    with _profile_lock(root):
        profile = load_taste_profile(root)
        clean_tags = [str(t).strip().lower() for t in (tags or []) if str(t).strip()]
        anchor_entry = None

        if verdict == "approve":
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            suffix = uuid.uuid4().hex[:6]
            anchor_id = f"APPROVED-{safe_plot_slug[:8].upper()}-{stamp}-{suffix}"
            dest_dir = (approved_gallery_dir(root) / anchor_id).resolve()
            if not _is_under(dest_dir, approved_gallery_dir(root)):
                raise ValueError("Invalid anchor destination path")
            dest_dir.mkdir(parents=True, exist_ok=True)
            copied_fig = dest_dir / fig_resolved.name
            shutil.copy2(fig_resolved, copied_fig)
            copied_code = ""
            if code_path:
                code_resolved = code_path.expanduser().resolve()
                if code_resolved.exists() and code_resolved.is_file():
                    code_target = dest_dir / code_resolved.name
                    shutil.copy2(code_resolved, code_target)
                    copied_code = str(code_target)
            # Learn visual signature from the user's own approved figure (for image formats)
            cache = _load_visual_cache(root)
            sig = extract_visual_signature(root, {"preview_path": str(copied_fig)}, cache=cache)
            _update_visual_memory(profile, sig, positive=True)
            _save_visual_cache(root, cache)

            anchor_entry = {
                "anchor_id": anchor_id,
                "plot_type": safe_plot_slug,
                "figure_path": str(copied_fig),
                "code_path": copied_code,
                "note": reason.strip(),
                "tags": clean_tags,
                "created_at": utc_now(),
            }
            profile.setdefault("approved_anchors", []).append(anchor_entry)
            profile["stats"]["approved_figures"] = int(profile["stats"].get("approved_figures", 0)) + 1
            for tag in clean_tags:
                if tag in POSITIVE_REASON_TAGS:
                    pt = profile.setdefault("positive_tag_counts", {})
                    pt[tag] = int(pt.get(tag, 0)) + 1
        else:
            profile["stats"]["revise_events"] = int(profile["stats"].get("revise_events", 0)) + 1
            cache = _load_visual_cache(root)
            sig = extract_visual_signature(root, {"preview_path": str(fig_resolved)}, cache=cache)
            _update_visual_memory(profile, sig, positive=False)
            _save_visual_cache(root, cache)

            if reason.strip():
                _upsert_anti_pattern(profile, reason.strip(), plot_type=safe_plot_slug, source="feedback")
            for tag in clean_tags:
                if tag in NEGATIVE_REASON_TAGS:
                    nt = profile.setdefault("negative_tag_counts", {})
                    nt[tag] = int(nt.get(tag, 0)) + 1
                    _upsert_anti_pattern(profile, NEGATIVE_REASON_TAGS[tag], plot_type=safe_plot_slug, source="tag")

        profile["generation"] = int(profile.get("generation", 1)) + 1
        profile.setdefault("recent_events", []).append(
            {
                "timestamp": utc_now(),
                "action": f"figure_{verdict}",
                "plot_type": safe_plot_slug,
                "figure": str(fig_resolved),
                "tags": clean_tags,
                "note": reason.strip()[:200],
            }
        )
        profile["recent_events"] = profile["recent_events"][-50:]
        save_taste_profile(root, profile)
        guide_path = write_living_style_guide(root, profile)
        return {
            "verdict": verdict,
            "generation": profile["generation"],
            "plot_type": safe_plot_slug,
            "anchor": anchor_entry,
            "anti_pattern_count": len(profile.get("anti_patterns", [])),
            "living_style_guide": str(guide_path),
            "profile_path": str(taste_profile_file(root)),
        }


def render_living_style_guide(profile: dict[str, Any]) -> str:
    """Distill the evolving taste profile into a crisp Markdown guide for coding agents."""
    gen = int(profile.get("generation", 1))
    stats = profile.get("stats", {})
    lines: list[str] = [
        f"# Personal Living Style Guide (Iteration {gen})",
        "",
        "> Auto-distilled by **AgentFigureGallery** from your personal visual preferences and figure verdicts.",
        "> Coding agents MUST read this file alongside `reference_bundle.json` before writing plotting code.",
        "",
        "## Evolution Snapshot",
        "",
        f"- **Iteration**: `Iteration {gen}`",
        f"- **Preference Signals**: {stats.get('total_likes', 0)} likes / {stats.get('total_selects', 0)} selects / {stats.get('total_rejects', 0)} rejects",
        f"- **Approved Personal Gold Figures**: {stats.get('approved_figures', 0)}",
        f"- **Enforced Anti-Patterns**: {len(profile.get('anti_patterns', []))}",
        f"- **Last Evolved**: `{profile.get('updated_at', '')}`",
        "",
    ]

    # Positive style principles
    pos_tags = sorted((profile.get("positive_tag_counts") or {}).items(), key=lambda kv: (-kv[1], kv[0]))
    lines.append("## Learned Aesthetic Preferences (What To Preserve)")
    lines.append("")
    if pos_tags:
        for tag, count in pos_tags[:8]:
            rule = POSITIVE_REASON_TAGS.get(tag, tag.replace("_", " "))
            lines.append(f"- **`{tag}`** (x{count}): {rule}")
    else:
        lines.append("- No explicit positive reason tags yet. Mark liked figures with reason tags in the browser gallery to specialize this section.")

    # Visual centroid guidance
    vm = profile.get("visual_memory") or {}
    liked_c = _visual_centroid(vm, positive=True)
    if liked_c:
        lines.append("")
        lines.append("### Learned Visual Signature")
        lines.append(
            f"- White background balance: ~{liked_c['white_ratio']*100:.0f}% | "
            f"Mean color saturation: {liked_c['mean_saturation']:.2f} "
            f"({'low-saturation publication palette' if liked_c['mean_saturation'] < 0.35 else 'vivid palette'}) | "
            f"Ink density: ~{liked_c['ink_density']*100:.0f}%"
        )

    # Preferred sources
    top_sources = sorted(
        [(k, v) for k, v in (profile.get("source_weights") or {}).items() if v > 0.5],
        key=lambda kv: (-kv[1], kv[0]),
    )[:6]
    if top_sources:
        lines.append("")
        lines.append("### Trusted Reference Sources")
        for src, weight in top_sources:
            lines.append(f"- `{src}` (taste weight `+{weight:.1f}`)")

    # Anti-patterns
    lines.append("")
    lines.append("## Enforced Anti-Patterns (Never Repeat)")
    lines.append("")
    anti = sorted(profile.get("anti_patterns") or [], key=lambda item: (-int(item.get("count", 1)), item.get("rule", "")))
    if anti:
        for entry in anti[:15]:
            pt = entry.get("plot_type", "all")
            scope = f"[{pt}] " if pt and pt != "all" else ""
            lines.append(f"- {scope}{entry['rule']} *(reinforced x{entry.get('count', 1)})*")
    else:
        lines.append("- No personal anti-patterns recorded yet. Reject weak references or run `agentfiguregallery feedback --verdict revise --reason \"...\"` to lock in rules.")

    # Approved personal gold anchors
    anchors = profile.get("approved_anchors") or []
    if anchors:
        lines.append("")
        lines.append("## Approved Personal Gold Anchors (Highest Priority)")
        lines.append("")
        for entry in anchors[-8:][::-1]:
            note = f" — {entry['note']}" if entry.get("note") else ""
            code_part = f" | code: `{entry['code_path']}`" if entry.get("code_path") else ""
            lines.append(f"- **`{entry['anchor_id']}`** (`{entry['plot_type']}`): `{entry['figure_path']}`{code_part}{note}")

    lines.append("")
    return "\n".join(lines)


def build_taste_tokens(profile: dict[str, Any]) -> dict[str, Any]:
    """Compile the user's evolving taste profile into machine-readable plotting tokens."""
    pos_tags = profile.get("positive_tag_counts") or {}
    neg_tags = profile.get("negative_tag_counts") or {}
    anti_list = sorted(
        profile.get("anti_patterns") or [],
        key=lambda item: (-int(item.get("count", 1)), item.get("rule", "")),
    )
    anti_rules = [str(item.get("rule", "")) for item in anti_list[:15] if item.get("rule")]
    anti_blob = " ".join(anti_rules).lower()

    vm = profile.get("visual_memory") or {}
    liked_c = _visual_centroid(vm, positive=True)
    target_sat_max = 0.35
    if liked_c and liked_c.get("mean_saturation") is not None:
        target_sat_max = round(min(0.45, max(0.22, float(liked_c["mean_saturation"]) + 0.16)), 3)

    strict_diversity = (
        int(neg_tags.get("monotone_style", 0)) > 0
        or "repeat" in anti_blob
        or "homogen" in anti_blob
    )
    prefer_dot_edges = (
        "no dot edge" not in anti_blob
        and "remove dot edge" not in anti_blob
    )
    prefer_zoom = (
        int(pos_tags.get("zoom_detail", 0)) > 0
        or int(profile.get("generation", 1)) >= 2
    )

    return {
        "schema_version": "agentfiguregallery.taste_tokens.v1",
        "iteration": int(profile.get("generation", 1)),
        "updated_at": profile.get("updated_at") or utc_now(),
        "palette": {
            "categorical": ["#7AA6CC", "#3965BB", "#8C78C4", "#63A996", "#E8B968", "#DF8EA0"],
            "methods": {
                "primary": "#3965BB",
                "primary_text": "#1D356B",
                "secondary": "#E9A0AA",
                "secondary_text": "#B34B5A",
                "tertiary": "#5AA69A",
                "tertiary_text": "#2F6F65",
                "neutral": "#A6A6A6",
                "neutral_text": "#4B5563",
            },
            "diverging": ["#5B4B9A", "#A89CD0", "#F7F7F8", "#EBB97B", "#B86E1D"],
            "sequential_blue": ["#F4F7FB", "#C7DCF0", "#7AA6CC", "#3965BB", "#1D356B"],
            "sequential_teal": ["#F6FAF9", "#CBE5DF", "#82C2B6", "#3D8E82", "#1F5E55"],
        },
        "typography": {
            "font_family": ["Arial", "Helvetica", "DejaVu Sans"],
            "text_color": "#111111",
            "base_pt": 6.2,
            "title_pt": 6.6,
            "label_pt": 6.0,
            "tick_pt": 5.4,
            "panel_letter_pt": 9.2,
        },
        "lines": {
            "axis_lw": 0.52,
            "data_lw": 1.3,
            "show_grid": False,
            "legend_frame": False,
            "top_right_spines": False,
        },
        "markers": {
            "tactile_dot_edges": prefer_dot_edges,
            "dot_edge_color": "#1F2937",
            "dot_edge_lw": 0.30,
        },
        "layout": {
            "min_dpi": 300,
            "strict_panel_diversity": strict_diversity,
            "max_adjacent_same_chart": 1,
            "prefer_zoom_inset": prefer_zoom,
            "target_ink_density_range": [0.32, 0.82],
            "max_mean_saturation": target_sat_max,
        },
        "enforced_anti_patterns": anti_rules,
    }


def write_taste_tokens(root: Path, profile: dict[str, Any]) -> Path:
    with _profile_lock(root):
        path = taste_tokens_file(root)
        _write_json(path, build_taste_tokens(profile))
        return path


def _sanitize_taste_tokens(raw: Any, defaults: dict[str, Any]) -> dict[str, Any]:
    """Deep-merge and type-validate persisted taste_tokens.json onto safe defaults."""
    import copy

    out = copy.deepcopy(defaults)
    if not isinstance(raw, dict):
        return out

    # Palette
    raw_pal = raw.get("palette")
    if isinstance(raw_pal, dict):
        for list_key in ("categorical", "diverging", "sequential_blue", "sequential_teal"):
            val = raw_pal.get(list_key)
            if isinstance(val, list):
                cleaned = [str(c).strip() for c in val if isinstance(c, str) and c.strip()]
                if len(cleaned) >= (2 if list_key != "categorical" else 1):
                    out["palette"][list_key] = cleaned
        raw_methods = raw_pal.get("methods")
        if isinstance(raw_methods, dict):
            for mk in out["palette"]["methods"]:
                mv = raw_methods.get(mk)
                if isinstance(mv, str) and mv.strip():
                    out["palette"]["methods"][mk] = mv.strip()

    # Typography
    raw_typo = raw.get("typography")
    if isinstance(raw_typo, dict):
        ff = raw_typo.get("font_family")
        if isinstance(ff, list) and all(isinstance(x, str) and x.strip() for x in ff) and ff:
            out["typography"]["font_family"] = ff
        tc = raw_typo.get("text_color")
        if isinstance(tc, str) and tc.strip():
            out["typography"]["text_color"] = tc.strip()
        for num_k in ("base_pt", "title_pt", "label_pt", "tick_pt", "panel_letter_pt"):
            v = raw_typo.get(num_k)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
                out["typography"][num_k] = float(v)

    # Lines
    raw_lines = raw.get("lines")
    if isinstance(raw_lines, dict):
        for num_k in ("axis_lw", "data_lw"):
            v = raw_lines.get(num_k)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
                out["lines"][num_k] = float(v)
        for bool_k in ("show_grid", "legend_frame", "top_right_spines"):
            v = raw_lines.get(bool_k)
            if isinstance(v, bool):
                out["lines"][bool_k] = v

    # Markers
    raw_markers = raw.get("markers")
    if isinstance(raw_markers, dict):
        if isinstance(raw_markers.get("tactile_dot_edges"), bool):
            out["markers"]["tactile_dot_edges"] = raw_markers["tactile_dot_edges"]
        ec = raw_markers.get("dot_edge_color")
        if isinstance(ec, str) and ec.strip():
            out["markers"]["dot_edge_color"] = ec.strip()
        elw = raw_markers.get("dot_edge_lw")
        if isinstance(elw, (int, float)) and not isinstance(elw, bool) and elw >= 0:
            out["markers"]["dot_edge_lw"] = float(elw)

    # Layout
    raw_layout = raw.get("layout")
    if isinstance(raw_layout, dict):
        mdpi = raw_layout.get("min_dpi")
        if isinstance(mdpi, (int, float)) and not isinstance(mdpi, bool) and mdpi >= 72:
            out["layout"]["min_dpi"] = int(mdpi)
        for bool_k in ("strict_panel_diversity", "prefer_zoom_inset"):
            if isinstance(raw_layout.get(bool_k), bool):
                out["layout"][bool_k] = raw_layout[bool_k]
        msat = raw_layout.get("max_mean_saturation")
        if isinstance(msat, (int, float)) and not isinstance(msat, bool) and 0.05 <= float(msat) <= 1.0:
            out["layout"]["max_mean_saturation"] = float(msat)
        dr = raw_layout.get("target_ink_density_range")
        if (
            isinstance(dr, (list, tuple))
            and len(dr) == 2
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in dr)
            and 0.0 <= float(dr[0]) < float(dr[1]) <= 1.0
        ):
            out["layout"]["target_ink_density_range"] = [float(dr[0]), float(dr[1])]

    if isinstance(raw.get("enforced_anti_patterns"), list):
        out["enforced_anti_patterns"] = [str(x) for x in raw["enforced_anti_patterns"] if isinstance(x, str) and x.strip()]
    return out


def load_taste_tokens(root: Path | None = None) -> dict[str, Any]:
    """Load persisted taste_tokens.json (validated & merged onto defaults) without mutating disk."""
    profile = peek_taste_profile(root or Path.cwd())
    defaults = build_taste_tokens(profile)
    path = taste_tokens_file(root)
    if path.exists():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, ValueError):
            return defaults
        return _sanitize_taste_tokens(raw, defaults)
    return defaults


def write_living_style_guide(root: Path, profile: dict[str, Any]) -> Path:
    with _profile_lock(root):
        path = living_style_guide_file(root)
        _atomic_write_text(path, render_living_style_guide(profile))
        write_taste_tokens(root, profile)
        return path


def evolve_profile(root: Path, *, bump_generation: bool = False) -> dict[str, Any]:
    """Re-distill LIVING_STYLE_GUIDE.md and taste_tokens.json and return an evolution summary."""
    with _profile_lock(root):
        profile = load_taste_profile(root)
        if bump_generation:
            profile["generation"] = int(profile.get("generation", 1)) + 1
            save_taste_profile(root, profile)
        guide_path = write_living_style_guide(root, profile)
        tokens_path = taste_tokens_file(root)
        tokens = build_taste_tokens(profile)
        guide_md = guide_path.read_text(encoding="utf-8")

        top_sources = sorted(
            [{"source": k, "weight": round(v, 2)} for k, v in (profile.get("source_weights") or {}).items() if v > 0],
            key=lambda x: -x["weight"],
        )[:5]
        top_pos_tags = sorted(
            [{"tag": k, "count": v} for k, v in (profile.get("positive_tag_counts") or {}).items()],
            key=lambda x: -x["count"],
        )[:5]
        top_neg_tags = sorted(
            [{"tag": k, "count": v} for k, v in (profile.get("negative_tag_counts") or {}).items()],
            key=lambda x: -x["count"],
        )[:5]
        sorted_anti = sorted(
            profile.get("anti_patterns") or [],
            key=lambda item: (-int(item.get("count", 1)), item.get("rule", "")),
        )[:15]

        return {
            "generation": int(profile.get("generation", 1)),
            "profile_dir": str(profile_dir(root)),
            "taste_profile_path": str(taste_profile_file(root)),
            "taste_tokens_path": str(tokens_path),
            "living_style_guide_path": str(guide_path),
            "preferences_path": str(preferences_file(root)),
            "stats": profile.get("stats", {}),
            "top_sources": top_sources,
            "top_positive_tags": top_pos_tags,
            "top_negative_tags": top_neg_tags,
            "anti_patterns": sorted_anti,
            "approved_anchors": profile.get("approved_anchors", [])[-8:],
            "reason_tags": {
                "positive": POSITIVE_REASON_TAGS,
                "negative": NEGATIVE_REASON_TAGS,
            },
            "taste_tokens": tokens,
            "living_style_guide_markdown": guide_md,
        }
