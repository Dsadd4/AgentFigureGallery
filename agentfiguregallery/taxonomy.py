from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from typing import Any


QUALITY_SCORE_FLOOR = 40.0


PLOT_TYPE_PROFILES: dict[str, dict[str, Any]] = {
    "bar_chart": {
        "primary_chart_type": ["bar"],
        "data_modality": ["tabular"],
        "analysis_task": ["group_comparison", "ranking"],
        "layout": ["single_panel"],
    },
    "line_chart": {
        "primary_chart_type": ["line"],
        "data_modality": ["time_series", "tabular"],
        "analysis_task": ["trend", "trajectory"],
        "layout": ["single_panel"],
    },
    "scatter_plot": {
        "primary_chart_type": ["scatter"],
        "data_modality": ["tabular"],
        "analysis_task": ["correlation", "relationship"],
        "layout": ["single_panel"],
    },
    "heatmap_matrix": {
        "primary_chart_type": ["heatmap", "matrix"],
        "data_modality": ["matrix", "omics"],
        "analysis_task": ["pattern", "clustering"],
        "layout": ["single_panel"],
    },
    "box_violin_distribution": {
        "primary_chart_type": ["boxplot", "violin", "distribution"],
        "data_modality": ["tabular"],
        "analysis_task": ["distribution", "group_comparison"],
        "layout": ["single_panel"],
    },
    "embedding_plot": {
        "primary_chart_type": ["scatter"],
        "data_modality": ["single_cell_embedding", "manifold"],
        "analysis_task": ["clustering", "atlas", "manifold_visualization"],
        "layout": ["single_panel"],
    },
    "spatial_map": {
        "primary_chart_type": ["map", "scatter"],
        "data_modality": ["spatial_omics", "tissue", "geospatial"],
        "analysis_task": ["spatial_context"],
        "layout": ["single_panel"],
    },
    "microscopy_panel": {
        "primary_chart_type": ["image_panel"],
        "data_modality": ["microscopy_image"],
        "analysis_task": ["image_evidence", "segmentation"],
        "layout": ["single_panel", "plate"],
    },
    "benchmark_performance": {
        "primary_chart_type": ["mixed"],
        "data_modality": ["model_benchmark", "tabular"],
        "analysis_task": ["benchmark_performance", "method_comparison"],
        "layout": ["single_panel", "small_multiples"],
    },
    "multi_panel_figure": {
        "primary_chart_type": ["mixed"],
        "data_modality": ["mixed"],
        "analysis_task": ["figure_composition"],
        "layout": ["multi_panel", "grid", "shared_legend"],
    },
}


PLOT_TYPE_HINTS: dict[str, list[str]] = {
    "embedding_plot": ["umap", "t-sne", "tsne", "embedding", "manifold", "atlas", "single-cell", "single cell"],
    "heatmap_matrix": ["heatmap", "matrix", "clustergram", "expression matrix"],
    "box_violin_distribution": ["box", "boxplot", "violin", "distribution", "density", "histogram"],
    "bar_chart": ["bar", "column", "ranked", "ranking"],
    "line_chart": ["line", "trend", "time course", "time-course", "trajectory", "longitudinal"],
    "scatter_plot": ["scatter", "correlation", "regression"],
    "spatial_map": ["spatial", "tissue", "map", "visium", "coordinates"],
    "microscopy_panel": ["microscopy", "microscope", "image", "segmentation", "immunofluorescence", "confocal"],
    "benchmark_performance": ["benchmark", "performance", "accuracy", "auroc", "roc", "f1", "method comparison"],
    "multi_panel_figure": ["multi-panel", "multipanel", "multi panel", "panel", "figure plate", "composite"],
}


FACET_HINTS: dict[str, dict[str, list[str]]] = {
    "layout": {
        "multi_panel": ["multi-panel", "multipanel", "multi panel", "panel", "figure plate", "composite"],
        "inset": ["inset", "zoom"],
        "shared_legend": ["shared legend", "common legend"],
    },
    "analysis_task": {
        "stat_annotation": ["p-value", "p value", "significance", "statistical annotation", "error bar"],
        "density_highlight": ["density", "contour", "highlight"],
        "clustering": ["cluster", "clustering"],
        "benchmark_performance": ["benchmark", "performance", "accuracy", "auroc", "roc"],
    },
    "style_intent": {
        "nature_style": ["nature", "publication", "manuscript"],
        "cell_style": ["cell style", "cell journal"],
        "minimal": ["minimal", "clean"],
        "dense_supplement": ["supplement", "supplementary", "dense"],
    },
}


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def _matched_terms(text: str, terms: list[str]) -> list[str]:
    return [term for term in terms if term in text]


def infer_query_intent(task: str, explicit_plot_type: str = "") -> dict[str, Any]:
    text = normalize_text(task)
    scored: list[dict[str, Any]] = []
    facet_matches: dict[str, set[str]] = defaultdict(set)

    for plot_type, terms in PLOT_TYPE_HINTS.items():
        matches = _matched_terms(text, terms)
        if explicit_plot_type and plot_type == explicit_plot_type:
            matches = sorted(set(matches + ["explicit"]))
        if not matches:
            continue
        score = float(sum(3 if " " in term or "-" in term else 1 for term in matches))
        if plot_type == "multi_panel_figure":
            facet_matches["layout"].add("multi_panel")
            score *= 0.75
        scored.append({"plot_type": plot_type, "score": score, "matched_terms": matches})

    if explicit_plot_type and explicit_plot_type not in {item["plot_type"] for item in scored}:
        scored.append({"plot_type": explicit_plot_type, "score": 100.0, "matched_terms": ["explicit"]})

    for facet, values in FACET_HINTS.items():
        for value, terms in values.items():
            if _matched_terms(text, terms):
                facet_matches[facet].add(value)

    scored.sort(key=lambda item: (-item["score"], item["plot_type"]))
    primary_plot_type = scored[0]["plot_type"] if scored else "multi_panel_figure"
    if not explicit_plot_type and primary_plot_type == "multi_panel_figure":
        non_layout = [item for item in scored if item["plot_type"] != "multi_panel_figure"]
        if non_layout:
            primary_plot_type = non_layout[0]["plot_type"]
    scored.sort(key=lambda item: (item["plot_type"] != primary_plot_type, -item["score"], item["plot_type"]))
    profile = PLOT_TYPE_PROFILES.get(primary_plot_type, {})
    for facet in ["primary_chart_type", "data_modality", "analysis_task", "layout"]:
        for value in profile.get(facet, []):
            facet_matches[facet].add(value)

    return {
        "task": task,
        "plot_type": primary_plot_type,
        "plot_type_candidates": scored[:5],
        "facets": {key: sorted(values) for key, values in sorted(facet_matches.items())},
    }


def candidate_facets(candidate: dict[str, Any]) -> dict[str, list[str]]:
    plot_type = candidate.get("plot_type") or candidate.get("primary_plot_type") or "unknown"
    profile = PLOT_TYPE_PROFILES.get(str(plot_type), {})
    facets: dict[str, set[str]] = defaultdict(set)
    for key, values in profile.items():
        for value in values:
            facets[key].add(value)

    chart_family = str(candidate.get("chart_family") or "")
    primary_plot_type = str(candidate.get("primary_plot_type") or "")
    if chart_family == "figure_composition" or primary_plot_type == "multi_panel_figure":
        facets["layout"].add("multi_panel")
        facets["analysis_task"].add("figure_composition")
    if chart_family == "style_system" or primary_plot_type == "style_template":
        facets["style_intent"].add("style_template")
    if chart_family == "image_evidence":
        facets["data_modality"].add("microscopy_image")
        facets["analysis_task"].add("image_evidence")
    if chart_family == "manifold_visualization":
        facets["data_modality"].add("single_cell_embedding")
        facets["analysis_task"].add("manifold_visualization")
    if chart_family == "spatial_context":
        facets["data_modality"].add("spatial_omics")
        facets["analysis_task"].add("spatial_context")

    for library in candidate.get("plot_libraries") or []:
        facets["implementation_context"].add(str(library))
    if candidate.get("script_kind"):
        facets["implementation_context"].add(str(candidate["script_kind"]))

    return {key: sorted(values) for key, values in sorted(facets.items())}


def quality_assessment(candidate: dict[str, Any], min_quality: float = QUALITY_SCORE_FLOOR) -> dict[str, Any]:
    score = float(candidate.get("quality_score") or 0)
    flags: list[str] = []
    if score < min_quality:
        flags.append("below_min_quality")
    if not candidate.get("preview_path") and not candidate.get("preview_path_rel"):
        flags.append("missing_preview")
    if candidate.get("failure_flags"):
        flags.append("failure_flags")
    if candidate.get("is_selectable") is False:
        flags.append("not_selectable")
    if candidate.get("visual_only"):
        flags.append("visual_only")
    return {
        "score": score,
        "min_quality": min_quality,
        "flags": flags,
        "passes": not flags,
    }


def heatmap_text_evidence(candidate: dict[str, Any]) -> bool:
    parts: list[str] = []
    for key in [
        "primary_plot_type",
        "chart_family",
        "role",
        "workflow",
        "script_kind",
        "source_repo",
        "repo",
        "summary",
        "why_suggested",
        "source_output_path_rel",
        "script_path_rel",
        "route_path_rel",
    ]:
        value = candidate.get(key)
        if value:
            parts.append(str(value))
    for key in ["plot_libraries", "tags", "design_takeaways", "what_to_borrow"]:
        value = candidate.get(key) or []
        if isinstance(value, list):
            parts.extend(str(item) for item in value)
    text = normalize_text(" ".join(parts))
    terms = [
        "heatmap",
        "clustermap",
        "cluster_map",
        "pheatmap",
        "complexheatmap",
        "matrix",
    ]
    return any(term in text for term in terms)


def heatmap_negative_text_evidence(candidate: dict[str, Any]) -> bool:
    parts: list[str] = []
    for key in ["source_output_path_rel", "script_path_rel", "route_path_rel", "summary", "why_suggested"]:
        value = candidate.get(key)
        if value:
            parts.append(str(value))
    text = normalize_text(" ".join(parts))
    negative_terms = [
        "venn",
        "sankey",
        "linechart",
        "line_chart",
        "lineplot",
        "line_plot",
        "taxonomic_tree",
        "tree.pdf",
        "chord",
        "chord_diagram",
        "network",
        "circos",
        "model_comparison",
        "artboard",
    ]
    return any(term in text for term in negative_terms)


def obvious_negative_text_evidence(candidate: dict[str, Any], plot_type: str) -> bool:
    parts: list[str] = []
    for key in ["source_output_path_rel", "script_path_rel", "route_path_rel", "summary", "why_suggested"]:
        value = candidate.get(key)
        if value:
            parts.append(str(value))
    text = normalize_text(" ".join(parts))
    universal_negative = [
        "venn",
        "sankey",
        "chord",
        "chord_diagram",
        "circos",
        "taxonomic_tree",
        "logo",
        "artboard",
    ]
    plot_negative = {
        "bar_chart": ["heatmap", "clustermap", "umap", "tsne", "embedding", "microscopy", "segmentation", "violin"],
        "line_chart": ["heatmap", "clustermap", "umap", "tsne", "embedding", "microscopy", "segmentation", "violin"],
        "scatter_plot": ["heatmap", "clustermap", "violin", "boxplot", "barplot", "lineplot", "microscopy", "segmentation"],
        "embedding_plot": ["heatmap", "clustermap", "violin", "boxplot", "barplot", "lineplot", "microscopy", "segmentation"],
        "box_violin_distribution": ["heatmap", "clustermap", "umap", "tsne", "embedding", "microscopy", "segmentation"],
        "spatial_map": ["heatmap", "clustermap", "violin", "boxplot", "barplot", "lineplot"],
        "microscopy_panel": ["heatmap", "clustermap", "umap", "tsne", "embedding", "barplot", "lineplot", "violin"],
        "benchmark_performance": ["microscopy", "segmentation"],
    }
    terms = universal_negative + plot_negative.get(plot_type, [])
    return any(term in text for term in terms)


def visual_matrix_assessment(root: Path, candidate: dict[str, Any], plot_type: str, mode: str = "balanced") -> dict[str, Any]:
    if mode == "off":
        return {"checked": False, "passes": True, "flags": [], "reason": "visual_filter_off"}
    if plot_type != "heatmap_matrix":
        generic_negative = obvious_negative_text_evidence(candidate, plot_type)
        return {
            "checked": True,
            "passes": not generic_negative,
            "flags": [] if not generic_negative else ["obvious_cross_type_text"],
            "reason": "balanced_text_sanity_check",
            "metrics": {"negative_text_evidence": generic_negative},
        }
    try:
        from PIL import Image
    except Exception as exc:  # pragma: no cover - environment fallback
        return {"checked": False, "passes": True, "flags": ["pillow_unavailable"], "reason": str(exc)}

    raw_path = candidate.get("preview_path") or candidate.get("preview_path_rel")
    if not raw_path:
        return {"checked": True, "passes": False, "flags": ["missing_preview"], "reason": "missing_preview"}
    path = Path(str(raw_path))
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return {"checked": True, "passes": False, "flags": ["preview_outside_root"], "reason": "preview_outside_root"}
    if not path.exists():
        return {"checked": True, "passes": False, "flags": ["missing_preview"], "reason": "preview_not_found"}

    try:
        image = Image.open(path).convert("RGB")
        image.thumbnail((240, 240))
        pixels = list(image.getdata())
        width, height = image.size
        nonwhite: list[tuple[int, int]] = []
        for index, (red, green, blue) in enumerate(pixels):
            gray = (red + green + blue) / 3
            saturation = max(red, green, blue) - min(red, green, blue)
            if gray < 245 or saturation > 25:
                nonwhite.append((index % width, index // width))
        if not nonwhite:
            return {"checked": True, "passes": False, "flags": ["blank_preview"], "reason": "blank_preview"}
        xs = [point[0] for point in nonwhite]
        ys = [point[1] for point in nonwhite]
        crop = image.crop((min(xs), min(ys), max(xs) + 1, max(ys) + 1))
        crop_pixels = list(crop.getdata())
        crop_count = max(1, len(crop_pixels))
        colored_count = 0
        dark_count = 0
        saturation_total = 0.0
        gray_values: list[float] = []
        for red, green, blue in crop_pixels:
            gray = (red + green + blue) / 3
            saturation = max(red, green, blue) - min(red, green, blue)
            gray_values.append(gray)
            saturation_total += saturation
            if saturation > 25 and 20 < gray < 245:
                colored_count += 1
            if gray < 20:
                dark_count += 1
        gray_mean = sum(gray_values) / crop_count
        gray_std = (sum((value - gray_mean) ** 2 for value in gray_values) / crop_count) ** 0.5
        colored_density = colored_count / crop_count
        dark_density = dark_count / crop_count
        saturation_mean = saturation_total / crop_count

        small = crop.resize((64, 64))
        small_pixels = list(small.getdata())
        row_hits = [0] * 64
        col_hits = [0] * 64
        for index, (red, green, blue) in enumerate(small_pixels):
            gray = (red + green + blue) / 3
            saturation = max(red, green, blue) - min(red, green, blue)
            if saturation > 20 and 20 < gray < 245:
                x = index % 64
                y = index // 64
                row_hits[y] += 1
                col_hits[x] += 1
        row_occupancy = sum(1 for count in row_hits if count / 64 > 0.15) / 64
        col_occupancy = sum(1 for count in col_hits if count / 64 > 0.15) / 64
    except Exception as exc:  # noqa: BLE001
        return {"checked": True, "passes": False, "flags": ["preview_read_error"], "reason": str(exc)}

    generic_negative = obvious_negative_text_evidence(candidate, plot_type)
    evidence = heatmap_text_evidence(candidate)
    negative_evidence = heatmap_negative_text_evidence(candidate) or generic_negative
    strong_matrix = colored_density >= 0.50 and row_occupancy >= 0.70 and col_occupancy >= 0.65
    moderate_matrix = colored_density >= 0.16 and row_occupancy >= 0.55 and col_occupancy >= 0.50
    text_supported_matrix = colored_density >= 0.12 and row_occupancy >= 0.55 and col_occupancy >= 0.45 and evidence
    passes = not negative_evidence and dark_density < 0.85 and gray_std >= 8 and (
        strong_matrix
        or text_supported_matrix
        or (moderate_matrix and evidence and saturation_mean >= 10)
    )
    flags = [] if passes else ["not_visual_heatmap"]
    return {
        "checked": True,
        "passes": passes,
        "flags": flags,
        "reason": "matrix_visual_check",
        "metrics": {
            "colored_density": round(colored_density, 4),
            "dark_density": round(dark_density, 4),
            "row_occupancy": round(row_occupancy, 4),
            "col_occupancy": round(col_occupancy, 4),
            "gray_std": round(gray_std, 3),
            "saturation_mean": round(saturation_mean, 3),
            "text_evidence": evidence,
            "negative_text_evidence": negative_evidence,
        },
    }


def searchable_text(candidate: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in [
        "plot_type",
        "primary_plot_type",
        "chart_family",
        "role",
        "workflow",
        "script_kind",
        "source_repo",
        "repo",
        "summary",
        "why_suggested",
        "source_output_path_rel",
        "script_path_rel",
    ]:
        value = candidate.get(key)
        if value:
            parts.append(str(value))
    for key in ["plot_libraries", "tags", "design_takeaways", "what_to_borrow"]:
        value = candidate.get(key) or []
        if isinstance(value, list):
            parts.extend(str(item) for item in value)
    return normalize_text(" ".join(parts))


def candidate_relevance(candidate: dict[str, Any], intent: dict[str, Any]) -> tuple[float, list[str]]:
    score = 0.0
    reasons: list[str] = []
    text = searchable_text(candidate)
    candidate_plot_type = candidate.get("plot_type") or candidate.get("primary_plot_type")
    requested_types = {item["plot_type"]: item["score"] for item in intent.get("plot_type_candidates", [])}
    if candidate_plot_type in requested_types:
        boost = 12.0 + min(requested_types[candidate_plot_type], 12.0)
        score += boost
        reasons.append(f"plot_type_match:{candidate_plot_type}")

    facets = candidate_facets(candidate)
    for facet, requested_values in (intent.get("facets") or {}).items():
        matched = sorted(set(requested_values) & set(facets.get(facet, [])))
        if matched:
            score += 4.0 * len(matched)
            reasons.append(f"{facet}:{','.join(matched)}")

    for item in intent.get("plot_type_candidates", []):
        matched = [term for term in item.get("matched_terms", []) if term != "explicit" and term in text]
        if matched:
            score += min(len(matched), 4)
            reasons.append(f"text:{','.join(matched[:3])}")

    return score, reasons
