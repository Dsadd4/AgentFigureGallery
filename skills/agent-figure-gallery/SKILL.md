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
  - `taste_tokens.json`: machine-readable colors, typography, dot-edge, and layout diversity tokens consumed by `agentfiguregallery.plotkit`
  - `LIVING_STYLE_GUIDE.md`: auto-distilled aesthetic rules, preferred anchors, and enforced anti-patterns
  - `approved_gallery/`: human-approved personal gold figures and scripts

## Self-Evolving Workflow

1. **Read the user's Living Style Guide & synthesize any new daily taste notes first** (if present):
   ```bash
   cat ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md
   agentfiguregallery notes --pending
   ```
   If the user has recorded new daily voice/text taste notes in `~/.agentfiguregallery/taste_notes.jsonl` (shown as pending), synthesize those verbatim critiques into durable aesthetic rules inside the preserved `<!-- AGENT_SYNTHESIZED_TASTE_BEGIN --> ... <!-- AGENT_SYNTHESIZED_TASTE_END -->` block of `~/.agentfiguregallery/LIVING_STYLE_GUIDE.md` (and update `~/.agentfiguregallery/taste_tokens.json` if needed), then mark them synthesized:
   ```bash
   agentfiguregallery notes --mark-synthesized
   ```
   *(The `AGENT_SYNTHESIZED_TASTE` block and `taste_tokens.json` are preserved across `notes --mark-synthesized` and future evolutions.)*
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
6. **Generate publication-quality plotting code adapted to the user's data and story** — never force a fixed grid. Use `agentfiguregallery.plotkit.FigureCanvas` at any journal geometry (e.g., single-column portrait `92×168 mm`, asymmetric hero + right-sidebar `196×112 mm`, compact single-row strip `185×70 mm`, `2×2`, or full multi-panel plates): `cv.ax(x, y, w, h)` returns a standard Matplotlib `Axes` pre-styled with `~/.agentfiguregallery/taste_tokens.json`, so you can freely draw **any** domain-appropriate chart (Kaplan-Meier survival, Forest plots, Volcano plots, 2D phase/contour diagrams, ROC/PR curves, stacked bars, paired slopegraphs, etc.) and mix in the 7 optional primitives (`draw_manifold_zoom`, `draw_alluvial_flow`, `draw_dot_matrix`, `draw_half_violin`, `draw_score_matrix`, `draw_cohort_heatmap`, `draw_scaling_zoom`) whenever they fit. Always obey `LIVING_STYLE_GUIDE.md` and `enforced_anti_patterns`.
7. **Inspect the rendered figure before delivery** (zero clipping, zero overlap):
   ```bash
   agentfiguregallery inspect <out.png>
   ```
   Fix every `[FIX]` finding and open each 2x2 zoom crop in `<out>_inspect/` to visually confirm zero label collisions before showing the final figure.
8. **Close the evolution loop after rendering** so every iteration makes future figures sharper:
   - If the user approves the figure:
     ```bash
     agentfiguregallery feedback --figure <out.png> --verdict approve --plot-type <plot_type> --code <script.py> --reason "<what worked>"
     ```
   - If the user requests revisions or rejects a visual choice:
     ```bash
     agentfiguregallery feedback --figure <out.png> --verdict revise --plot-type <plot_type> --reason "<anti-pattern to never repeat>"
     ```
9. **Make the figure clickable (only when the user wants it for a web page or a review)**: the drawn picture stays as it is, the plotting script also writes down what lies where. Use `agentfiguregallery.interactive.LiveFigure` and read `docs/INTERACTIVE_FIGURES.md` first. Choose per panel what a click should answer (which sample is this, what does this value mean, how was it made), and attach the method text and the table to every panel. Check that the marks sit on what they describe before showing the page.

## Taxonomy & Quality Rules

Treat `plot_type` as a compatibility selector and prefer session `facets` when judging fit:

- `multi_panel_figure` is a layout facet (`layout=multi_panel`), not a statistical chart type.
- `benchmark_performance` is an analysis task; avoid turning every benchmark into monotone bars.
- `microscopy_panel` is image evidence; `embedding_plot` combines scatter grammar with manifold semantics.
- Use `--min-quality 40 --visual-filter balanced` by default; use `--visual-filter off` only for raw audits.

## Reason Tags

- Positive: `clean_palette`, `high_density`, `clear_hierarchy`, `zoom_detail`, `direct_labels`, `compact_layout`
- Negative (auto-added to anti-patterns): `harsh_colors`, `too_sparse`, `cluttered`, `label_overlap`, `heavy_grid`, `monotone_style`
