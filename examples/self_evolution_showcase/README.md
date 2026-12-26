# Self-Evolution Showcase (100% Synthetic Data)

This standalone example demonstrates how **AgentFigureGallery** evolves a scientific figure across 3 concrete preference iterations on the exact same synthetic dataset:

- **Prompt-only (Baseline)**: default matplotlib styling, harsh primary colors, heavy gridlines, boxed legend occluding data, flat single panel (while keeping crisp outlined dot shapes).
- **Iteration 1 (Reference-guided)**: after the first retrieval session (`embedding_plot`), axes and palette become publication-clean while preserving crisp dot rims—but it remains a single panel with labels sitting on points.
- **Iteration 3 (Taste-Evolved)**: after 3 rounds of real `prefer` / `feedback --verdict revise` / `evolve` cycles (including the explicit human anti-pattern *"do not repeat scatter plots in panel b right next to panel a; switch panel b to alluvial flow + dot matrix and preserve crisp dot edge definition"*), producing a **6-panel non-homogenous Nature-caliber plate** (`a–f`):
  - **a**: Immune manifold with tactile foreground dots + transition zoom inset + regression sub-panel
  - **b**: Niche-to-state alluvial flow + signaling pathway dot matrix (eliminating scatter repetition)
  - **c**: Dose-response half-violins with crisp outlined jitter dots
  - **d**: Compact numeric benchmark score matrix
  - **e**: Cohort-level annotated heatmap (`Responder` vs `Non-responder`) with top score strip, stage bar, active % bars, and correlation bars
  - **f**: Two-tier scaling overview → high-budget zoom (`+7.6%`) + `1×3` mini overlapping error distributions

## Evolution Overview

![Prompt-only to Iteration 3 Evolution](figures/showcase_evolution_hero.png)

## Iteration 3 Multi-Panel Output

![Iteration 3 Nature-caliber Plate](figures/showcase_iter3_nature_plate.png)

## Real Evolution Trace

- Evolved guide distilled by `agentfiguregallery evolve`: [evolution_trace/LIVING_STYLE_GUIDE_iter3.md](evolution_trace/LIVING_STYLE_GUIDE_iter3.md)
- Selected candidate IDs & learned preferences: [evolution_trace/evolution_summary.json](evolution_trace/evolution_summary.json)

## Reproduce Locally

All data are generated synthetically inside `render_showcase.py` (requires `numpy`, `scipy`, `matplotlib`, `Pillow`):

```bash
python examples/self_evolution_showcase/render_showcase.py
```

Outputs are written to `examples/self_evolution_showcase/figures/` (`PNG` + vector `PDF`).
