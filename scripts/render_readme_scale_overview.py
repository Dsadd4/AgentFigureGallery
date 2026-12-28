#!/usr/bin/env python3
"""Render the README & GitHub Pages scale overview figure from candidate facets.

Produces a Swiss-grid aligned radial showcase:
  - Left: Area-faithful Nightingale rose linked via zero-crossing orthogonal connectors
    to 9 atomic single-chart exemplars.
  - Right: Dedicated composite Multi-panel hero column (4,148 / 25.4%) paired with a
    clean booktabs corpus statistical breakdown.

Outputs:
  - docs/assets/agentfiguregallery-scale-overview.{png,pdf,svg}
  - spaces/agentfiguregallery-static/assets/agentfiguregallery-scale-overview.png
"""

from __future__ import annotations

import io
import json
import math
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Polygon, Rectangle
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
FACETS = ROOT / "data" / "reference_candidate_facets.json"
EX_DIR = ROOT / "examples" / "plot_type_examples" / "figures"
HERO_PLATE = ROOT / "docs" / "assets" / "showcase_iter3_nature_plate.png"
OUT_BASE = ROOT / "docs" / "assets" / "agentfiguregallery-scale-overview"
PAGES_PNG = ROOT / "spaces" / "agentfiguregallery-static" / "assets" / "agentfiguregallery-scale-overview.png"


def darken_hex(hex_color: str, factor: float = 0.68) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"#{int(r * factor):02x}{int(g * factor):02x}{int(b * factor):02x}"


def load_trimmed_figure(path: Path, *, pad_px: int = 6) -> np.ndarray:
    with Image.open(path) as raw:
        if raw.mode in {"RGBA", "LA", "PA"} or (raw.mode == "P" and "transparency" in raw.info):
            rgba = raw.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            im = Image.alpha_composite(bg, rgba).convert("RGB")
        else:
            im = raw.convert("RGB")
        white_bg = Image.new("RGB", im.size, (255, 255, 255))
        diff = ImageChops.difference(im, white_bg).convert("L")
        bbox = diff.point(lambda p: 255 if p > 10 else 0).getbbox()
        if bbox:
            x0, y0, x1, y1 = bbox
            w, h = im.size
            im = im.crop((max(0, x0 - pad_px), max(0, y0 - pad_px), min(w, x1 + pad_px), min(h, y1 + pad_px)))
        return np.asarray(im)


def _fig_to_array(fig) -> np.ndarray:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=260, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    with Image.open(buf) as im:
        return np.asarray(im.convert("RGB"))


def make_fullbleed_microscopy() -> np.ndarray:
    rng = np.random.default_rng(42)
    h, w = 220, 220
    yy, xx = np.mgrid[0:h, 0:w]
    n_cells = 58
    cx = rng.uniform(16, w - 16, n_cells)
    cy = rng.uniform(16, h - 16, n_cells)
    rad = rng.uniform(5.2, 9.2, n_cells)
    cd8 = rng.random(n_cells) < 0.42
    ki67 = rng.random(n_cells) < 0.30

    dapi = np.zeros((h, w), dtype=float)
    g_ch = np.zeros((h, w), dtype=float)
    r_ch = np.zeros((h, w), dtype=float)
    for x0, y0, rr, is_g, is_r in zip(cx, cy, rad, cd8, ki67):
        d2 = (xx - x0) ** 2 + (yy - y0) ** 2
        dapi = np.maximum(dapi, np.exp(-d2 / (2.0 * (rr * 0.58) ** 2)) * rng.uniform(0.75, 1.0))
        if is_g:
            g_ch = np.maximum(
                g_ch,
                np.exp(-((np.sqrt(d2) - rr * 0.85) ** 2) / (2.0 * (rr * 0.32) ** 2)) * rng.uniform(0.75, 1.0),
            )
        if is_r:
            r_ch = np.maximum(r_ch, np.exp(-d2 / (2.0 * (rr * 0.48) ** 2)) * rng.uniform(0.80, 1.0))

    noise = rng.normal(0.035, 0.012, (h, w))
    merge = np.stack(
        [
            np.clip(r_ch * 0.96 + noise, 0, 1),
            np.clip(g_ch * 0.90 + dapi * 0.14 + noise, 0, 1),
            np.clip(dapi * 0.95 + r_ch * 0.25 + noise, 0, 1),
        ],
        axis=-1,
    )
    zx0, zx1, zy0, zy1 = 55, 165, 55, 165
    zoom = merge[zy0:zy1, zx0:zx1]

    fig = plt.figure(figsize=(3.4, 1.68), dpi=260, facecolor="#090D16")
    ax1 = fig.add_axes([0.015, 0.03, 0.475, 0.94])
    ax2 = fig.add_axes([0.510, 0.03, 0.475, 0.94])
    for ax in (ax1, ax2):
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#334155")
            sp.set_linewidth(0.6)

    ax1.imshow(merge, origin="lower")
    ax1.set_xlim(0, w - 1)
    ax1.set_ylim(0, h - 1)
    ax1.add_patch(Rectangle((zx0, zy0), zx1 - zx0, zy1 - zy0, fc="none", ec="#F8FAFC", lw=0.9, ls="--"))
    ax1.text(8, h - 14, "DAPI / CD8 / Ki67", fontsize=6.4, fontweight="bold", color="#F8FAFC", va="top", ha="left")
    ax1.plot([w - 58, w - 12], [14, 14], color="white", lw=1.6)
    ax1.text(w - 35, 21, "50 µm", fontsize=5.6, color="white", ha="center", va="bottom")

    ax2.imshow(zoom, origin="lower")
    ax2.set_xlim(0, zx1 - zx0 - 1)
    ax2.set_ylim(0, zy1 - zy0 - 1)
    for x0, y0, rr, is_g, is_r in zip(cx, cy, rad, cd8, ki67):
        if zx0 + 4 <= x0 <= zx1 - 4 and zy0 + 4 <= y0 <= zy1 - 4:
            ec = "#86EFAC" if is_g else ("#FDA4AF" if is_r else "#93C5FD")
            ax2.add_patch(Circle((x0 - zx0, y0 - zy0), rr * 0.95, fc="none", ec=ec, lw=0.65, alpha=0.85))
    ax2.text(4, (zy1 - zy0) - 6, "Segmented niche (2×)", fontsize=6.4, fontweight="bold", color="#F8FAFC", va="top", ha="left")
    ax2.plot([(zx1 - zx0) - 34, (zx1 - zx0) - 6], [8, 8], color="white", lw=1.6)
    ax2.text((zx1 - zx0) - 20, 12, "20 µm", fontsize=5.6, color="white", ha="center", va="bottom")
    return _fig_to_array(fig)


def make_landscape_spatial_map() -> np.ndarray:
    rng = np.random.default_rng(21)
    n_pts = 950
    angles = rng.uniform(0, 2 * np.pi, n_pts)
    radii = np.sqrt(rng.uniform(0, 1.0, n_pts))
    x = radii * np.cos(angles) * 1.12
    y = radii * np.sin(angles) * 0.96
    expr = 0.65 * x - 0.55 * y + 0.35 * np.sin(2.5 * x) + rng.normal(0, 0.16, n_pts)
    domain = np.where(y > 0.32, 0, np.where(x < -0.25, 1, np.where(y < -0.28, 2, 3)))
    dom_cols = np.array(["#36638D", "#6AAEB9", "#7EB07A", "#D98E7E"])
    cmap_div = LinearSegmentedColormap.from_list("sp_div", ["#36638D", "#8FB3D4", "#F4F6F9", "#E5A598", "#B95858"])

    fig = plt.figure(figsize=(3.5, 1.72), dpi=260, facecolor="white")
    ax1 = fig.add_axes([0.02, 0.05, 0.42, 0.82])
    ax2 = fig.add_axes([0.52, 0.05, 0.46, 0.82])
    cax = fig.add_axes([0.448, 0.17, 0.022, 0.58])

    sc = ax1.scatter(x, y, c=expr, cmap=cmap_div, s=7.5, edgecolors="none", alpha=0.92)
    ax1.set_title("Expression gradient", fontsize=6.6, fontweight="bold", color="#111111", pad=2)
    ax1.plot([0.55, 1.05], [-0.95, -0.95], color="#111111", lw=1.2)
    ax1.text(0.80, -0.88, "250 µm", fontsize=5.0, color="#111111", ha="center", va="bottom")

    cb = fig.colorbar(sc, cax=cax)
    cb.outline.set_linewidth(0.4)
    cb.set_ticks([-1, 0, 1])
    cb.ax.tick_params(labelsize=5.0, length=1.5, pad=1.0)

    ax2.scatter(x, y, c=dom_cols[domain], s=7.5, edgecolors="white", linewidths=0.18, alpha=0.95)
    ax2.set_title("Spatial niche domains", fontsize=6.6, fontweight="bold", color="#111111", pad=2)
    halo = dict(facecolor="white", alpha=0.84, edgecolor="none", pad=0.7)
    ax2.text(0.0, 0.62, "Cortex", fontsize=5.3, fontweight="bold", color="#234463", ha="center", va="center", bbox=halo)
    ax2.text(-0.66, -0.05, "Border", fontsize=5.3, fontweight="bold", color="#3A717B", ha="center", va="center", bbox=halo)
    ax2.text(0.32, 0.02, "Core", fontsize=5.3, fontweight="bold", color="#9C4E41", ha="center", va="center", bbox=halo)
    ax2.text(0.15, -0.62, "Stroma", fontsize=5.3, fontweight="bold", color="#487545", ha="center", va="center", bbox=halo)

    for ax in (ax1, ax2):
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_xlim(-1.22, 1.22)
        ax.set_ylim(-1.08, 1.08)
    return _fig_to_array(fig)


def make_landscape_scatter() -> np.ndarray:
    rng = np.random.default_rng(108)
    n = 95
    x = rng.uniform(0.12, 0.94, n)
    y = np.clip(0.86 * x + 0.08 + rng.normal(0, 0.068, n), 0.08, 0.98)

    fig = plt.figure(figsize=(3.4, 1.72), dpi=260, facecolor="white")
    ax = fig.add_axes([0.16, 0.22, 0.68, 0.63])
    ax_top = fig.add_axes([0.16, 0.86, 0.68, 0.11], sharex=ax)
    ax_rt = fig.add_axes([0.85, 0.22, 0.12, 0.63], sharey=ax)

    coef = np.polyfit(x, y, 1)
    xr = np.linspace(0.10, 0.96, 60)
    yr = coef[0] * xr + coef[1]
    resid = float(np.std(y - (coef[0] * x + coef[1])))
    ax.plot([0.08, 0.98], [0.08, 0.98], color="#94A3B8", ls="--", lw=0.65)
    ax.fill_between(xr, yr - resid, yr + resid, color="#D98E7E", alpha=0.18, lw=0)
    ax.plot(xr, yr, color="#1F2937", lw=1.05)

    dev = np.abs(y - (coef[0] * x + coef[1]))
    top_idx = np.argsort(dev)[-3:]
    mask_hi = np.zeros(n, dtype=bool)
    mask_hi[top_idx] = True

    ax.scatter(x[~mask_hi], y[~mask_hi], s=14, c="#6C99C0", alpha=0.82, edgecolors="#1F2937", linewidths=0.35, zorder=4)
    ax.scatter(x[mask_hi], y[mask_hi], s=22, c="#C96152", alpha=0.95, edgecolors="#111111", linewidths=0.45, zorder=6)

    r_val = float(np.corrcoef(x, y)[0, 1])
    ax.text(0.05, 0.92, f"r = {r_val:.2f}\nP < 1e-12", transform=ax.transAxes, fontsize=5.8, fontweight="bold", color="#111111", va="top", ha="left")
    ax.set_xlim(0.08, 1.0)
    ax.set_ylim(0.08, 1.0)
    ax.set_xticks([0.2, 0.5, 0.8])
    ax.set_yticks([0.2, 0.5, 0.8])
    ax.tick_params(labelsize=5.5, length=2.0, pad=1.5)
    ax.set_xlabel("Observed score", fontsize=6.0, labelpad=1.5)
    ax.set_ylabel("Predicted score", fontsize=6.0, labelpad=1.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax_top.hist(x, bins=14, color="#6C99C0", alpha=0.55, edgecolor="white", lw=0.4)
    ax_rt.hist(y, bins=14, orientation="horizontal", color="#D98E7E", alpha=0.55, edgecolor="white", lw=0.4)
    for m_ax in (ax_top, ax_rt):
        m_ax.axis("off")
    return _fig_to_array(fig)


def draw_card(
    fig,
    ax_bg,
    *,
    W_MM: float,
    H_MM: float,
    x0: float,
    y0: float,
    cw: float,
    ch: float,
    title: str,
    stat: str,
    col: str,
    arr: np.ndarray,
    hdr_h: float = 4.4,
    title_fs: float = 5.6,
    stat_fs: float = 5.1,
) -> None:
    ax_bg.add_patch(Rectangle((x0, y0), cw, ch, fc="white", ec="#CBD5E1", lw=0.60, zorder=8))
    ax_bg.add_patch(Rectangle((x0, y0 + ch - 1.05), cw, 1.05, fc=col, ec="none", zorder=9))
    ax_bg.text(x0 + 1.5, y0 + ch - 2.85, title, fontsize=title_fs, fontweight="bold", color="#111111", ha="left", va="center", zorder=10)
    ax_bg.text(
        x0 + cw - 1.5,
        y0 + ch - 2.85,
        stat,
        fontsize=stat_fs,
        fontweight="bold",
        color=darken_hex(col, 0.70),
        ha="right",
        va="center",
        zorder=10,
    )
    ax_bg.plot([x0 + 0.6, x0 + cw - 0.6], [y0 + ch - hdr_h, y0 + ch - hdr_h], color="#E2E8F0", lw=0.4, zorder=9)

    ih, iw = arr.shape[:2]
    img_ar = iw / max(1.0, float(ih))
    pad_in = 0.9
    box_w = cw - 2 * pad_in
    box_h = ch - hdr_h - 1.6
    box_ar = box_w / max(1e-6, box_h)
    if img_ar > box_ar:
        draw_w = box_w
        draw_h = box_w / img_ar
    else:
        draw_h = box_h
        draw_w = box_h * img_ar

    ix = x0 + pad_in + (box_w - draw_w) * 0.5
    iy = y0 + 0.8 + (box_h - draw_h) * 0.5
    ax_img = fig.add_axes([ix / W_MM, iy / H_MM, draw_w / W_MM, draw_h / H_MM], zorder=10)
    ax_img.imshow(arr, interpolation="lanczos")
    ax_img.axis("off")


def main() -> int:
    facets = json.loads(FACETS.read_text(encoding="utf-8"))
    counts = facets["selectable_by_plot_type"]
    total = int(facets["candidate_count"])
    generated_at = str(facets.get("generated_at", "")).split("T", maxsplit=1)[0]

    hero_src = HERO_PLATE if HERO_PLATE.exists() else (EX_DIR / "multi_panel_figure_example.png")
    img_hero = load_trimmed_figure(hero_src, pad_px=4)
    img_micro = make_fullbleed_microscopy()
    img_spatial = make_landscape_spatial_map()
    img_scatter = make_landscape_scatter()

    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 6.4,
            "text.color": "#111111",
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
        }
    )

    # Tight Swiss-grid canvas (no redundant subtitle under main title!)
    W_MM, H_MM = 236.0, 159.0
    fig = plt.figure(figsize=(W_MM / 25.4, H_MM / 25.4), dpi=300, facecolor="white")
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_bg.set_xlim(0.0, W_MM)
    ax_bg.set_ylim(0.0, H_MM)
    ax_bg.set_aspect("equal")
    ax_bg.axis("off")

    # Single crisp main title (no extra subtitle lines below!)
    ax_bg.text(
        6.0,
        H_MM - 3.6,
        "AgentFigureGallery: 16,341 Public References Across 9 Atomic Plot Types & Composite Multi-Panel Plates",
        fontsize=10.1,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )

    # Central Rose Arena: x in [51.5, 144.0], y in [39.9, 120.1]
    cx, cy = 97.5, 80.0
    r_in = 12.2
    r_max = 31.8

    PETAL_CONFIG = [
        (0.0, "multi_panel_figure", "Multi-panel (Composite Plates)", "#36638D", img_hero, (152.0, 81.0, 78.0, 67.0), "hero_right"),
        (36.0, "microscopy_panel", "Microscopy", "#7E72AE", img_micro, (99.5, 123.6, 44.5, 24.4), "top"),
        (72.0, "benchmark_performance", "Benchmark", "#5B8FB9", load_trimmed_figure(EX_DIR / "benchmark_performance_example.png"), (51.5, 123.6, 44.5, 24.4), "top"),
        (108.0, "spatial_map", "Spatial map", "#8698BA", img_spatial, (6.0, 123.6, 42.0, 24.4), "left_top"),
        (144.0, "box_violin_distribution", "Box / violin", "#6AAEB9", load_trimmed_figure(EX_DIR / "box_violin_distribution_example.png"), (6.0, 95.7, 42.0, 24.4), "left"),
        (180.0, "line_chart", "Line chart", "#539B8D", load_trimmed_figure(EX_DIR / "line_chart_example.png"), (6.0, 67.8, 42.0, 24.4), "left"),
        (216.0, "heatmap_matrix", "Heatmap", "#7EB07A", load_trimmed_figure(EX_DIR / "heatmap_matrix_example.png"), (6.0, 39.9, 42.0, 24.4), "left"),
        (252.0, "embedding_plot", "Embedding", "#DFAF6B", load_trimmed_figure(EX_DIR / "embedding_plot_example.png"), (6.0, 12.0, 42.0, 24.4), "left_bot"),
        (288.0, "scatter_plot", "Scatter", "#D98E7E", img_scatter, (51.5, 12.0, 44.5, 24.4), "bot"),
        (324.0, "bar_chart", "Bar chart", "#B9717F", load_trimmed_figure(EX_DIR / "bar_chart_example.png"), (99.5, 12.0, 44.5, 24.4), "bot"),
    ]

    vals = np.array([int(counts[item[1]]) for item in PETAL_CONFIG], dtype=float)
    mean_v = float(np.mean(vals))
    sd_v = float(np.std(vals, ddof=1))
    q1_v, med_v, q3_v = [float(x) for x in np.percentile(vals, [25, 50, 75])]
    top3_pct = float(np.sort(vals)[-3:].sum() / total * 100.0)
    probs = vals / total
    evenness = float(-np.sum(probs * np.log(probs)) / math.log(len(vals)))
    k_scale = (r_max ** 2 - r_in ** 2) / float(vals.max())

    def val_to_r(v: float) -> float:
        return math.sqrt(r_in ** 2 + k_scale * v)

    ref_ticks = [1000, 2000, 3000, 4000]
    for rv in ref_ticks:
        rr = val_to_r(rv)
        ax_bg.add_patch(Circle((cx, cy), rr, facecolor="none", edgecolor="#D8E0EA", lw=0.52, ls=(0, (2.5, 2.5)), zorder=1))

    ax_bg.plot([148.0, 148.0], [12.0, 148.0], color="#E2E8F0", lw=0.75, ls=(0, (3, 3)), zorder=1)

    half_w = math.radians(36.0 * 0.435)
    for ang_deg, key, label, col, arr, (x0, y0, cw, ch), mode in PETAL_CONFIG:
        theta = math.radians(ang_deg)
        cnt = int(counts[key])
        pct = cnt / total * 100.0
        r_out = val_to_r(cnt)

        n_arc = 40
        t_l = theta + half_w
        t_r = theta - half_w
        th_in = np.linspace(t_l, t_r, n_arc)
        th_out = np.linspace(t_r, t_l, n_arc)
        u = np.linspace(-1.0, 1.0, n_arc)
        r_top = r_in + (r_out - r_in) * (1.0 + 0.026 * (1.0 - u ** 2))

        xs = cx + np.concatenate([r_in * np.cos(th_in), r_top * np.cos(th_out)])
        ys = cy + np.concatenate([r_in * np.sin(th_in), r_top * np.sin(th_out)])
        ax_bg.add_patch(Polygon(np.column_stack([xs, ys]), closed=True, facecolor=col, edgecolor="white", linewidth=1.3, alpha=0.88, zorder=4))

        r_mid = r_in + (r_out - r_in) * 0.45
        xs_m = cx + np.concatenate([r_in * np.cos(th_in), r_mid * np.cos(th_out)])
        ys_m = cy + np.concatenate([r_in * np.sin(th_in), r_mid * np.sin(th_out)])
        ax_bg.add_patch(Polygon(np.column_stack([xs_m, ys_m]), closed=True, facecolor=col, edgecolor="none", alpha=0.22, zorder=5))
        ax_bg.plot(cx + r_top * np.cos(th_out), cy + r_top * np.sin(th_out), color=col, lw=1.1, solid_capstyle="round", zorder=6)

        tip_r = r_in + (r_out - r_in) * 1.026 + 0.55
        px0 = cx + tip_r * math.cos(theta)
        py0 = cy + tip_r * math.sin(theta)
        card_mid_x = x0 + cw * 0.5
        card_mid_y = y0 + ch * 0.5

        if mode == "hero_right":
            mid_x = 145.6
            tx, ty = x0 - 0.8, 114.5
            pts_x = [px0, mid_x, mid_x, tx]
            pts_y = [py0, py0, ty, ty]
        elif mode == "top":
            elbow_y = 118.2
            tx, ty = card_mid_x, y0 - 0.8
            pts_x = [px0, px0, tx, tx]
            pts_y = [py0, elbow_y, elbow_y, ty]
        elif mode == "bot":
            elbow_y = 41.8
            tx, ty = card_mid_x, y0 + ch + 0.8
            pts_x = [px0, px0, tx, tx]
            pts_y = [py0, elbow_y, elbow_y, ty]
        elif mode == "left":
            x_bus = 54.0 if ang_deg == 180.0 else 58.0
            tx, ty = x0 + cw + 0.8, card_mid_y
            pts_x = [px0, x_bus, x_bus, tx]
            pts_y = [py0, py0, ty, ty]
        elif mode == "left_top":
            tx, ty = x0 + cw - 5.5, y0 - 0.8
            pts_x = [px0, px0, 49.8, 49.8, tx, tx]
            pts_y = [py0, 113.5, 113.5, 121.85, 121.85, ty]
        else:  # left_bot
            tx, ty = x0 + cw - 5.5, y0 + ch + 0.8
            pts_x = [px0, px0, 49.8, 49.8, tx, tx]
            pts_y = [py0, 46.5, 46.5, 38.15, 38.15, ty]

        ax_bg.plot(pts_x, pts_y, color=col, lw=0.90, alpha=0.82, solid_joinstyle="round", zorder=3)
        ax_bg.scatter([px0], [py0], s=10.5, c="white", edgecolors=col, linewidths=0.85, zorder=7)
        ax_bg.scatter([tx], [ty], s=8.5, c=col, edgecolors="white", linewidths=0.45, zorder=7)

        if mode == "hero_right":
            draw_card(
                fig,
                ax_bg,
                W_MM=W_MM,
                H_MM=H_MM,
                x0=x0,
                y0=y0,
                cw=cw,
                ch=ch,
                title=label,
                stat=f"{cnt:,} ({pct:.1f}%)",
                col=col,
                arr=arr,
                hdr_h=5.2,
                title_fs=6.4,
                stat_fs=6.0,
            )
        else:
            draw_card(
                fig,
                ax_bg,
                W_MM=W_MM,
                H_MM=H_MM,
                x0=x0,
                y0=y0,
                cw=cw,
                ch=ch,
                title=label,
                stat=f"{cnt:,} ({pct:.1f}%)",
                col=col,
                arr=arr,
                hdr_h=4.3,
                title_fs=5.5,
                stat_fs=5.0,
            )

    scale_theta = math.radians(18.0)
    for rv in ref_ticks:
        rr = val_to_r(rv)
        ax_bg.text(
            cx + rr * math.cos(scale_theta),
            cy + rr * math.sin(scale_theta),
            f"{rv // 1000}k",
            fontsize=4.6,
            color="#475569",
            ha="center",
            va="center",
            bbox=dict(facecolor="white", alpha=0.92, edgecolor="none", pad=0.4),
            zorder=9,
        )

    ax_bg.add_patch(Circle((cx, cy), r_in, facecolor="white", edgecolor="#CBD5E1", lw=0.55, zorder=9))
    ax_bg.text(cx, cy + 2.5, f"{total:,}", fontsize=10.8, fontweight="bold", color="#111111", ha="center", va="center", zorder=10)
    ax_bg.text(cx, cy - 2.2, "public figures", fontsize=5.3, fontweight="bold", color="#1F2937", ha="center", va="center", zorder=10)
    ax_bg.text(cx, cy - 5.3, "9 atomic + 1 composite", fontsize=4.4, color="#475569", ha="center", va="center", zorder=10)

    # Right Bottom Booktabs Corpus Statistical Breakdown
    bx0, by0, bw, bh = 152.0, 12.0, 78.0, 65.0
    ax_t = fig.add_axes([bx0 / W_MM, by0 / H_MM, bw / W_MM, bh / H_MM])
    ax_t.axis("off")
    ax_t.set_xlim(0.0, 1.0)
    ax_t.set_ylim(0.0, 13.0)

    ax_t.text(0.0, 12.75, "Corpus statistical breakdown (ranked)", fontsize=6.1, fontweight="bold", color="#111111", ha="left", va="top")
    ax_t.plot([0.0, 1.0], [11.95, 11.95], color="#111111", lw=0.90)
    ax_t.text(0.00, 11.40, "Plot type", fontsize=5.2, fontweight="bold", color="#111111", ha="left", va="center")
    ax_t.text(0.45, 11.40, "n", fontsize=5.2, fontweight="bold", color="#111111", ha="right", va="center")
    ax_t.text(0.62, 11.40, "Share", fontsize=5.2, fontweight="bold", color="#111111", ha="right", va="center")
    ax_t.text(0.77, 11.40, "Cum.", fontsize=5.2, fontweight="bold", color="#111111", ha="right", va="center")
    ax_t.text(0.81, 11.40, "Weight", fontsize=5.2, fontweight="bold", color="#111111", ha="left", va="center")
    ax_t.plot([0.0, 1.0], [10.90, 10.90], color="#111111", lw=0.50)

    ranked = sorted(
        [(item[1], "Multi-panel" if item[1] == "multi_panel_figure" else item[2], item[3], int(counts[item[1]])) for item in PETAL_CONFIG],
        key=lambda r: -r[3],
    )
    cum = 0.0
    max_cnt = float(ranked[0][3])
    for idx, (_k, nm, col, cnt) in enumerate(ranked):
        yr = 10.35 - idx * 0.87
        pct = cnt / total * 100.0
        cum += pct
        if idx % 2 == 1:
            ax_t.add_patch(Rectangle((0.0, yr - 0.40), 1.0, 0.80, fc="#F8FAFC", ec="none", zorder=0))
        ax_t.add_patch(Rectangle((0.005, yr - 0.14), 0.022, 0.28, fc=col, ec="none", zorder=2))
        ax_t.text(0.042, yr, nm, fontsize=5.2, fontweight="bold" if idx == 0 else "normal", color="#111111", ha="left", va="center")
        ax_t.text(0.45, yr, f"{cnt:,}", fontsize=5.1, fontweight="bold" if idx == 0 else "normal", color="#111111", ha="right", va="center")
        ax_t.text(0.62, yr, f"{pct:.1f}%", fontsize=5.1, color="#111111", ha="right", va="center")
        ax_t.text(0.77, yr, f"{cum:.1f}%", fontsize=5.0, color="#334155", ha="right", va="center")
        ax_t.add_patch(Rectangle((0.81, yr - 0.10), 0.185 * (cnt / max_cnt), 0.20, fc=col, ec="none", alpha=0.88, zorder=2))

    y_mid_rule = 10.35 - 9 * 0.87 - 0.50
    ax_t.plot([0.0, 1.0], [y_mid_rule, y_mid_rule], color="#111111", lw=0.50)
    ax_t.text(
        0.0,
        y_mid_rule - 0.55,
        f"Median: {med_v:,.0f} (IQR {q1_v:,.0f}–{q3_v:,.0f})   ·   Mean ± SD: {mean_v:,.0f} ± {sd_v:,.0f}",
        fontsize=4.9,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="center",
    )
    ax_t.text(
        0.0,
        y_mid_rule - 1.25,
        f"Top-3 share: {top3_pct:.1f}%   ·   Range: {int(vals.min()):,}–{int(vals.max()):,} ({vals.max()/vals.min():.1f}×)   ·   Balance H'/Hmax: {evenness:.2f}",
        fontsize=4.9,
        color="#1F2937",
        ha="left",
        va="center",
    )
    ax_t.plot([0.0, 1.0], [y_mid_rule - 1.75, y_mid_rule - 1.75], color="#111111", lw=0.90)

    ax_bg.text(
        6.0,
        5.5,
        f"Source: data/reference_candidate_facets.json (generated {generated_at}) · Rendered with scripts/render_readme_scale_overview.py",
        fontsize=4.9,
        color="#475569",
        ha="left",
        va="center",
    )

    OUT_BASE.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("png", "pdf", "svg"):
        target = OUT_BASE.with_suffix(f".{suffix}")
        kwargs = {"facecolor": "white"}
        if suffix == "png":
            kwargs["dpi"] = 300
        fig.savefig(target, **kwargs)
    plt.close(fig)

    svg_path = OUT_BASE.with_suffix(".svg")
    svg_text = svg_path.read_text(encoding="utf-8")
    svg_path.write_text("\n".join(line.rstrip() for line in svg_text.splitlines()) + "\n", encoding="utf-8")

    if PAGES_PNG.parent.exists():
        shutil.copy2(OUT_BASE.with_suffix(".png"), PAGES_PNG)

    print(OUT_BASE.with_suffix(".png"))
    print(OUT_BASE.with_suffix(".pdf"))
    print(OUT_BASE.with_suffix(".svg"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
