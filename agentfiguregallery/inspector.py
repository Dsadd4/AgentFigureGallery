"""Lightweight post-render figure inspector and 2x2 zoom-crop generator.

Uses Pillow only (zero extra dependencies) to catch common publication-figure
defects automatically and produce quadrant zoom crops for multimodal visual audit:

  - Edge clipping check (non-white content touching the outer 3px border)
  - Grid occupancy / whitespace density check (detects overly sparse or cramped layouts)
  - Color saturation restraint check against the user's evolved taste_tokens.json
  - Resolution check for print readiness
  - 2x2 overlapping high-resolution quadrant crops saved to <figure_stem>_inspect/
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .evolution import load_taste_tokens


VISUAL_REVIEW_CHECKLIST = [
    "No text labels, numbers, or titles collide with scatter points, lines, bars, or borders.",
    "Zoom-inset leader lines connect cleanly without crossing text labels.",
    "Adjacent panels use distinct chart grammars (no repeated scatter/bar homogeneity).",
    "Colorbar ticks, axis labels, and direct method names are legible and unclipped.",
]


def inspect_figure(
    figure_path: Path,
    *,
    root: Path | None = None,
    out_dir: Path | None = None,
    make_crops: bool = True,
) -> dict[str, Any]:
    """Audit a rendered PNG/JPG figure and optionally export 2x2 quadrant zoom crops."""
    path = figure_path.expanduser().resolve()
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Figure file not found: {path}")

    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required for agentfiguregallery inspect.") from exc

    tokens = load_taste_tokens(root)
    layout_cfg = tokens.get("layout", {})
    min_density, max_density = layout_cfg.get("target_ink_density_range", [0.32, 0.82])
    max_sat = float(layout_cfg.get("max_mean_saturation", 0.35))

    def _pixel_list(image_obj):
        if hasattr(image_obj, "get_flattened_data"):
            return list(image_obj.get_flattened_data())
        return list(image_obj.getdata())

    with Image.open(path) as raw_img:
        has_alpha = (
            raw_img.mode in {"RGBA", "LA", "PA"}
            or (raw_img.mode == "P" and "transparency" in raw_img.info)
        )
        if has_alpha:
            rgba = raw_img.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            img = Image.alpha_composite(bg, rgba).convert("RGB")
        else:
            img = raw_img.convert("RGB")
        width, height = img.size

        # 1. Resolution check (symmetric for portrait single-column & landscape figures)
        findings: list[dict[str, str]] = []
        long_side, short_side = max(width, height), min(width, height)
        if long_side < 1200 or short_side < 480:
            findings.append(
                {
                    "severity": "FIX",
                    "code": "low_resolution",
                    "message": f"Image size {width}x{height}px is too low for publication print; render at >= 300 DPI (long side >= 1800px).",
                }
            )
        elif long_side < 1800:
            findings.append(
                {
                    "severity": "WARN",
                    "code": "moderate_resolution",
                    "message": f"Image long side {long_side}px is below 1800px; consider 300 DPI for crisp small labels.",
                }
            )

        # 2. Edge clipping check (outer 3px strips on all 4 sides)
        border = min(3, max(1, min(width, height) // 200))
        clipped_edges: list[str] = []
        edge_boxes = {
            "top": (0, 0, width, border),
            "bottom": (0, max(0, height - border), width, height),
            "left": (0, 0, border, height),
            "right": (max(0, width - border), 0, width, height),
        }
        edge_ratios: dict[str, float] = {}
        for edge_name, box in edge_boxes.items():
            strip = img.crop(box)
            px = _pixel_list(strip)
            nonwhite = sum(1 for r, g, b in px if ((r + g + b) / 3.0) < 232 or (max(r, g, b) - min(r, g, b)) > 20)
            ratio = nonwhite / max(1, len(px))
            edge_ratios[edge_name] = round(ratio, 4)
            if ratio > 0.005:
                clipped_edges.append(edge_name)
        if clipped_edges:
            findings.append(
                {
                    "severity": "FIX",
                    "code": "edge_clipping",
                    "message": f"Non-white content touches outer border on: {', '.join(clipped_edges)}. Check for clipped labels or axes.",
                }
            )

        # 3. Grid occupancy density & saturation restraint (downsampled for speed)
        grid_cols, grid_rows = 40, 30
        thumb = img.resize((grid_cols * 4, grid_rows * 4))
        tw, th = thumb.size
        t_pixels = _pixel_list(thumb)

        occupied_cells = 0
        nonwhite_total = 0
        sat_sum = 0.0
        for gy in range(grid_rows):
            for gx in range(grid_cols):
                cell_ink = 0
                for dy in range(4):
                    row_off = (gy * 4 + dy) * tw
                    for dx in range(4):
                        r, g, b = t_pixels[row_off + gx * 4 + dx]
                        gray = (r + g + b) / 3.0
                        sat = (max(r, g, b) - min(r, g, b)) / 255.0
                        if gray < 242 or sat > 0.08:
                            cell_ink += 1
                            nonwhite_total += 1
                            sat_sum += sat
                if cell_ink >= 2:
                    occupied_cells += 1

        grid_occupancy = occupied_cells / float(grid_cols * grid_rows)
        mean_saturation = sat_sum / max(1, nonwhite_total)

        if grid_occupancy < 0.20:
            findings.append(
                {
                    "severity": "FIX",
                    "code": "very_sparse_layout",
                    "message": f"Grid occupancy is only {grid_occupancy*100:.1f}% (excessive empty whitespace); tighten margins or enrich data panels.",
                }
            )
        elif grid_occupancy < float(min_density):
            findings.append(
                {
                    "severity": "WARN",
                    "code": "sparse_layout",
                    "message": f"Grid occupancy is {grid_occupancy*100:.1f}% (below target {float(min_density)*100:.0f}%); consider tightening whitespace.",
                }
            )
        elif grid_occupancy > float(max_density) + 0.08:
            findings.append(
                {
                    "severity": "WARN",
                    "code": "dense_layout",
                    "message": f"Grid occupancy is {grid_occupancy*100:.1f}% (above target {float(max_density)*100:.0f}%); inspect zoomed crops for crowding.",
                }
            )

        if mean_saturation > max_sat:
            findings.append(
                {
                    "severity": "WARN",
                    "code": "high_saturation",
                    "message": f"Mean non-white saturation {mean_saturation:.2f} exceeds learned ceiling {max_sat:.2f}; prefer softer publication colors.",
                }
            )

        # 4. Export 2x2 overlapping high-resolution quadrant zoom crops
        crops: list[str] = []
        if make_crops:
            crop_dir = (out_dir or path.with_name(f"{path.stem}_inspect")).expanduser().resolve()
            crop_dir.mkdir(parents=True, exist_ok=True)
            mx = min(width, max(1, int(width * 0.54)))
            my = min(height, max(1, int(height * 0.54)))
            lx = max(0, min(width - 1, int(width * 0.46)))
            ly = max(0, min(height - 1, int(height * 0.46)))
            quads = [
                ("q1_top_left.png", (0, 0, mx, my)),
                ("q2_top_right.png", (lx, 0, width, my)),
                ("q3_bottom_left.png", (0, ly, mx, height)),
                ("q4_bottom_right.png", (lx, ly, width, height)),
            ]
            for name, box in quads:
                dst = crop_dir / name
                img.crop(box).save(dst)
                crops.append(str(dst))

    fix_count = sum(1 for f in findings if f["severity"] == "FIX")
    warn_count = sum(1 for f in findings if f["severity"] == "WARN")
    return {
        "figure": str(path),
        "ok": fix_count == 0,
        "fix_count": fix_count,
        "warn_count": warn_count,
        "metrics": {
            "width_px": width,
            "height_px": height,
            "grid_occupancy": round(grid_occupancy, 4),
            "mean_saturation": round(mean_saturation, 4),
            "edge_nonwhite_ratios": edge_ratios,
            "clipped_edges": clipped_edges,
        },
        "findings": findings,
        "zoom_crops": crops,
        "visual_review_checklist": VISUAL_REVIEW_CHECKLIST,
    }
