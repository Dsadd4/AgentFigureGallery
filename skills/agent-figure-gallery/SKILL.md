---
name: agent-figure-gallery
description: Self-evolving visual taste memory and scientific figure reference gallery for coding agents. Query visual references, learn from human likes/rejects and reason tags, read the personal LIVING_STYLE_GUIDE.md, export reference bundles, and close the loop after plotting so figure aesthetics continuously improve.
---

# Agent Figure Gallery (v0.2 — Self-Evolving Taste Memory)

## Core Rule

Treat this skill as a lightweight controller backed by two cleanly separated locations:

- **Knowledge Base (code & visual corpus)**: `AGENT_FIGURE_GALLERY_ROOT=/path/to/AgentFigureGallery`
- **Personal Taste Memory (persistent, git-safe)**: `~/.agentfiguregallery/` (override via `AFG_PROFILE_DIR`)
  - `preferences.json`: cross-session likes, rejects, and reason tags
  - `taste_profile.json`: learned source, facet, library, and visual-signature weights (`Iteration N`)
  - `LIVING_STYLE_GUIDE.md`: auto-distilled aesthetic rules, preferred anchors, and enforced anti-patterns
  - `approved_gallery/`: human-approved personal gold figures and scripts

## Self-Evolving Workflow

1. **Read the user's Living Style Guide first** (if present):
   ```bash
   cat ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md
   ```
   Or refresh and inspect via:
   ```bash
   agentfiguregallery evolve
   ```
2. **Query references** (automatically ranked by quality, task facets, and learned personal taste):
   ```bash
   agentfiguregallery query --task "<user task>"
   ```
3. **Open the browser gallery** for visual human-in-the-loop selection:
   ```bash
   agentfiguregallery gallery --plot-type <plot_type> --task "<user task>" --min-quality 40 --visual-filter balanced --limit 50 --serve
   ```
4. **Record preferences + lightweight reason tags** (updates `taste_profile.json` and `LIVING_STYLE_GUIDE.md` immediately):
   ```bash
   agentfiguregallery prefer --session <session_id> --like <ID> --select <ID> --tags clean_palette zoom_detail
   agentfiguregallery prefer --session <session_id> --global-reject <ID> --tags harsh_colors label_overlap --note "<rule>"
   ```
5. **Export the evolved reference bundle**:
   ```bash
   agentfiguregallery bundle --session <session_id> --copy-scripts
   ```
6. **Generate publication-quality plotting code** following `LIVING_STYLE_GUIDE.md`, `selected_references`, `approved_anchors`, and strictly obeying all `anti_patterns`.
7. **Close the evolution loop after rendering** so every iteration makes future figures sharper:
   - If the user approves the figure:
     ```bash
     agentfiguregallery feedback --figure <out.png> --verdict approve --plot-type <plot_type> --code <script.py> --reason "<what worked>"
     ```
   - If the user requests revisions or rejects a visual choice:
     ```bash
     agentfiguregallery feedback --figure <out.png> --verdict revise --plot-type <plot_type> --reason "<anti-pattern to never repeat>"
     ```

## Taxonomy & Quality Rules

Treat `plot_type` as a compatibility selector and prefer session `facets` when judging fit:

- `multi_panel_figure` is a layout facet (`layout=multi_panel`), not a statistical chart type.
- `benchmark_performance` is an analysis task; avoid turning every benchmark into monotone bars.
- `microscopy_panel` is image evidence; `embedding_plot` combines scatter grammar with manifold semantics.
- Use `--min-quality 40 --visual-filter balanced` by default; use `--visual-filter off` only for raw audits.

## Reason Tags

- Positive: `clean_palette`, `high_density`, `clear_hierarchy`, `zoom_detail`, `direct_labels`, `compact_layout`
- Negative (auto-added to anti-patterns): `harsh_colors`, `too_sparse`, `cluttered`, `label_overlap`, `heavy_grid`, `monotone_style`
