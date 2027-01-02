from __future__ import annotations

import json
import mimetypes
import os
import random
import re
import secrets
import shutil
import uuid
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

from .evolution import (
    ALL_REASON_TAGS,
    NEGATIVE_REASON_TAGS,
    POSITIVE_REASON_TAGS,
    TAG_CATEGORIES,
    _load_visual_cache,
    _profile_lock,
    _save_visual_cache,
    allowed_pack_preview_dirs,
    approved_gallery_dir,
    daily_curation_summary,
    evolve_profile,
    living_style_guide_file,
    load_taste_notes,
    load_taste_profile,
    load_user_preferences,
    preferences_file,
    profile_dir,
    record_figure_feedback,
    record_preference_signal,
    record_taste_note,
    save_user_preferences,
    score_candidate_with_taste,
)
from .taxonomy import (
    QUALITY_SCORE_FLOOR,
    candidate_facets,
    candidate_relevance,
    infer_query_intent,
    quality_assessment,
    visual_matrix_assessment,
)


PLOT_TYPE_CODES = {
    "scatter_plot": "SCAT",
    "bar_chart": "BAR",
    "line_chart": "LINE",
    "heatmap_matrix": "HEAT",
    "box_violin_distribution": "BOX",
    "embedding_plot": "EMB",
    "benchmark_performance": "BENCH",
    "multi_panel_figure": "MULTI",
    "spatial_map": "SPAT",
    "microscopy_panel": "MICRO",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def slugify(value: str, fallback: str = "reference_session") -> str:
    text = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return text[:80] or fallback


def read_json(path: Path, default: dict | None = None) -> dict:
    if not path.exists():
        if default is not None:
            return default
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


ALLOWED_MEDIA_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def is_under(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def safe_static_path(static_root: Path, raw_rel: str) -> Path:
    rel = unquote(raw_rel).lstrip("/")
    target = (static_root / rel).resolve()
    if not is_under(target, static_root):
        raise ValueError("Static path traversal blocked.")
    return target


def safe_media_path(root: Path, raw: str) -> Path:
    path = Path(unquote(raw)).expanduser()
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    allowed_dirs = [
        root / "assets",
        root / "outputs",
        root / "examples",
        root / "docs",
        approved_gallery_dir(root),
        *allowed_pack_preview_dirs(root),
    ]
    if not any(is_under(path, base) for base in allowed_dirs):
        raise ValueError("Media path is outside allowed gallery asset directories.")
    if path.suffix.lower() not in ALLOWED_MEDIA_EXTS:
        raise ValueError(f"Unsupported media file extension: {path.suffix}")
    return path


def safe_http_feedback_path(root: Path, raw: str) -> Path:
    path = Path(unquote(raw)).expanduser()
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    allowed_dirs = [root, approved_gallery_dir(root)]
    if not any(is_under(path, base) for base in allowed_dirs):
        raise ValueError("HTTP feedback path must reside inside the workspace root.")
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    return path


def global_preference_key(candidate: dict) -> str:
    if candidate.get("global_preference_key"):
        return str(candidate["global_preference_key"])
    for prefix, key in [
        ("output", "source_output_path_rel"),
        ("reference", "reference_candidate_id"),
        ("preview", "preview_path_rel"),
        ("script", "script_path_rel"),
    ]:
        if candidate.get(key):
            return f"{prefix}:{candidate[key]}"
    return f"candidate:{candidate.get('candidate_id') or candidate.get('stable_candidate_id') or 'unknown'}"


def global_preferences_path(root: Path) -> Path:
    return preferences_file(root)


def initial_global_preferences() -> dict:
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


def load_global_preferences(root: Path) -> dict:
    return load_user_preferences(root)


def write_global_preferences(root: Path, payload: dict) -> None:
    save_user_preferences(root, payload)


def global_status(root: Path, candidate: dict) -> str:
    prefs = load_global_preferences(root)
    key = global_preference_key(candidate)
    if key in set(prefs.get("rejected", [])):
        return "global_rejected"
    if key in set(prefs.get("liked", [])):
        return "global_liked"
    return "none"


def index_path(root: Path) -> Path:
    return root / "data" / "reference_candidate_index.json"


def minimal_index_path(root: Path) -> Path:
    return root / "assets" / "packs" / "minimal" / "reference_candidate_index.json"


def _has_existing_preview(root: Path, candidates: list[dict], sample_size: int = 200) -> bool:
    checked = 0
    seen_types: set[str] = set()
    for item in candidates:
        raw = item.get("preview_path") or item.get("preview_path_rel")
        if not raw:
            continue
        pt = str(item.get("plot_type") or item.get("primary_plot_type") or "")
        if checked >= sample_size and pt in seen_types:
            continue
        p = Path(str(raw))
        if not p.is_absolute():
            p = root / p
        if p.exists():
            return True
        seen_types.add(pt)
        checked += 1
    return False


def load_index(root: Path) -> dict:
    primary = read_json(index_path(root), {"candidates": [], "summary": {}})
    candidates = primary.get("candidates", [])
    if candidates and _has_existing_preview(root, candidates):
        primary.setdefault("_active_pack", primary.get("source", {}).get("type", "full-public"))
        return primary
    # Fresh-clone fallback: use bundled minimal pack when full-public previews are not downloaded yet
    minimal_path = minimal_index_path(root)
    if minimal_path.exists():
        minimal = read_json(minimal_path, {"candidates": [], "summary": {}})
        if minimal.get("candidates"):
            minimal["_active_pack"] = "minimal (bundled fallback)"
            return minimal
    primary.setdefault("_active_pack", "empty")
    return primary


def session_roots(root: Path) -> list[Path]:
    return [root / "outputs"]


def discover_sessions(root: Path) -> list[dict]:
    sessions: list[dict] = []
    for base in session_roots(root):
        for session_json in sorted(base.glob("reference_sessions*/**/reference_session.json")):
            try:
                payload = read_json(session_json)
            except Exception:
                continue
            resolved = payload.get("resolved", {})
            sessions.append(
                {
                    "session_id": payload.get("session_id") or session_json.parent.name,
                    "session_json": str(session_json),
                    "workdir": str(session_json.parent),
                    "plot_type": resolved.get("plot_type"),
                    "candidate_count": len(payload.get("candidates", [])),
                    "updated_at": payload.get("updated_at") or payload.get("created_at"),
                    "candidate_sheets": payload.get("paths", {}).get("candidate_sheets", []),
                }
            )
    sessions.sort(key=lambda item: (item.get("updated_at") or "", item["session_id"]), reverse=True)
    return sessions


def resolve_session(root: Path, value: str | None) -> Path:
    if not value:
        sessions = discover_sessions(root)
        if not sessions:
            raise FileNotFoundError("No reference sessions found.")
        return Path(sessions[0]["session_json"])
    raw = unquote(value)
    path = Path(raw)
    if path.suffix == ".json" or "/" in raw:
        if path.is_dir():
            path = path / "reference_session.json"
        if not path.is_absolute():
            path = root / path
        path = path.resolve()
        outputs_root = (root / "outputs").resolve()
        if not is_under(path, outputs_root) or path.name != "reference_session.json":
            raise ValueError("Session path must be a reference_session.json inside outputs/.")
        rel_parts = path.relative_to(outputs_root).parts
        if not rel_parts or not rel_parts[0].startswith("reference_sessions"):
            raise ValueError("Session path must reside under outputs/reference_sessions*/.")
        return path
    for item in discover_sessions(root):
        if item["session_id"] == raw:
            return Path(item["session_json"])
    raise FileNotFoundError(f"Unknown session: {raw}")


def prefs_path(session_json: Path) -> Path:
    return session_json.parent / "preferences.json"


def load_preferences(session_json: Path, session: dict) -> dict:
    prefs = read_json(prefs_path(session_json), session.get("preferences") or {})
    prefs.setdefault("liked", [])
    prefs.setdefault("rejected", [])
    prefs.setdefault("selected", [])
    prefs.setdefault("notes", {})
    prefs.setdefault(
        "scope",
        {
            "level": "plot_type_session",
            "plot_type": session.get("resolved", {}).get("plot_type"),
            "session_id": session.get("session_id"),
        },
    )
    return prefs


def candidate_aliases(candidate: dict) -> set[str]:
    return {
        str(value)
        for value in [
            candidate.get("candidate_id"),
            candidate.get("stable_candidate_id"),
            candidate.get("display_id"),
            candidate.get("session_candidate_id"),
            candidate.get("reference_candidate_id"),
        ]
        if value
    }


def apply_status(root: Path, candidate: dict, prefs: dict) -> dict:
    item = dict(candidate)
    stable_id = item.get("stable_candidate_id") or item.get("candidate_id")
    item["candidate_id"] = item.get("candidate_id") or stable_id
    item["stable_candidate_id"] = stable_id
    item["display_id"] = item.get("display_id") or stable_id
    item["global_preference_key"] = global_preference_key(item)
    item["global_status"] = global_status(root, item)
    cid = item["candidate_id"]
    if cid in set(prefs.get("selected", [])):
        item["status"] = "selected"
    elif cid in set(prefs.get("rejected", [])):
        item["status"] = "rejected"
    elif cid in set(prefs.get("liked", [])):
        item["status"] = "liked"
    else:
        item["status"] = "candidate"
    if item.get("preview_path"):
        raw_preview = str(item["preview_path"])
        p = Path(raw_preview)
        if p.is_absolute():
            try:
                raw_preview = p.resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                raw_preview = item.get("preview_path_rel") or p.name
        item["preview_url"] = f"/media?path={quote(raw_preview, safe='')}"
    return item


def session_payload(root: Path, session_json: Path) -> dict:
    session = read_json(session_json)
    prefs = load_preferences(session_json, session)
    candidates = [apply_status(root, item, prefs) for item in session.get("candidates", [])]
    result = dict(session)
    result["session_json"] = str(session_json)
    result["preferences"] = prefs
    result["candidates"] = candidates
    result["status_counts"] = {
        "candidate": sum(1 for item in candidates if item["status"] == "candidate"),
        "liked": sum(1 for item in candidates if item["status"] == "liked"),
        "rejected": sum(1 for item in candidates if item["status"] == "rejected"),
        "selected": sum(1 for item in candidates if item["status"] == "selected"),
    }
    result["global_status_counts"] = {
        "global_liked": sum(1 for item in candidates if item.get("global_status") == "global_liked"),
        "global_rejected": sum(1 for item in candidates if item.get("global_status") == "global_rejected"),
    }
    result["global_preferences_path"] = str(global_preferences_path(root))
    profile = load_taste_profile(root)
    result["evolution"] = {
        "generation": int(profile.get("generation", 1)),
        "stats": profile.get("stats", {}),
        "anti_pattern_count": len(profile.get("anti_patterns", [])),
        "approved_count": len(profile.get("approved_anchors", [])),
        "profile_dir": str(profile_dir(root)),
        "living_style_guide_path": str(living_style_guide_file(root)),
        "reason_tags": {
            "positive": POSITIVE_REASON_TAGS,
            "negative": NEGATIVE_REASON_TAGS,
        },
        "tag_categories": TAG_CATEGORIES,
        "daily_curation": daily_curation_summary(profile),
        "recent_notes": load_taste_notes(root, limit=15),
        "pending_notes_count": len(load_taste_notes(root, limit=0, pending_only=True)),
    }
    return result


def source_key(candidate: dict) -> str:
    return str(candidate.get("source_repo") or candidate.get("repo") or "unknown")


def script_key(candidate: dict) -> str:
    return str(candidate.get("script_path_rel") or candidate.get("route_path_rel") or candidate.get("source_output_path_rel") or "")


def diversity_rank(candidates: list[dict], limit: int, max_per_source: int = 8, max_per_script: int = 4) -> list[dict]:
    selected: list[dict] = []
    source_counts: dict[str, int] = {}
    script_counts: dict[str, int] = {}
    deferred: list[dict] = []
    for candidate in candidates:
        source = source_key(candidate)
        script = script_key(candidate)
        if source_counts.get(source, 0) >= max_per_source or (script and script_counts.get(script, 0) >= max_per_script):
            deferred.append(candidate)
            continue
        selected.append(candidate)
        source_counts[source] = source_counts.get(source, 0) + 1
        if script:
            script_counts[script] = script_counts.get(script, 0) + 1
        if len(selected) >= limit:
            break
    if len(selected) < limit:
        selected.extend(deferred[: limit - len(selected)])
    return selected


def choose_candidates(
    root: Path,
    plot_type: str,
    limit: int,
    strategy: str,
    seed: int | None,
    task: str = "",
    min_quality: float = QUALITY_SCORE_FLOOR,
    visual_filter: str = "balanced",
) -> list[dict]:
    index = load_index(root)
    prefs = load_global_preferences(root)
    profile = load_taste_profile(root)
    rejected = set(prefs.get("rejected", []))
    liked = set(prefs.get("liked", []))
    intent = infer_query_intent(task, plot_type)
    candidates = [
        item
        for item in index.get("candidates", [])
        if (item.get("plot_type") or item.get("primary_plot_type")) == plot_type
        and global_preference_key(item) not in rejected
        and item.get("preview_path")
    ]
    pre_ranked: list[dict] = []
    for candidate in candidates:
        assessment = quality_assessment(candidate, min_quality=min_quality)
        if not assessment["passes"]:
            continue
        visual_assessment = visual_matrix_assessment(root, candidate, plot_type, mode=visual_filter)
        if not visual_assessment["passes"]:
            continue
        item = dict(candidate)
        relevance, reasons = candidate_relevance(item, intent)
        meta_taste, meta_reasons = score_candidate_with_taste(root, item, profile, enable_visual=False)
        preference_boost = 10.0 if global_preference_key(item) in liked else 0.0
        quality_score = float(item.get("quality_score") or 0)
        item["_retrieval_score"] = quality_score + relevance + preference_boost + meta_taste
        item["_taste_score"] = meta_taste
        item["_taste_reasons"] = meta_reasons
        item["_relevance_reasons"] = reasons
        item["_candidate_facets"] = candidate_facets(item)
        item["_quality_assessment"] = assessment
        item["_visual_assessment"] = visual_assessment
        pre_ranked.append(item)

    pre_ranked.sort(key=lambda item: (-(float(item.get("_retrieval_score") or 0)), item.get("stable_candidate_id") or ""))

    # Apply fast Pillow visual-centroid reranking on top 250 candidates (cached on disk)
    vm = profile.get("visual_memory") or {}
    if int(vm.get("liked_count", 0)) >= 2 or int(vm.get("rejected_count", 0)) >= 2:
        vis_cache = _load_visual_cache(root)
        before_cache_len = len(vis_cache)
        rerank_window = min(len(pre_ranked), max(limit * 3, 250))
        for item in pre_ranked[:rerank_window]:
            full_taste, full_reasons = score_candidate_with_taste(
                root, item, profile, visual_cache=vis_cache, enable_visual=True
            )
            delta = full_taste - float(item.get("_taste_score") or 0.0)
            item["_retrieval_score"] = float(item.get("_retrieval_score") or 0.0) + delta
            item["_taste_score"] = full_taste
            item["_taste_reasons"] = full_reasons
        if len(vis_cache) > before_cache_len:
            _save_visual_cache(root, vis_cache)
        pre_ranked.sort(key=lambda item: (-(float(item.get("_retrieval_score") or 0)), item.get("stable_candidate_id") or ""))

    ranked = pre_ranked
    if strategy in {"explore", "random"}:
        rng = random.Random(seed)
        if strategy == "random":
            rng.shuffle(ranked)
        else:
            head_n = min(max(6, limit // 3), len(ranked))
            head = ranked[:head_n]
            tail = ranked[head_n:]
            rng.shuffle(tail)
            ranked = head + tail
    return diversity_rank(ranked, max(1, limit))


def generate_session(
    *,
    root: Path,
    plot_type: str,
    task: str,
    limit: int,
    session_id: str = "",
    strategy: str = "explore",
    seed: int | None = None,
    min_quality: float = QUALITY_SCORE_FLOOR,
    visual_filter: str = "balanced",
) -> dict:
    session_id = session_id or f"gallery_{plot_type}_{int(datetime.now().timestamp())}"
    session_id = slugify(session_id)
    workdir = root / "outputs" / "reference_sessions" / session_id
    intent = infer_query_intent(task, plot_type)
    candidates = choose_candidates(
        root,
        plot_type,
        limit,
        strategy,
        seed,
        task=task,
        min_quality=min_quality,
        visual_filter=visual_filter,
    )
    code = PLOT_TYPE_CODES.get(plot_type, plot_type[:4].upper())
    normalized: list[dict] = []
    for index, candidate in enumerate(candidates, start=1):
        item = dict(candidate)
        stable_id = item.get("stable_candidate_id") or item.get("candidate_id") or item.get("reference_candidate_id")
        item["candidate_id"] = stable_id
        item["stable_candidate_id"] = stable_id
        item["display_id"] = stable_id
        item["session_candidate_id"] = f"{code[:1]}{index:02d}"
        item.setdefault("source_repo", item.get("repo") or item.get("source_repo"))
        item.setdefault("status", "candidate")
        item["facets"] = item.pop("_candidate_facets", candidate_facets(item))
        item["quality_assessment"] = item.pop("_quality_assessment", quality_assessment(item, min_quality=min_quality))
        item["visual_assessment"] = item.pop("_visual_assessment", visual_matrix_assessment(root, item, plot_type, mode=visual_filter))
        item["retrieval_score"] = round(float(item.pop("_retrieval_score", item.get("quality_score") or 0)), 3)
        item["taste_score"] = round(float(item.pop("_taste_score", 0.0)), 3)
        item["taste_reasons"] = item.pop("_taste_reasons", [])
        item["relevance_reasons"] = item.pop("_relevance_reasons", [])
        normalized.append(item)
    preferences = {
        "scope": {"level": "plot_type_session", "plot_type": plot_type, "session_id": session_id},
        "liked": [],
        "rejected": [],
        "selected": [],
        "notes": {},
        "updated_at": utc_now(),
    }
    session = {
        "schema_version": "agentfiguregallery.reference_session.v1",
        "session_id": session_id,
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "workdir": str(workdir),
        "query": {"task": task, "plot_type": plot_type, "intent": intent},
        "generation": {
            "strategy": strategy,
            "seed": seed,
            "limit": limit,
            "min_quality": min_quality,
            "visual_filter": visual_filter,
        },
        "resolved": {"plot_type": plot_type, "facets": intent.get("facets", {})},
        "selection": {
            "title": plot_type.replace("_", " ").title(),
            "goal": task,
            "recommended_palettes": [],
            "self_check": [],
        },
        "paths": {
            "session_json": str(workdir / "reference_session.json"),
            "preferences_json": str(workdir / "preferences.json"),
            "candidate_sheets": [],
        },
        "candidate_summary": {
            "count": len(normalized),
            "source_repos": sorted({item.get("source_repo") or item.get("repo") or "local" for item in normalized}),
        },
        "candidates": normalized,
        "preferences": preferences,
    }
    write_json(workdir / "preferences.json", preferences)
    write_json(workdir / "reference_session.json", session)
    return session


DAILY_MIX_PLOT_TYPES = [
    "multi_panel_figure",
    "embedding_plot",
    "heatmap_matrix",
    "spatial_map",
    "line_chart",
    "box_violin_distribution",
    "scatter_plot",
    "benchmark_performance",
]


def generate_daily_session(
    *,
    root: Path,
    limit: int = 12,
    seed: int | None = None,
    min_quality: float = QUALITY_SCORE_FLOOR,
    refresh: bool = False,
) -> dict:
    """Create or load today's cross-discipline Daily Taste Curation deck (70% taste-matched + 30% boundary explore)."""
    today_stamp = datetime.now().strftime("%Y%m%d")
    base_session_id = f"daily_curation_{today_stamp}"
    sessions_root = root / "outputs" / "reference_sessions"
    if not refresh and sessions_root.is_dir():
        today_matches = sorted(
            [
                p / "reference_session.json"
                for p in sessions_root.iterdir()
                if p.is_dir() and p.name.startswith(base_session_id) and (p / "reference_session.json").exists()
            ],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if today_matches:
            return session_payload(root, today_matches[0])

    session_id = base_session_id if not refresh else f"{base_session_id}_{uuid.uuid4().hex[:6]}"
    workdir = root / "outputs" / "reference_sessions" / session_id
    workdir.mkdir(parents=True, exist_ok=True)

    index = load_index(root)
    prefs = load_global_preferences(root)
    profile = load_taste_profile(root)
    rejected = set(prefs.get("rejected", []))
    liked = set(prefs.get("liked", []))
    effective_seed = seed if seed is not None else int(today_stamp) + (int(datetime.now().timestamp()) % 997 if refresh else 0)
    rng = random.Random(effective_seed)

    pool: list[dict] = []
    for item in index.get("candidates", []):
        if not item.get("preview_path"):
            continue
        key = global_preference_key(item)
        if key in rejected or key in liked:
            continue
        qa = quality_assessment(item, min_quality=min_quality)
        if not qa["passes"]:
            continue
        copy_item = dict(item)
        copy_item["_quality_assessment"] = qa
        copy_item["_candidate_facets"] = candidate_facets(copy_item)
        pool.append(copy_item)

    # Fallback if user already curated nearly everything in a minimal pack
    if len(pool) < limit:
        seen_pool_keys = {global_preference_key(x) for x in pool}
        for item in index.get("candidates", []):
            if not item.get("preview_path"):
                continue
            key = global_preference_key(item)
            if key in rejected or key in seen_pool_keys:
                continue
            qa = quality_assessment(item, min_quality=min_quality)
            if not qa["passes"]:
                continue
            copy_item = dict(item)
            copy_item["_quality_assessment"] = qa
            copy_item["_candidate_facets"] = candidate_facets(copy_item)
            pool.append(copy_item)
            seen_pool_keys.add(key)

    # Sample fast candidate slice across diverse plot types, then score with learned taste
    by_type: dict[str, list[dict]] = {}
    for item in pool:
        pt = str(item.get("plot_type") or item.get("primary_plot_type") or "multi_panel_figure")
        by_type.setdefault(pt, []).append(item)

    shortlist: list[dict] = []
    per_type_cap = max(6, int(limit) * 2)
    for pt in DAILY_MIX_PLOT_TYPES:
        bucket = by_type.get(pt) or []
        if not bucket:
            continue
        rng.shuffle(bucket)
        shortlist.extend(bucket[:per_type_cap])
    if len(shortlist) < limit * 2:
        rng.shuffle(pool)
        shortlist.extend(pool[: limit * 3])

    visual_cache = _load_visual_cache(root)
    scored: list[dict] = []
    seen_ids: set[str] = set()
    for item in shortlist:
        sid = str(item.get("stable_candidate_id") or item.get("candidate_id") or item.get("reference_candidate_id") or "")
        if not sid or sid in seen_ids:
            continue
        seen_ids.add(sid)
        t_score, t_reasons = score_candidate_with_taste(root, item, profile, visual_cache=visual_cache, enable_visual=True)
        q_score = float(item["_quality_assessment"].get("score") or item.get("quality_score") or 50.0)
        item["_taste_score"] = t_score
        item["_taste_reasons"] = t_reasons
        item["_retrieval_score"] = round(q_score + t_score * 3.0, 3)
        scored.append(item)
    _save_visual_cache(root, visual_cache)

    # 70% Exploit (highest taste-aligned) + 30% Explore (high-quality diverse boundary samples)
    exploit_n = max(1, int(round(limit * 0.7)))
    explore_n = max(0, limit - exploit_n)
    exploit_sorted = sorted(scored, key=lambda x: (-x["_retrieval_score"], rng.random()))
    chosen = diversity_rank(exploit_sorted, exploit_n, max_per_source=2, max_per_script=1)
    chosen_keys = {global_preference_key(c) for c in chosen}

    remaining = [c for c in scored if global_preference_key(c) not in chosen_keys]
    rng.shuffle(remaining)
    explore_picked = diversity_rank(remaining, explore_n, max_per_source=1, max_per_script=1)
    for c in chosen:
        c["_curation_bucket"] = "taste_match"
    for c in explore_picked:
        c["_curation_bucket"] = "explore_boundary"

    deck = chosen + explore_picked
    rng.shuffle(deck)

    normalized: list[dict] = []
    for index_i, candidate in enumerate(deck, start=1):
        item = dict(candidate)
        stable_id = item.get("stable_candidate_id") or item.get("candidate_id") or item.get("reference_candidate_id")
        item["candidate_id"] = stable_id
        item["stable_candidate_id"] = stable_id
        item["display_id"] = stable_id
        item["session_candidate_id"] = f"D{index_i:02d}"
        item.setdefault("source_repo", item.get("repo") or item.get("source_repo"))
        item.setdefault("status", "candidate")
        item["facets"] = item.pop("_candidate_facets", candidate_facets(item))
        item["quality_assessment"] = item.pop("_quality_assessment", quality_assessment(item, min_quality=min_quality))
        item["visual_assessment"] = {"checked": False}
        item["retrieval_score"] = round(float(item.pop("_retrieval_score", item.get("quality_score") or 0)), 3)
        item["taste_score"] = round(float(item.pop("_taste_score", 0.0)), 3)
        item["taste_reasons"] = item.pop("_taste_reasons", [])
        item["curation_bucket"] = item.pop("_curation_bucket", "taste_match")
        item["relevance_reasons"] = [f"daily:{item['curation_bucket']}"]
        normalized.append(item)

    preferences = {
        "scope": {"level": "daily_curation", "plot_type": "daily_mix", "session_id": session_id},
        "liked": [],
        "rejected": [],
        "selected": [],
        "notes": {},
        "tags": {},
        "updated_at": utc_now(),
    }
    session = {
        "schema_version": "agentfiguregallery.reference_session.v1",
        "session_id": session_id,
        "mode": "daily",
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "workdir": str(workdir),
        "query": {"task": f"Daily Taste Curation ({today_stamp})", "plot_type": "daily_mix", "intent": {}},
        "generation": {
            "strategy": "daily_curation",
            "seed": effective_seed,
            "limit": limit,
            "min_quality": min_quality,
            "visual_filter": "off",
        },
        "resolved": {"plot_type": "daily_mix", "facets": {}},
        "selection": {
            "title": f"Daily Taste Curation · {today_stamp}",
            "goal": "Curate 10-12 figures daily with categories and voice/text critique to evolve long-term taste.",
            "recommended_palettes": [],
            "self_check": [],
        },
        "paths": {
            "session_json": str(workdir / "reference_session.json"),
            "preferences_json": str(workdir / "preferences.json"),
            "candidate_sheets": [],
        },
        "candidate_summary": {
            "count": len(normalized),
            "source_repos": sorted({item.get("source_repo") or item.get("repo") or "local" for item in normalized}),
        },
        "candidates": normalized,
        "preferences": preferences,
    }
    write_json(workdir / "preferences.json", preferences)
    write_json(workdir / "reference_session.json", session)
    return session_payload(root, workdir / "reference_session.json")


def set_list_value(items: list[str], additions: list[str], removals: set[str]) -> list[str]:
    result = [item for item in items if item not in removals]
    for item in additions:
        if item not in result:
            result.append(item)
    return result


def update_preference(root: Path, session_json: Path, body: dict) -> dict:
    session = read_json(session_json)
    prefs = load_preferences(session_json, session)
    candidates = session.get("candidates", [])
    alias_to_id: dict[str, str] = {}
    by_id: dict[str, dict] = {}
    for candidate in candidates:
        canonical = candidate["candidate_id"]
        by_id[canonical] = candidate
        for alias in candidate_aliases(candidate):
            alias_to_id[alias] = canonical
    raw_ids = body.get("candidate_ids") or [body.get("candidate_id")]
    requested = [str(item) for item in raw_ids if item]
    ids = [alias_to_id.get(item, item) for item in requested]
    unknown = [item for item in ids if item not in by_id]
    if unknown:
        raise ValueError(f"Unknown candidate ids: {', '.join(requested)}")
    action = body.get("action")
    raw_tags = body.get("tags") or []
    if isinstance(raw_tags, str):
        raw_tags = [raw_tags]
    elif not isinstance(raw_tags, list):
        raw_tags = []
    tags = []
    for t in raw_tags:
        norm = str(t).strip().lower()
        if norm in ALL_REASON_TAGS and norm not in tags:
            tags.append(norm)
    note = str(body.get("note") or "").strip()
    if tags:
        prefs.setdefault("tags", {})
        for cid in ids:
            existing = list(prefs["tags"].get(cid, []))
            for t in tags:
                if t not in existing:
                    existing.append(t)
            prefs["tags"][cid] = existing
    if note:
        prefs.setdefault("notes", {})
        for cid in ids:
            prefs["notes"][cid] = note
    if action == "like":
        prefs["liked"] = set_list_value(prefs.get("liked", []), ids, set())
        prefs["rejected"] = set_list_value(prefs.get("rejected", []), [], set(ids))
    elif action == "reject":
        prefs["rejected"] = set_list_value(prefs.get("rejected", []), ids, set())
        prefs["liked"] = set_list_value(prefs.get("liked", []), [], set(ids))
        prefs["selected"] = set_list_value(prefs.get("selected", []), [], set(ids))
    elif action == "select":
        prefs["selected"] = set_list_value(prefs.get("selected", []), ids, set())
        prefs["liked"] = set_list_value(prefs.get("liked", []), ids, set())
        prefs["rejected"] = set_list_value(prefs.get("rejected", []), [], set(ids))
    elif action == "clear":
        for key in ["liked", "rejected", "selected"]:
            prefs[key] = set_list_value(prefs.get(key, []), [], set(ids))
    elif action == "clear_rejected":
        prefs["rejected"] = []
    elif action in {"global_like", "global_reject", "global_clear"}:
        with _profile_lock(root):
            global_prefs = load_global_preferences(root)
            for cid in ids:
                candidate = dict(by_id[cid])
                key = global_preference_key(candidate)
                global_prefs["liked"] = [item for item in global_prefs.get("liked", []) if item != key]
                global_prefs["rejected"] = [item for item in global_prefs.get("rejected", []) if item != key]
                if action == "global_like":
                    global_prefs["liked"].append(key)
                elif action == "global_reject":
                    global_prefs["rejected"].append(key)
                    prefs["rejected"] = set_list_value(prefs.get("rejected", []), [cid], set())
                    prefs["liked"] = set_list_value(prefs.get("liked", []), [], {cid})
                    prefs["selected"] = set_list_value(prefs.get("selected", []), [], {cid})
                elif action == "global_clear":
                    prefs["rejected"] = set_list_value(prefs.get("rejected", []), [], {cid})
                candidate["global_preference_key"] = key
                candidate["last_seen_candidate_id"] = cid
                candidate["last_seen_session_id"] = session.get("session_id")
                candidate["last_seen_plot_type"] = session.get("resolved", {}).get("plot_type")
                candidate["global_action"] = action
                global_prefs.setdefault("items", {})[key] = candidate
            write_global_preferences(root, global_prefs)
    else:
        raise ValueError(f"Unsupported action: {action}")
    prefs["updated_at"] = body.get("updated_at") or utc_now()
    write_json(prefs_path(session_json), prefs)
    session["preferences"] = prefs
    session["updated_at"] = utc_now()
    write_json(session_json, session)

    # Online taste evolution on every feedback signal
    if action in {"like", "reject", "select", "global_like", "global_reject"} or tags or note:
        affected = [by_id[cid] for cid in ids if cid in by_id]
        session_plot_type = str(session.get("resolved", {}).get("plot_type") or "")
        if session_plot_type == "daily_mix":
            cand_types = {str(c.get("plot_type") or c.get("primary_plot_type") or "") for c in affected} - {""}
            resolved_pt = next(iter(cand_types)) if len(cand_types) == 1 else "all"
        else:
            resolved_pt = session_plot_type
        record_preference_signal(
            root,
            action=str(action or ""),
            candidates=affected,
            tags=tags,
            note=note,
            plot_type=resolved_pt,
        )

    return session_payload(root, session_json)


def export_bundle(root: Path, session_json: Path, copy_scripts: bool = False) -> dict:
    session = session_payload(root, session_json)
    prefs = session.get("preferences", {})
    selected = set(prefs.get("selected", []))
    liked = set(prefs.get("liked", []))
    candidates = session.get("candidates", [])
    selected_candidates = [item for item in candidates if item.get("candidate_id") in selected]
    if not selected_candidates:
        selected_candidates = [item for item in candidates if item.get("candidate_id") in liked]
    bundle_dir = session_json.parent / "export_bundle"
    copied_scripts: list[str] = []
    if copy_scripts:
        scripts_dir = bundle_dir / "scripts"
        for item in selected_candidates:
            raw_script = item.get("script_path") or item.get("script_path_rel")
            if not raw_script:
                continue
            src = Path(str(raw_script))
            if not src.is_absolute():
                src = root / src
            src = src.resolve()
            if is_under(src, root) and src.exists() and src.is_file():
                scripts_dir.mkdir(parents=True, exist_ok=True)
                cid = slugify(str(item.get("candidate_id") or "ref"), fallback="ref")
                dst = scripts_dir / f"{cid}_{src.name}"
                shutil.copy2(src, dst)
                copied_scripts.append(str(dst))
    evolution_summary = evolve_profile(root, bump_generation=False)
    plot_type = str(session.get("resolved", {}).get("plot_type") or "")
    matching_anchors = [
        a for a in evolution_summary.get("approved_anchors", [])
        if not plot_type or a.get("plot_type") in {plot_type, "multi_panel_figure"}
    ]
    bundle = {
        "schema_version": "agentfiguregallery.reference_bundle.v2",
        "session_id": session.get("session_id"),
        "taste_generation": evolution_summary["generation"],
        "resolved": session.get("resolved", {}),
        "selected_references": selected_candidates,
        "copied_scripts": copied_scripts,
        "preferences": prefs,
        "learned_preferences": {
            "generation": evolution_summary["generation"],
            "living_style_guide_path": evolution_summary["living_style_guide_path"],
            "top_sources": evolution_summary["top_sources"],
            "top_positive_tags": evolution_summary["top_positive_tags"],
            "anti_patterns": evolution_summary["anti_patterns"],
            "approved_anchors": matching_anchors,
        },
        "paths": {
            "bundle_json": str(bundle_dir / "reference_bundle.json"),
            "living_style_guide": evolution_summary["living_style_guide_path"],
            "taste_tokens": evolution_summary["taste_tokens_path"],
            "taste_profile": evolution_summary["taste_profile_path"],
        },
        "upstream_agent_prompt": (
            f"Read {evolution_summary['living_style_guide_path']} (Iteration {evolution_summary['generation']}) "
            "and selected_references before writing plotting code. Strictly enforce all learned anti-patterns, "
            "prioritize approved personal anchors when present, preserve stable candidate IDs in notes, "
            "and after rendering ask the user to run `agentfiguregallery feedback --figure <out.png> --verdict approve|revise` "
            "so their visual taste memory continues to evolve."
        ),
    }
    write_json(bundle_dir / "reference_bundle.json", bundle)
    return bundle


def _redact_string(root: Path, value: str) -> str:
    if not value:
        return value
    prof_raw = str(profile_dir(root))
    prof_res = str(profile_dir(root).resolve())
    root_raw = str(root)
    root_res = str(root.resolve())
    prefixes = [
        (prof_res, "~/.agentfiguregallery"),
        (prof_raw, "~/.agentfiguregallery"),
        (root_res, "."),
        (root_raw, "."),
    ]
    if prof_res.startswith("/private/"):
        prefixes.append((prof_res.removeprefix("/private"), "~/.agentfiguregallery"))
    if root_res.startswith("/private/"):
        prefixes.append((root_res.removeprefix("/private"), "."))

    def _replace_plain(text: str) -> str:
        out = text
        for prefix, repl in prefixes:
            if prefix and prefix in out:
                out = out.replace(prefix, repl)
        return out

    def _fully_unquote(text: str, max_rounds: int = 10) -> tuple[str, bool]:
        cur = text
        for _ in range(max_rounds):
            nxt = unquote(cur)
            if nxt == cur:
                return cur, True
            cur = nxt
        return cur, False

    def _strip_abs_paths(text: str) -> str:
        out = _replace_plain(text)
        # Strip any arbitrary POSIX absolute path (2+ segments) while preserving http(s):// URLs
        out = re.sub(
            r"(?:^|(?<=[\s:'\"(=]))/[A-Za-z0-9._-]+(?:/[^\s'\",;)]+)+",
            lambda m: Path(m.group(0)).name,
            out,
        )
        # Strip Windows drive-letter absolute paths (e.g. C:\Users\...)
        out = re.sub(
            r"(?:^|(?<=[\s:'\"(=]))[A-Za-z]:\\[^\s'\",;)]+",
            lambda m: m.group(0).rsplit("\\", 1)[-1],
            out,
        )
        return out

    if value.startswith("/media?path="):
        decoded, stable = _fully_unquote(value.removeprefix("/media?path="))
        if not stable:
            return "[redacted]"
        cleaned = _strip_abs_paths(decoded)
        return f"/media?path={quote(cleaned, safe='')}"

    if "%" in value:
        decoded, stable = _fully_unquote(value)
        if not stable:
            return "[redacted]"
        cleaned = _strip_abs_paths(decoded)
        return cleaned if cleaned != decoded else _strip_abs_paths(value)

    return _strip_abs_paths(value)


def sanitize_http_payload(root: Path, obj):
    """Strip host-absolute filesystem paths across all strings, lists, and dicts in HTTP JSON."""
    if isinstance(obj, str):
        return _redact_string(root, obj)
    if isinstance(obj, dict):
        return {k: sanitize_http_payload(root, v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_http_payload(root, item) for item in obj]
    return obj


def make_handler(root: Path, *, allowed_hosts: set[str] | None = None, csrf_token: str | None = None):
    static_root = root / "frontend" / "reference_gallery"
    host_allowlist = {h.lower() for h in (allowed_hosts or {"127.0.0.1", "localhost", "::1"})}
    server_csrf = csrf_token or secrets.token_urlsafe(24)

    class GalleryHandler(BaseHTTPRequestHandler):
        server_version = "AgentFigureGallery/0.2"
        csrf_token = server_csrf

        def log_message(self, fmt: str, *args) -> None:  # noqa: A003
            return

        def _validate_host_header(self) -> str:
            raw_host = (self.headers.get("Host") or "").strip()
            if not raw_host:
                raise PermissionError("Missing Host header.")
            parsed_host = urlparse(f"http://{raw_host}")
            hostname = (parsed_host.hostname or "").lower()
            if hostname not in host_allowlist:
                raise PermissionError("Disallowed Host header (DNS rebinding blocked).")
            return raw_host

        def send_json(self, payload: dict | list, status: int = 200) -> None:
            safe_payload = sanitize_http_payload(root, payload)
            data = json.dumps(safe_payload, ensure_ascii=True).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def send_error_json(self, message: str, status: int = 400) -> None:
            self.send_json({"error": _redact_string(root, message)}, status=status)

        def read_body(self) -> dict:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                return {}
            return json.loads(self.rfile.read(length).decode("utf-8"))

        def serve_index(self) -> None:
            index_file = static_root / "index.html"
            if not index_file.exists():
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            html = index_file.read_text(encoding="utf-8")
            meta_tag = f'<meta name="afg-csrf" content="{server_csrf}" />'
            if "</head>" in html:
                html = html.replace("</head>", f"    {meta_tag}\n  </head>", 1)
            data = html.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def serve_static(self, path: Path, *, sandbox_media: bool = False) -> None:
            if not path.exists() or not path.is_file():
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            data = path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mimetypes.guess_type(str(path))[0] or "application/octet-stream")
            self.send_header("X-Content-Type-Options", "nosniff")
            if sandbox_media:
                self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _check_origin_and_json(self) -> None:
            raw_host = self._validate_host_header()
            origin = (self.headers.get("Origin") or "").strip()
            expected_origin = f"http://{raw_host}"
            if not origin or origin != expected_origin:
                raise PermissionError("Missing or disallowed Origin header.")
            token = (self.headers.get("X-AFG-CSRF") or "").strip()
            if not secrets.compare_digest(token, server_csrf):
                raise PermissionError("Missing or invalid X-AFG-CSRF token.")
            media_type = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if media_type != "application/json":
                raise ValueError("Content-Type must be application/json.")

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            try:
                self._validate_host_header()
                if parsed.path == "/":
                    self.serve_index()
                elif parsed.path.startswith("/static/"):
                    self.serve_static(safe_static_path(static_root, parsed.path.removeprefix("/static/")))
                elif parsed.path == "/api/sessions":
                    self.send_json({"sessions": discover_sessions(root)})
                elif parsed.path == "/api/session":
                    query = parse_qs(parsed.query)
                    self.send_json(session_payload(root, resolve_session(root, (query.get("session") or [None])[0])))
                elif parsed.path == "/api/evolution":
                    self.send_json(evolve_profile(root, bump_generation=False))
                elif parsed.path == "/media":
                    query = parse_qs(parsed.query)
                    self.serve_static(safe_media_path(root, (query.get("path") or [""])[0]), sandbox_media=True)
                else:
                    self.send_error(HTTPStatus.NOT_FOUND)
            except PermissionError as exc:
                self.send_error_json(str(exc), status=403)
            except Exception as exc:  # noqa: BLE001
                self.send_error_json(str(exc), status=400)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            try:
                self._check_origin_and_json()
                body = self.read_body()
                if parsed.path == "/api/generate":
                    plot_type = body.get("plot_type")
                    if not plot_type:
                        raise ValueError("plot_type is required")
                    raw_min_q = body.get("min_quality")
                    min_q = float(raw_min_q) if raw_min_q not in {None, ""} else QUALITY_SCORE_FLOOR
                    session = generate_session(
                        root=root,
                        plot_type=plot_type,
                        task=body.get("task") or f"Reference session for {plot_type}",
                        limit=int(body.get("limit") or 50),
                        session_id=body.get("session_id") or f"gallery_{plot_type}",
                        strategy=body.get("strategy") or "explore",
                        seed=int(body["seed"]) if body.get("seed") not in {None, ""} else None,
                        min_quality=min_q,
                        visual_filter=body.get("visual_filter") or "balanced",
                    )
                    self.send_json(session)
                elif parsed.path == "/api/daily":
                    try:
                        req_limit = int(body.get("limit") or 12)
                    except (TypeError, ValueError):
                        req_limit = 12
                    try:
                        req_seed = int(body["seed"]) if body.get("seed") not in {None, ""} else None
                    except (TypeError, ValueError):
                        req_seed = None
                    session = generate_daily_session(
                        root=root,
                        limit=max(4, min(30, req_limit)),
                        seed=req_seed,
                        refresh=bool(body.get("refresh", False)),
                    )
                    self.send_json(session)
                elif parsed.path in {"/api/taste-note", "/api/anchor"}:
                    action = str(body.get("action") or body.get("verdict") or "like").strip().lower()
                    if action not in {"like", "reject", "select", "global_like", "global_reject"}:
                        raise ValueError(f"Unsupported action: {action}")
                    raw_tags = body.get("tags") or []
                    if isinstance(raw_tags, str):
                        tags = [raw_tags]
                    elif isinstance(raw_tags, list):
                        tags = [str(t) for t in raw_tags]
                    else:
                        tags = []
                    critique = str(body.get("critique") or body.get("note") or "").strip()[:2000]
                    updated_session = None
                    matched_candidate = None
                    if body.get("session") and body.get("candidate_id"):
                        sess_json = resolve_session(root, body.get("session"))
                        updated_session = update_preference(
                            root,
                            sess_json,
                            {
                                "session": str(sess_json),
                                "candidate_id": body.get("candidate_id"),
                                "action": action,
                                "tags": tags,
                                "note": critique,
                                "updated_at": body.get("updated_at") or utc_now(),
                            },
                        )
                        cid = str(body.get("candidate_id"))
                        for cand in updated_session.get("candidates") or []:
                            if cid in candidate_aliases(cand):
                                matched_candidate = cand
                                break
                    note_record = record_taste_note(
                        root,
                        verdict=action,
                        candidate=matched_candidate,
                        tags=tags,
                        critique=critique,
                        plot_type=str((matched_candidate or {}).get("plot_type") or body.get("plot_type") or ""),
                        increment_daily=(updated_session is None),
                    )
                    evo = evolve_profile(root, bump_generation=False)
                    if updated_session is not None:
                        updated_session["evolution"] = {
                            **updated_session.get("evolution", {}),
                            "generation": evo["generation"],
                            "stats": evo["stats"],
                            "anti_pattern_count": len(evo["anti_patterns"]),
                            "approved_count": len(evo["approved_anchors"]),
                            "daily_curation": evo["daily_curation"],
                            "recent_notes": evo["recent_notes"],
                            "pending_notes_count": evo["pending_notes_count"],
                        }
                    self.send_json(
                        {
                            "session": updated_session,
                            "note_record": note_record,
                            "evolution": evo,
                        }
                    )
                elif parsed.path == "/api/preferences":
                    self.send_json(update_preference(root, resolve_session(root, body.get("session")), body))
                elif parsed.path == "/api/export":
                    self.send_json(export_bundle(root, resolve_session(root, body.get("session")), bool(body.get("copy_scripts"))))
                elif parsed.path == "/api/evolve":
                    self.send_json(evolve_profile(root, bump_generation=bool(body.get("bump", True))))
                elif parsed.path == "/api/feedback":
                    figure_raw = body.get("figure")
                    if not figure_raw:
                        raise ValueError("figure path is required")
                    fig_path = safe_http_feedback_path(root, str(figure_raw))
                    code_path = safe_http_feedback_path(root, str(body["code"])) if body.get("code") else None
                    result = record_figure_feedback(
                        root,
                        figure_path=fig_path,
                        verdict=str(body.get("verdict") or ""),
                        plot_type=str(body.get("plot_type") or "multi_panel_figure"),
                        reason=str(body.get("reason") or ""),
                        tags=body.get("tags") or [],
                        code_path=code_path,
                    )
                    self.send_json(result)
                else:
                    self.send_error(HTTPStatus.NOT_FOUND)
            except PermissionError as exc:
                self.send_error_json(str(exc), status=403)
            except Exception as exc:  # noqa: BLE001
                self.send_error_json(str(exc), status=400)

    return GalleryHandler


def run_server(*, root: Path, host: str = "127.0.0.1", port: int = 8765) -> int:
    allowed_hosts = {"127.0.0.1", "localhost", "::1"}
    if host and host not in {"0.0.0.0", "::"}:
        allowed_hosts.add(host)
    server = ThreadingHTTPServer((host, port), make_handler(root.resolve(), allowed_hosts=allowed_hosts))
    print(f"Serving AgentFigureGallery at http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
