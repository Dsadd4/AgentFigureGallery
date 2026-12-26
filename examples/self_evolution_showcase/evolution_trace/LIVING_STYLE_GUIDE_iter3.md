# Personal Living Style Guide (Iteration 3)

> Auto-distilled by **AgentFigureGallery** from your personal visual preferences and figure verdicts.
> Coding agents MUST read this file alongside `reference_bundle.json` before writing plotting code.

## Evolution Snapshot

- **Iteration**: `Iteration 3`
- **Preference Signals**: 90 likes / 2 selects / 1 rejects
- **Approved Personal Gold Figures**: 0
- **Enforced Anti-Patterns**: 6
- **Last Evolved**: `2026-12-26T01:22:28.546323+00:00`

## Learned Aesthetic Preferences (What To Preserve)

- **`clean_palette`** (x1): Prefer low-saturation, publication-grade color palettes with clear semantic roles.
- **`clear_hierarchy`** (x1): Maintain a strong visual anchor panel and subordinate supporting panels.
- **`compact_layout`** (x1): Use balanced multi-panel spacing with aligned panel letters and tight margins.
- **`direct_labels`** (x1): Use clean direct labels instead of bulky boxed legends that crowd the plot.
- **`high_density`** (x1): Prefer high information density with rich real data rather than sparse filler panels.
- **`zoom_detail`** (x1): Include overview-to-zoom insets with crisp leader lines where fine structure matters.

### Learned Visual Signature
- White background balance: ~81% | Mean color saturation: 0.09 (low-saturation publication palette) | Ink density: ~19%

### Trusted Reference Sources
- `YongxinLiu/MicrobiomeStatPlot` (taste weight `+15.0`)
- `KULL-Centre/AF2chi` (taste weight `+14.4`)
- `berenslab/mini-atlas` (taste weight `+13.6`)
- `jump-cellpainting/2024_Chandrasekaran_NatureMethods_CPJUMP1` (taste weight `+12.8`)
- `Drawing` (taste weight `+8.0`)
- `shahlab/hypoxia-multiomics` (taste weight `+6.0`)

## Enforced Anti-Patterns (Never Repeat)

- [embedding_plot] Avoid harsh default/rainbow color schemes and clashing high-saturation fills. *(reinforced x1)*
- [embedding_plot] Avoid heavy background gridlines, dark bar outlines, and boxed legend frames. *(reinforced x1)*
- [embedding_plot] Avoid heavy background grids and labels colliding with scatter points *(reinforced x1)*
- [multi_panel_figure] Avoid repeating the same chart type across consecutive panels or rows. *(reinforced x1)*
- [multi_panel_figure] Do not repeat scatter plots in panel b right next to panel a; switch panel b to alluvial flow + dot matrix and preserve crisp dot edge definition. *(reinforced x1)*
- [embedding_plot] Never allow text labels, tick labels, or legends to collide with points, lines, or borders. *(reinforced x1)*
