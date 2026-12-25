# Self-Evolution Showcase (100% Synthetic Data)

This standalone example demonstrates how **AgentFigureGallery** evolves figure quality across generations on the exact same synthetic single-cell + spatial immunology dataset:

- **Gen 0 (Prompt-only)**: default matplotlib styling, harsh primary colors, heavy gridlines, legend overlapping points, flat single panel.
- **Gen 1 (Reference-guided)**: cleaner axes and publication palette from initial visual retrieval, but still single-panel with text overlapping clusters.
- **Gen 3 (Self-Evolved Taste Memory)**: after 3 rounds of `like` / `reject` reason tags and `LIVING_STYLE_GUIDE.md` distillation — coordinated 5-panel publication layout (`a–e`), overview-to-zoom insets with leader lines, consistent semantic colors, zero gridlines, and zero label collisions.

## Evolution Overview

![Gen 0 to Gen 3 Evolution](figures/showcase_evolution_hero.png)

## Gen 3 Multi-Panel Output

![Gen 3 Nature-caliber Plate](figures/showcase_gen3_nature_plate.png)

## Reproduce Locally

All data are generated synthetically inside `render_showcase.py` (requires `numpy`, `scipy`, `matplotlib`, `Pillow`):

```bash
python examples/self_evolution_showcase/render_showcase.py
```

Outputs are written to `examples/self_evolution_showcase/figures/` (`PNG` + vector `PDF`).
