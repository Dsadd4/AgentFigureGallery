# Taxonomy and Quality Filtering

## Problem

`plot_type` started as a simple gallery selector, but it mixed several different concepts:

- chart grammar: `bar_chart`, `line_chart`, `scatter_plot`, `heatmap_matrix`
- data modality: `microscopy_panel`, `spatial_map`
- analysis task: `benchmark_performance`
- layout: `multi_panel_figure`

This makes retrieval brittle. A figure can be an embedding plot, microscopy evidence, and a multi-panel composition at the same time. It should not be forced into one mutually exclusive top-level bucket.

## Compatibility Rule

Keep existing `plot_type` values for CLI, community packs, stable IDs, and old sessions. New code should treat `plot_type` as a compatibility selector, not as the full taxonomy.

New retrieval metadata should use facets:

```json
{
  "primary_chart_type": ["scatter"],
  "data_modality": ["single_cell_embedding"],
  "analysis_task": ["clustering", "atlas"],
  "layout": ["multi_panel"],
  "style_intent": ["nature_style"],
  "implementation_context": ["matplotlib", "notebook"]
}
```

## Reclassification Rule

- `multi_panel_figure` is a layout facet: `layout=multi_panel`.
- `benchmark_performance` is an analysis task: `analysis_task=benchmark_performance`.
- `microscopy_panel` is a modality plus visual form: `data_modality=microscopy_image`, `primary_chart_type=image_panel`.
- `spatial_map` is a modality/context: `data_modality=spatial_omics` or `geospatial`, often with map/scatter grammar.
- `embedding_plot` usually maps to `primary_chart_type=scatter` plus `data_modality=single_cell_embedding`.

## Quality Filtering

The index should preserve raw candidates. Filtering happens at session generation time so low-quality records remain auditable.

Default quality floor:

```text
min_quality = 40
```

Candidates are filtered from a generated session when they have:

- `quality_score < min_quality`
- missing preview
- non-empty `failure_flags`
- `is_selectable == false`
- `visual_only == true`

Balanced visual filtering is enabled by default. It is intentionally conservative: it removes obvious wrong-category previews, not every borderline or mixed-panel candidate.

For every plot type, balanced visual filtering removes:

- obvious wrong-category text/path patterns such as Venn, Sankey, chord/circos, logos, and artboard-style illustrations
- high-confidence cross-type mismatches such as `heatmap` paths inside a scatter session or `umap` paths inside a bar session

`heatmap_matrix` additionally uses a lightweight matrix sanity check on the preview image because this bucket currently has the highest false-positive rate:

- enough colored matrix-like area
- row/column occupancy consistent with a grid or clustered matrix
- not a mostly black or empty image
- optional heatmap/clustermap/pheatmap/ComplexHeatmap text evidence

Use `--visual-filter off` when auditing raw categories or diagnosing false negatives.

The generated session records each candidate's:

- `facets`
- `quality_assessment`
- `retrieval_score`
- `relevance_reasons`

This makes filtering explainable and helps the plotting agent understand why a reference was retrieved.

## Retrieval Ranking

The first v0.2 retrieval pass combines:

- original `quality_score`
- task/facet relevance
- `global_like` boost
- source/script diversity limits
- `global_reject` exclusion

This is still lightweight and deterministic. It is intended as a better baseline before adding embeddings or learned preference models.

## Command Examples

Inspect inferred facets and filtered candidates:

```bash
agentfiguregallery query --task "Nature-style multi-panel embedding with heatmap and microscopy evidence" --json
```

Generate a stricter gallery:

```bash
agentfiguregallery gallery --plot-type embedding_plot --task "single-cell atlas embedding with density highlights" --min-quality 60 --visual-filter balanced --limit 50 --serve
```

Disable visual filtering for audit:

```bash
agentfiguregallery gallery --plot-type heatmap_matrix --visual-filter off --limit 100 --serve
```
