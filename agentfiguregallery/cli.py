from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

from . import __version__
from .evolution import (
    ALL_REASON_TAGS,
    evolve_profile,
    living_style_guide_file,
    load_taste_notes,
    load_taste_profile,
    mark_taste_notes_synthesized,
    peek_taste_profile,
    profile_dir,
    record_figure_feedback,
    score_candidate_with_taste,
)
from .inspector import inspect_figure
from .server import (
    export_bundle,
    generate_daily_session,
    generate_session,
    load_index as load_resolved_index,
    resolve_session,
    run_server,
    update_preference,
)
from .taxonomy import QUALITY_SCORE_FLOOR, candidate_relevance, infer_query_intent, quality_assessment, visual_matrix_assessment


SKILL_NAME = "agent-figure-gallery"
INSTALL_TARGETS = [
    "codex",
    "claude-code",
    "cursor",
    "antigravity",
    "gemini-cli",
    "opencode",
    "windsurf",
]
TARGET_LABELS = {
    "codex": "Codex",
    "claude-code": "Claude Code",
    "cursor": "Cursor",
    "antigravity": "Antigravity",
    "gemini-cli": "Gemini CLI",
    "opencode": "OpenCode",
    "windsurf": "Windsurf",
}
TARGET_HOME_ENV = {
    "codex": "CODEX_HOME",
    "claude-code": "CLAUDE_HOME",
    "cursor": "CURSOR_HOME",
    "antigravity": "ANTIGRAVITY_HOME",
    "gemini-cli": "GEMINI_HOME",
    "opencode": "OPENCODE_HOME",
    "windsurf": "WINDSURF_HOME",
}
TARGET_HOME_SUBDIR = {
    "codex": Path(".codex"),
    "claude-code": Path(".claude"),
    "cursor": Path(".cursor"),
    "antigravity": Path(".gemini") / "config",
    "gemini-cli": Path(".gemini"),
    "opencode": Path(".config") / "opencode",
    "windsurf": Path(".codeium") / "windsurf",
}
TARGET_PROJECT_SKILLS_DIR = {
    "codex": Path(".codex") / "skills",
    "claude-code": Path(".claude") / "skills",
    "cursor": Path(".cursor") / "skills",
    "antigravity": Path(".gemini") / "skills",
    "gemini-cli": Path(".gemini") / "skills",
    "opencode": Path(".opencode") / "skills",
    "windsurf": Path(".windsurf") / "skills",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agentfiguregallery")
    subparsers = parser.add_subparsers(dest="command", required=True)

    doctor = subparsers.add_parser("doctor", help="Check local KB readiness and print next commands.")
    doctor.add_argument("--json", action="store_true")

    install_skill = subparsers.add_parser("install-skill", help="Install the lightweight agent skill wrapper.")
    install_skill.add_argument(
        "--target",
        choices=INSTALL_TARGETS + ["all"],
        default="codex",
        help="Target coding agent (or 'all' to auto-detect and install for installed agents).",
    )
    install_skill.add_argument(
        "--scope",
        choices=["personal", "project"],
        default="personal",
        help="Install into the agent's personal skills directory or this project's skills directory.",
    )
    install_skill.add_argument(
        "--dest",
        type=Path,
        help="Destination skills directory. Defaults to the selected target/scope location.",
    )
    install_skill.add_argument("--mode", choices=["copy", "symlink"], default="copy")
    install_skill.add_argument("--force", action="store_true", help="Replace an existing installed skill.")
    install_skill.add_argument("--json", action="store_true")

    cursor_rule = subparsers.add_parser(
        "install-cursor-rule",
        help="Install a Cursor Project Rule that points Cursor Agent to AgentFigureGallery.",
    )
    cursor_rule.add_argument(
        "--project",
        type=Path,
        default=Path.cwd(),
        help="Project root that should receive .cursor/rules/agent-figure-gallery.mdc.",
    )
    cursor_rule.add_argument(
        "--dest",
        type=Path,
        help="Destination Cursor rules directory. Defaults to <project>/.cursor/rules.",
    )
    cursor_rule.add_argument("--force", action="store_true", help="Replace an existing Cursor rule.")
    cursor_rule.add_argument("--json", action="store_true")

    query = subparsers.add_parser("query", help="Resolve a task or plot type to available candidate counts.")
    query.add_argument("--task", default="")
    query.add_argument("--plot-type", default="")
    query.add_argument("--limit", type=int, default=8, help="Show the top N candidate previews in JSON output.")
    query.add_argument("--min-quality", type=float, default=QUALITY_SCORE_FLOOR)
    query.add_argument("--visual-filter", choices=["balanced", "off"], default="balanced")
    query.add_argument("--json", action="store_true")

    gallery = subparsers.add_parser("gallery", help="Generate a reference session, optionally serving the UI.")
    gallery.add_argument("--plot-type", default="", help="Plot type (optional when --daily is set).")
    gallery.add_argument("--task", default="")
    gallery.add_argument("--limit", type=int, default=None, help="Candidate count (default: 12 for --daily, 50 otherwise).")
    gallery.add_argument("--session-id", default="")
    gallery.add_argument("--strategy", choices=["top", "explore", "random"], default="explore")
    gallery.add_argument("--seed", type=int)
    gallery.add_argument("--min-quality", type=float, default=QUALITY_SCORE_FLOOR)
    gallery.add_argument("--visual-filter", choices=["balanced", "off"], default="balanced")
    gallery.add_argument("--daily", action="store_true", help="Open today's mixed Daily Taste Curation deck.")
    gallery.add_argument("--serve", action="store_true")
    gallery.add_argument("--host", default="127.0.0.1")
    gallery.add_argument("--port", type=int, default=8765)

    first_run = subparsers.add_parser(
        "first-run",
        help="Create a starter reference session and optionally open the gallery.",
    )
    first_run.add_argument("--plot-type", default="embedding_plot")
    first_run.add_argument("--task", default="Nature-style embedding map for cell atlas")
    first_run.add_argument("--limit", type=int, default=36)
    first_run.add_argument("--session-id", default="")
    first_run.add_argument("--strategy", choices=["top", "explore", "random"], default="explore")
    first_run.add_argument("--seed", type=int, default=7)
    first_run.add_argument("--min-quality", type=float, default=QUALITY_SCORE_FLOOR)
    first_run.add_argument("--visual-filter", choices=["balanced", "off"], default="balanced")
    first_run.add_argument("--host", default="127.0.0.1")
    first_run.add_argument("--port", type=int, default=8765)
    first_run.add_argument("--open", action="store_true", help="Open the gallery in the default browser and serve it.")
    first_run.add_argument("--serve", action="store_true", help="Serve the gallery without opening a browser.")
    first_run.add_argument("--json", action="store_true")

    serve = subparsers.add_parser("serve", help="Serve the local gallery UI.")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)

    prefer = subparsers.add_parser("prefer", help="Record human preferences for a reference session.")
    prefer.add_argument("--session", required=True)
    prefer.add_argument("--like", nargs="+", action="append", default=[])
    prefer.add_argument("--reject", nargs="+", action="append", default=[])
    prefer.add_argument("--select", nargs="+", action="append", default=[])
    prefer.add_argument("--clear", nargs="+", action="append", default=[])
    prefer.add_argument("--global-like", nargs="+", action="append", default=[])
    prefer.add_argument("--global-reject", nargs="+", action="append", default=[])
    prefer.add_argument("--global-clear", nargs="+", action="append", default=[])
    prefer.add_argument(
        "--tags",
        nargs="+",
        default=[],
        help=f"Optional reason tags ({', '.join(sorted(ALL_REASON_TAGS))}).",
    )
    prefer.add_argument("--note", default="", help="Optional free-text preference note.")

    bundle = subparsers.add_parser("bundle", help="Export selected references for upstream agent action.")
    bundle.add_argument("--session", required=True)
    bundle.add_argument("--copy-scripts", action="store_true")
    bundle.add_argument("--json", action="store_true")

    evolve = subparsers.add_parser(
        "evolve",
        help="Distill personal preferences into LIVING_STYLE_GUIDE.md and inspect taste evolution.",
    )
    evolve.add_argument("--bump", action="store_true", help="Explicitly increment taste generation.")
    evolve.add_argument("--json", action="store_true")

    feedback = subparsers.add_parser(
        "feedback",
        help="Close the post-plot loop by approving a generated figure or locking in a revision rule.",
    )
    feedback.add_argument("--figure", type=Path, required=True, help="Path to the generated figure PNG/PDF.")
    feedback.add_argument("--verdict", choices=["approve", "revise"], required=True)
    feedback.add_argument("--plot-type", default="multi_panel_figure")
    feedback.add_argument("--reason", default="", help="Why this figure passed or should be revised.")
    feedback.add_argument("--tags", nargs="+", default=[], help="Optional reason tags.")
    feedback.add_argument("--code", type=Path, help="Optional plotting script to archive with approved figures.")
    feedback.add_argument("--json", action="store_true")

    notes_cmd = subparsers.add_parser(
        "notes",
        help="Read or mark-synthesized raw daily voice/text taste notes for coding agents.",
    )
    notes_cmd.add_argument("--pending", action="store_true", help="Show only unsynthesized notes.")
    notes_cmd.add_argument("--mark-synthesized", action="store_true", help="Mark all pending notes as synthesized.")
    notes_cmd.add_argument("--limit", type=int, default=20)
    notes_cmd.add_argument("--json", action="store_true")

    inspect_cmd = subparsers.add_parser(
        "inspect",
        help="Audit a rendered figure for clipping/density/saturation and export 2x2 zoom crops.",
    )
    inspect_cmd.add_argument("figure", type=Path, help="Path to rendered PNG/JPG figure.")
    inspect_cmd.add_argument("--out-dir", type=Path, help="Directory for 2x2 zoom crops (default: <figure>_inspect/).")
    inspect_cmd.add_argument("--no-crops", action="store_true", help="Skip saving 2x2 quadrant zoom crops.")
    inspect_cmd.add_argument("--json", action="store_true")

    setup = subparsers.add_parser("setup", help="Download and configure a full KB asset pack.")
    setup.add_argument("--pack", default="public-preview")
    setup.add_argument("--manifest", default="")
    setup.add_argument("--manifest-url", default="")
    setup.add_argument("--mirror", default="", help="Optional mirror base URL or 'github-api' fallback.")
    setup.add_argument("--dry-run", action="store_true")
    setup.add_argument("--force", action="store_true")

    assets = subparsers.add_parser("assets", help="Asset utilities.")
    assets_sub = assets.add_subparsers(dest="assets_command", required=True)
    download = assets_sub.add_parser("download", help="Download an asset pack.")
    download.add_argument("--pack", default="minimal")

    return parser


def root() -> Path:
    for key in ["AGENT_FIGURE_GALLERY_ROOT", "DRAWING_KB_ROOT"]:
        value = os.environ.get(key)
        if value:
            return Path(value).expanduser().resolve()
    return Path(__file__).resolve().parents[1]


def flatten_ids(groups: list[list[str]]) -> list[str]:
    return [candidate_id for group in groups for candidate_id in group]


def skills_dir(target: str, scope: str = "personal") -> Path:
    if target not in INSTALL_TARGETS:
        raise ValueError(f"Unsupported install target: {target}")
    if scope == "project":
        return Path.cwd().resolve() / TARGET_PROJECT_SKILLS_DIR[target]
    home_env = os.environ.get(TARGET_HOME_ENV[target])
    if home_env:
        return Path(home_env).expanduser().resolve() / "skills"
    return Path.home() / TARGET_HOME_SUBDIR[target] / "skills"


def skill_source_dir(kb_root: Path) -> Path:
    return kb_root / "skills" / "agent-figure-gallery"


def agent_prompt(target: str = "codex") -> str:
    label = TARGET_LABELS.get(target, target)
    return (
        f"In {label}, read the agent-figure-gallery skill, then use AgentFigureGallery "
        "before writing publication figure code."
    )


def cursor_rule_text(kb_root: Path) -> str:
    return f"""---
description: Use AgentFigureGallery before writing publication-quality scientific plotting code.
alwaysApply: false
---

# AgentFigureGallery

Use AgentFigureGallery when the user asks for a scientific plot, publication figure, Nature/Cell/Science-style visualization, or figure refinement.

KB root:

```bash
export AGENT_FIGURE_GALLERY_ROOT={kb_root}
```

Workflow:

1. Query references before writing final plotting code.
2. Open a visible gallery for human like/reject/select feedback when visual taste matters.
3. Export the selected reference bundle.
4. Use selected candidate IDs and source metadata as visual/code guidance.

Commands:

```bash
agentfiguregallery query --task "<user plotting task>"
agentfiguregallery gallery --plot-type <plot_type> --task "<user plotting task>" --limit 50 --serve
agentfiguregallery bundle --session <session_id>
```

Rules:

- Preserve stable candidate IDs in notes and commit messages.
- Treat `like` and `reject` as plot-type preferences.
- Treat `global_like` and `global_reject` as reusable cross-task taste memory.
- Do not use rejected or globally rejected references as style guidance.
- If no reference fits, ask the human to reject weak candidates and generate another gallery.
"""


def load_index() -> dict:
    return load_resolved_index(root())


def plot_type_counts(candidates: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in candidates:
        key = item.get("plot_type") or item.get("primary_plot_type") or "unknown"
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def command_doctor(args: argparse.Namespace) -> int:
    kb_root = root()
    index_path = kb_root / "data" / "reference_candidate_index.json"
    skill_path = skill_source_dir(kb_root) / "SKILL.md"
    agent_skills = {
        target: {
            "label": TARGET_LABELS[target],
            "installed": (skills_dir(target) / SKILL_NAME / "SKILL.md").exists(),
            "path": str(skills_dir(target) / SKILL_NAME / "SKILL.md"),
            "scope": "personal",
        }
        for target in INSTALL_TARGETS
    }
    frontend_path = kb_root / "frontend" / "reference_gallery" / "index.html"
    manifest_path = kb_root / "manifests" / "resource_manifest.json"
    hub_manifest_url = "https://huggingface.co/datasets/dsadd4/AgentFigureGallery/resolve/main/resource_manifest.json"

    index = load_index()
    candidates = index.get("candidates", [])
    counts = plot_type_counts(candidates)
    checks = {
        "candidate_index": index_path.exists(),
        "skill": skill_path.exists(),
        "frontend": frontend_path.exists(),
        "full_public_manifest": manifest_path.exists(),
    }
    profile = peek_taste_profile(kb_root)
    payload = {
        "version": __version__,
        "root": str(kb_root),
        "active_pack": index.get("_active_pack", "unknown"),
        "ok": all(checks.values()) and bool(candidates),
        "checks": checks,
        "candidate_total": len(candidates),
        "plot_type_counts": counts,
        "agent_skill": str(skill_path),
        "agent_skills": agent_skills,
        "codex_skill": agent_skills["codex"],
        "evolution": {
            "generation": int(profile.get("generation", 1)),
            "profile_dir": str(profile_dir(kb_root)),
            "living_style_guide": str(living_style_guide_file(kb_root)),
            "stats": profile.get("stats", {}),
            "anti_patterns": len(profile.get("anti_patterns", [])),
            "approved_anchors": len(profile.get("approved_anchors", [])),
        },
        "recommended_commands": [
            "agentfiguregallery install-skill --target all",
            "agentfiguregallery first-run --open",
            "agentfiguregallery evolve",
            "agentfiguregallery query --task \"Nature-style embedding map for cell atlas\"",
            f"agentfiguregallery setup --pack full-public --manifest-url {hub_manifest_url}",
        ],
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        print(f"AgentFigureGallery {payload['version']}")
        print(f"root: {payload['root']}")
        for name, passed in checks.items():
            print(f"{'OK' if passed else 'MISSING'} {name}")
        print(f"candidate_total: {payload['candidate_total']} ({payload['active_pack']})")
        evo = payload["evolution"]
        print(
            f"taste_memory: Iteration {evo['generation']} ({evo['profile_dir']}) | "
            f"likes={evo['stats'].get('total_likes', 0)} rejects={evo['stats'].get('total_rejects', 0)} "
            f"anti_patterns={evo['anti_patterns']} approved={evo['approved_anchors']}"
        )
        if counts:
            print("plot_types:")
            for plot_type, count in counts.items():
                print(f"  {plot_type}: {count}")
        print(f"agent_skill: {payload['agent_skill']}")
        for target, skill in payload["agent_skills"].items():
            installed = skill["installed"]
            print(f"{'OK' if installed else 'MISSING'} {target}_skill: {skill['path']}")
        print("next:")
        for command in payload["recommended_commands"]:
            print(f"  {command}")
    return 0 if payload["ok"] else 1


def _detect_installed_targets() -> list[str]:
    detected: list[str] = []
    for target in INSTALL_TARGETS:
        home_env = os.environ.get(TARGET_HOME_ENV[target])
        base = Path(home_env).expanduser().resolve() if home_env else (Path.home() / TARGET_HOME_SUBDIR[target])
        if base.exists():
            detected.append(target)
    return detected or ["codex", "claude-code"]


def _install_one_skill(
    kb_root: Path,
    source_dir: Path,
    target: str,
    scope: str,
    dest_override: Path | None,
    mode: str,
    force: bool,
) -> dict:
    dest_dir = (dest_override or skills_dir(target, scope)).expanduser().resolve()
    install_dir = dest_dir / source_dir.name
    if install_dir.resolve() == source_dir.resolve():
        raise SystemExit(f"Refusing to overwrite skill source directory in place: {source_dir}")
    action = "exists"

    if install_dir.exists() or install_dir.is_symlink():
        if force:
            if install_dir.is_symlink() or install_dir.is_file():
                install_dir.unlink()
            else:
                shutil.rmtree(install_dir)
        else:
            return {
                "target": target,
                "target_label": TARGET_LABELS[target],
                "scope": scope,
                "action": action,
                "source": str(source_dir),
                "installed": str(install_dir),
                "root": str(kb_root),
                "shell": f"export AGENT_FIGURE_GALLERY_ROOT={kb_root}",
                "prompt": agent_prompt(target),
            }

    dest_dir.mkdir(parents=True, exist_ok=True)
    if mode == "symlink":
        install_dir.symlink_to(source_dir, target_is_directory=True)
        action = "symlinked"
    else:
        shutil.copytree(source_dir, install_dir)
        action = "copied"

    return {
        "target": target,
        "target_label": TARGET_LABELS[target],
        "scope": scope,
        "action": action,
        "source": str(source_dir),
        "installed": str(install_dir),
        "root": str(kb_root),
        "shell": f"export AGENT_FIGURE_GALLERY_ROOT={kb_root}",
        "prompt": agent_prompt(target),
    }


def command_install_skill(args: argparse.Namespace) -> int:
    kb_root = root()
    source_dir = skill_source_dir(kb_root)
    if not (source_dir / "SKILL.md").exists():
        raise SystemExit(f"Missing skill source: {source_dir}")

    if args.target == "all":
        targets = _detect_installed_targets()
        results = [
            _install_one_skill(
                kb_root,
                source_dir,
                t,
                args.scope,
                (args.dest / t) if args.dest else None,
                args.mode,
                args.force,
            )
            for t in targets
        ]
        if args.json:
            print(json.dumps({"targets": targets, "results": results}, indent=2, ensure_ascii=True))
        else:
            for res in results:
                print(f"[{res['target']}] skill {res['action']}: {res['installed']}")
            print(f"shell: export AGENT_FIGURE_GALLERY_ROOT={kb_root}")
        return 0

    payload = _install_one_skill(kb_root, source_dir, args.target, args.scope, args.dest, args.mode, args.force)
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        if payload["action"] == "exists":
            print(f"skill already installed: {payload['installed']}")
            print(f"refresh with: agentfiguregallery install-skill --target {args.target} --force")
        else:
            print(f"skill {payload['action']}: {payload['installed']}")
        print(f"shell: {payload['shell']}")
        print(f"prompt: {payload['prompt']}")
    return 0


def command_install_cursor_rule(args: argparse.Namespace) -> int:
    kb_root = root()
    project_root = args.project.expanduser().resolve()
    rules_dir = (args.dest or (project_root / ".cursor" / "rules")).expanduser().resolve()
    rule_path = rules_dir / "agent-figure-gallery.mdc"
    action = "exists"

    existed_before = rule_path.exists()
    if existed_before and not args.force:
        payload = {
            "target": "cursor-rule",
            "action": action,
            "project": str(project_root),
            "installed": str(rule_path),
            "root": str(kb_root),
            "prompt": "In Cursor, use the agent-figure-gallery project rule before writing publication figure code.",
        }
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=True))
        else:
            print(f"Cursor rule already installed: {rule_path}")
            print("refresh with: agentfiguregallery install-cursor-rule --force")
            print(f"prompt: {payload['prompt']}")
        return 0

    rules_dir.mkdir(parents=True, exist_ok=True)
    rule_path.write_text(cursor_rule_text(kb_root), encoding="utf-8")
    action = "updated" if existed_before else "written"
    payload = {
        "target": "cursor-rule",
        "action": action,
        "project": str(project_root),
        "installed": str(rule_path),
        "root": str(kb_root),
        "prompt": "In Cursor, use the agent-figure-gallery project rule before writing publication figure code.",
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        print(f"Cursor rule {action}: {rule_path}")
        print(f"prompt: {payload['prompt']}")
    return 0


def infer_plot_type(task: str, explicit: str) -> str:
    return str(infer_query_intent(task, explicit).get("plot_type") or "multi_panel_figure")


def command_query(args: argparse.Namespace) -> int:
    index = load_index()
    intent = infer_query_intent(args.task, args.plot_type)
    plot_type = str(intent.get("plot_type") or infer_plot_type(args.task, args.plot_type))
    candidates = index.get("candidates", [])
    counts = plot_type_counts(candidates)
    top_candidates: list[dict] = []
    low_quality_count = 0
    visual_filtered_count = 0
    kb_root = root()
    profile = load_taste_profile(kb_root)
    for candidate in candidates:
        if (candidate.get("plot_type") or candidate.get("primary_plot_type")) != plot_type:
            continue
        assessment = quality_assessment(candidate, min_quality=args.min_quality)
        if not assessment["passes"]:
            low_quality_count += 1
            continue
        visual_assessment = visual_matrix_assessment(kb_root, candidate, plot_type, mode=args.visual_filter)
        if not visual_assessment["passes"]:
            visual_filtered_count += 1
            continue
        relevance, reasons = candidate_relevance(candidate, intent)
        taste_boost, taste_reasons = score_candidate_with_taste(kb_root, candidate, profile, enable_visual=False)
        retrieval_score = float(candidate.get("quality_score") or 0) + relevance + taste_boost
        top_candidates.append(
            {
                "candidate_id": candidate.get("stable_candidate_id") or candidate.get("candidate_id"),
                "plot_type": candidate.get("plot_type"),
                "quality_score": candidate.get("quality_score"),
                "taste_score": taste_boost,
                "taste_reasons": taste_reasons,
                "retrieval_score": round(retrieval_score, 3),
                "relevance_reasons": reasons,
                "preview_path": candidate.get("preview_path") or candidate.get("preview_path_rel"),
                "source_repo": candidate.get("source_repo") or candidate.get("repo"),
                "summary": candidate.get("why_suggested") or candidate.get("summary"),
                "visual_assessment": visual_assessment,
            }
        )
    top_candidates.sort(key=lambda item: (-(float(item.get("retrieval_score") or 0)), item.get("candidate_id") or ""))
    payload = {
        "taste_generation": int(profile.get("generation", 1)),
        "living_style_guide": str(living_style_guide_file(kb_root)),
        "resolved": {"plot_type": plot_type, "facets": intent.get("facets", {})},
        "plot_type_candidates": intent.get("plot_type_candidates", []),
        "available_candidates": counts.get(plot_type, 0),
        "low_quality_filtered": low_quality_count,
        "visual_filtered": visual_filtered_count,
        "min_quality": args.min_quality,
        "visual_filter": args.visual_filter,
        "selectable_by_plot_type": counts,
        "top_candidates": top_candidates[: max(0, args.limit)],
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        print(f"resolved plot_type: {plot_type}")
        if intent.get("facets"):
            print(f"resolved facets: {json.dumps(intent.get('facets'), ensure_ascii=True)}")
        print(f"available candidates: {payload['available_candidates']}")
        print(f"low-quality filtered at min_quality {args.min_quality:g}: {low_quality_count}")
        print(f"visual filtered: {visual_filtered_count}")
        if top_candidates:
            print("top candidates:")
            for item in top_candidates[: max(0, args.limit)]:
                print(
                    f"  {item['candidate_id']}: retrieval={item['retrieval_score']} "
                    f"quality={item.get('quality_score')} source={item.get('source_repo')}"
                )
    return 0


def command_gallery(args: argparse.Namespace) -> int:
    if getattr(args, "daily", False):
        daily_limit = 12 if args.limit is None else args.limit
        session = generate_daily_session(
            root=root(),
            limit=max(4, min(30, daily_limit)),
            seed=args.seed,
            min_quality=args.min_quality,
        )
    else:
        if not args.plot_type:
            raise SystemExit("error: --plot-type is required unless --daily is specified.")
        session = generate_session(
            root=root(),
            plot_type=args.plot_type,
            task=args.task or f"Reference session for {args.plot_type}",
            limit=50 if args.limit is None else args.limit,
            session_id=args.session_id or "",
            strategy=args.strategy,
            seed=args.seed,
            min_quality=args.min_quality,
            visual_filter=args.visual_filter,
        )
    print(f"session: {session['session_id']}")
    print(f"candidates: {len(session.get('candidates', []))}")
    print(f"session_json: {session['paths']['session_json']}")
    if args.serve:
        run_server(root=root(), host=args.host, port=args.port)
    return 0


def command_notes(args: argparse.Namespace) -> int:
    kb_root = root()
    if args.mark_synthesized:
        count = mark_taste_notes_synthesized(kb_root)
        payload = {"marked_synthesized": count}
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print(f"marked {count} taste notes as synthesized.")
        return 0
    notes = load_taste_notes(kb_root, limit=args.limit, pending_only=args.pending)
    if args.json:
        print(json.dumps({"count": len(notes), "notes": notes}, indent=2, ensure_ascii=False))
    else:
        if not notes:
            print("No taste notes found.")
        for n in notes:
            tags = f" [{', '.join(n.get('tags') or [])}]" if n.get("tags") else ""
            status = "done" if n.get("synthesized") else "pending"
            print(f"[{status}] {n.get('date')} | {n.get('verdict')} | {n.get('candidate_id') or n.get('plot_type')}{tags}: {n.get('critique')}")
    return 0


def command_first_run(args: argparse.Namespace) -> int:
    kb_root = root()
    session = generate_session(
        root=kb_root,
        plot_type=args.plot_type,
        task=args.task,
        limit=args.limit,
        session_id=args.session_id or "",
        strategy=args.strategy,
        seed=args.seed,
        min_quality=args.min_quality,
        visual_filter=args.visual_filter,
    )
    url_host = "127.0.0.1" if args.host in {"0.0.0.0", "::"} else args.host
    url = f"http://{url_host}:{args.port}/"
    if args.open or args.serve:
        first_step = f"Open the running gallery at {url}."
    else:
        first_step = f"Run: agentfiguregallery serve --host {args.host} --port {args.port}"
    next_steps = [
        first_step,
        "Like, reject, or select examples that match the figure style you want.",
        f"Run: agentfiguregallery bundle --session {session['session_id']}",
    ]
    payload = {
        "session": session["session_id"],
        "candidates": len(session.get("candidates", [])),
        "session_json": session["paths"]["session_json"],
        "gallery_url": url,
        "next_steps": next_steps,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        print(f"session: {payload['session']}")
        print(f"candidates: {payload['candidates']}")
        print(f"session_json: {payload['session_json']}")
        print(f"gallery_url: {payload['gallery_url']}")
        print("next:")
        for step in next_steps:
            print(f"- {step}")
    if args.open:
        import threading
        import webbrowser

        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    if args.open or args.serve:
        print("Serving gallery; press Ctrl-C to stop.", flush=True)
        return run_server(root=kb_root, host=args.host, port=args.port)
    return 0


def command_assets(args: argparse.Namespace) -> int:
    if args.assets_command != "download":
        raise SystemExit(f"Unsupported assets command: {args.assets_command}")
    import subprocess
    import sys

    script = root() / "scripts" / "download_assets.py"
    return subprocess.call([sys.executable, str(script), "--pack", args.pack], cwd=root())


def command_prefer(args: argparse.Namespace) -> int:
    kb_root = root()
    session_json = resolve_session(kb_root, args.session)
    actions = [
        ("like", flatten_ids(args.like)),
        ("reject", flatten_ids(args.reject)),
        ("select", flatten_ids(args.select)),
        ("clear", flatten_ids(args.clear)),
        ("global_like", flatten_ids(args.global_like)),
        ("global_reject", flatten_ids(args.global_reject)),
        ("global_clear", flatten_ids(args.global_clear)),
    ]
    updated = None
    active_actions = [(action, ids) for action, ids in actions if ids]
    if not active_actions:
        raise SystemExit("No preference action supplied.")
    updated = None
    for idx, (action, ids) in enumerate(active_actions):
        is_last = idx == len(active_actions) - 1
        updated = update_preference(
            kb_root,
            session_json,
            {
                "session": str(session_json),
                "candidate_ids": ids,
                "action": action,
                "tags": args.tags if is_last else [],
                "note": args.note if is_last else "",
            },
        )
    evo = updated.get("evolution", {})
    print(f"session: {updated.get('session_id')}")
    print(f"preferences: {session_json.parent / 'preferences.json'}")
    print(f"taste_iteration: Iteration {evo.get('generation', 1)} ({evo.get('living_style_guide_path', '')})")
    print(json.dumps(updated.get("status_counts", {}), indent=2, ensure_ascii=True))
    return 0


def command_evolve(args: argparse.Namespace) -> int:
    kb_root = root()
    summary = evolve_profile(kb_root, bump_generation=args.bump)
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=True))
    else:
        print(f"Taste Memory Iteration: Iteration {summary['generation']}")
        print(f"Profile dir: {summary['profile_dir']}")
        print(f"Living style guide: {summary['living_style_guide_path']}")
        stats = summary.get("stats", {})
        print(
            f"Signals: likes={stats.get('total_likes', 0)} selects={stats.get('total_selects', 0)} "
            f"rejects={stats.get('total_rejects', 0)} approved={stats.get('approved_figures', 0)} "
            f"anti_patterns={len(summary.get('anti_patterns', []))}"
        )
        if summary.get("top_sources"):
            print("Top preferred sources:")
            for item in summary["top_sources"]:
                print(f"  + {item['source']} ({item['weight']:+.2f})")
        if summary.get("anti_patterns"):
            print("Active anti-patterns:")
            for item in summary["anti_patterns"][:8]:
                print(f"  - [{item.get('plot_type', 'all')}] {item['rule']} (x{item.get('count', 1)})")
    return 0


def command_feedback(args: argparse.Namespace) -> int:
    kb_root = root()
    result = record_figure_feedback(
        kb_root,
        figure_path=args.figure,
        verdict=args.verdict,
        plot_type=args.plot_type,
        reason=args.reason,
        tags=args.tags,
        code_path=args.code,
    )
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        print(f"Recorded figure {result['verdict']} -> Iteration {result['generation']}")
        if result.get("anchor"):
            print(f"Saved personal gold anchor: {result['anchor']['anchor_id']} -> {result['anchor']['figure_path']}")
        print(f"Updated living style guide: {result['living_style_guide']}")
    return 0


def command_inspect(args: argparse.Namespace) -> int:
    import sys

    try:
        result = inspect_figure(
            args.figure,
            root=root(),
            out_dir=args.out_dir,
            make_crops=not args.no_crops,
        )
    except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
        print(f"Inspect error: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        m = result["metrics"]
        status = "PASS" if result["ok"] else f"FIX ({result['fix_count']} blockers)"
        print(f"Inspect [{status}]: {result['figure']}")
        print(
            f"  size={m['width_px']}x{m['height_px']}px | "
            f"density={m['grid_occupancy']*100:.1f}% | "
            f"mean_sat={m['mean_saturation']:.2f}"
        )
        for item in result["findings"]:
            print(f"  [{item['severity']}] ({item['code']}) {item['message']}")
        if result["zoom_crops"]:
            print("  zoom_crops (open each image to verify zero text/dot overlap):")
            for crop in result["zoom_crops"]:
                print(f"    - {crop}")
    return 0 if result["ok"] else 1


def command_bundle(args: argparse.Namespace) -> int:
    kb_root = root()
    session_json = resolve_session(kb_root, args.session)
    bundle = export_bundle(kb_root, session_json, copy_scripts=args.copy_scripts)
    if args.json:
        print(json.dumps(bundle, indent=2, ensure_ascii=True))
    else:
        print(f"session: {bundle.get('session_id')}")
        print(f"bundle_json: {bundle.get('paths', {}).get('bundle_json')}")
        print(f"selected_references: {len(bundle.get('selected_references', []))}")
    return 0


def command_setup(args: argparse.Namespace) -> int:
    import subprocess
    import sys

    script = root() / "scripts" / "setup_full_kb.py"
    cmd = [sys.executable, str(script), "--pack", args.pack, "--root", str(root())]
    if args.manifest_url:
        cmd.extend(["--manifest-url", args.manifest_url])
    if args.manifest:
        cmd.extend(["--manifest", args.manifest])
    if getattr(args, "mirror", ""):
        cmd.extend(["--mirror", args.mirror])
    if args.dry_run:
        cmd.append("--dry-run")
    if args.force:
        cmd.append("--force")
    return subprocess.call(cmd, cwd=root())


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "doctor":
        return command_doctor(args)
    if args.command == "install-skill":
        return command_install_skill(args)
    if args.command == "install-cursor-rule":
        return command_install_cursor_rule(args)
    if args.command == "query":
        return command_query(args)
    if args.command == "gallery":
        return command_gallery(args)
    if args.command == "first-run":
        return command_first_run(args)
    if args.command == "serve":
        return run_server(root=root(), host=args.host, port=args.port)
    if args.command == "prefer":
        return command_prefer(args)
    if args.command == "bundle":
        return command_bundle(args)
    if args.command == "evolve":
        return command_evolve(args)
    if args.command == "feedback":
        return command_feedback(args)
    if args.command == "notes":
        return command_notes(args)
    if args.command == "inspect":
        return command_inspect(args)
    if args.command == "setup":
        return command_setup(args)
    if args.command == "assets":
        return command_assets(args)
    raise SystemExit(f"Unsupported command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
