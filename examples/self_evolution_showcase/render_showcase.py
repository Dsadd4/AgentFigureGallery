#!/usr/bin/env python3
"""Generate a standalone, 100% synthetic Nature-caliber multi-panel figure
and a Gen 0 -> Gen 1 -> Gen 3 self-evolution hero banner for AgentFigureGallery.

Zero private data, zero external template dependencies (numpy, scipy, matplotlib, Pillow only).
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import gaussian_kde
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import ConnectionPatch, FancyBboxPatch, Rectangle
from PIL import Image

OUT_DIR = Path(__file__).resolve().parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Publication typography & line standards (pure black text, crisp hairlines)
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 6.5,
    "axes.titlesize": 7.0,
    "axes.labelsize": 6.5,
    "xtick.labelsize": 5.8,
    "ytick.labelsize": 5.8,
    "legend.fontsize": 5.8,
    "text.color": "#111111",
    "axes.labelcolor": "#111111",
    "axes.edgecolor": "#111111",
    "xtick.color": "#111111",
    "ytick.color": "#111111",
    "axes.linewidth": 0.55,
    "xtick.major.width": 0.55,
    "ytick.major.width": 0.55,
    "xtick.major.size": 2.2,
    "ytick.major.size": 2.2,
    "xtick.major.pad": 2.0,
    "ytick.major.pad": 2.0,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
})

# Low-saturation publication palette (distinct semantic roles)
CLUSTER_COLORS = {
    "Naive T": "#7AA6CC",
    "Effector T": "#3965BB",
    "Exhausted T": "#9494D3",
    "NK cell": "#72B6A1",
    "Myeloid": "#F2CF91",
    "B / Plasma": "#E6A9BA",
}
METHOD_COLORS = {
    "Evolved (Gen 3)": "#3965BB",
    "Ref-only (Gen 1)": "#E9A0AA",
    "Baseline A": "#72B6A1",
    "Baseline B": "#A8A8A8",
}

CMAP_DIV = LinearSegmentedColormap.from_list(
    "pub_div", ["#5B4B9A", "#A89CD0", "#F7F7F8", "#EBB97B", "#B86E1D"], N=256
)
CMAP_SEQ = LinearSegmentedColormap.from_list(
    "pub_seq", ["#F4F7FB", "#C7DCF0", "#7AA6CC", "#3965BB", "#1D356B"], N=256
)


def mm_ax(fig: plt.Figure, x: float, y: float, w: float, h: float, W: float, H: float):
    """Place an Axes using top-left millimeter coordinates."""
    return fig.add_axes([x / W, 1.0 - (y + h) / H, w / W, h / H])


def clean_ax(ax: plt.Axes, box: bool = False):
    if not box:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    else:
        for s in ax.spines.values():
            s.set_visible(True)
            s.set_linewidth(0.6)
            s.set_color("#111111")


def panel_letter(fig: plt.Figure, letter: str, x_mm: float, y_mm: float, W: float, H: float):
    fig.text(
        x_mm / W,
        1.0 - y_mm / H,
        letter,
        fontsize=9.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )


def generate_synthetic_data(seed: int = 42):
    rng = np.random.default_rng(seed)

    # 1. High-density organic single-cell manifold (15,200 cells incl. transition bridge)
    def curved_cluster(n, cx, cy, sx, sy, angle=0.0, bend=0.0):
        u = rng.normal(0, sx, n)
        v = rng.normal(0, sy, n) + bend * (u ** 2)
        ca, sa = np.cos(angle), np.sin(angle)
        x = cx + u * ca - v * sa
        y = cy + u * sa + v * ca
        return x, y

    clusters = []
    specs = [
        ("Naive T", 2800, -3.1, -1.6, 0.72, 0.42, 0.35, 0.14),
        ("Effector T", 3200, -0.4, 0.6, 0.85, 0.42, 0.55, -0.18),
        ("Exhausted T", 2200, 1.5, 2.2, 0.62, 0.36, -0.25, 0.16),
        ("NK cell", 1900, -2.0, 2.3, 0.56, 0.36, -0.45, -0.12),
        ("Myeloid", 2400, 2.7, -1.2, 0.78, 0.46, 0.25, 0.10),
        ("B / Plasma", 1500, 0.3, -2.8, 0.52, 0.32, -0.15, 0.12),
    ]
    xs, ys, labels = [], [], []
    for name, n, cx, cy, sx, sy, ang, bend in specs:
        x, y = curved_cluster(n, cx, cy, sx, sy, ang, bend)
        xs.append(x)
        ys.append(y)
        labels.extend([name] * n)
    # Add fine transition bridge between Naive -> Effector -> Exhausted
    t_bridge = rng.uniform(0.0, 1.0, 1200)
    bx = -2.6 + 4.0 * t_bridge + rng.normal(0, 0.22, 1200)
    by = -1.3 + 3.5 * t_bridge + 0.55 * np.sin(t_bridge * np.pi) + rng.normal(0, 0.20, 1200)
    b_lbl = np.where(t_bridge < 0.35, "Naive T", np.where(t_bridge < 0.72, "Effector T", "Exhausted T"))
    xs.append(bx)
    ys.append(by)
    labels.extend(b_lbl.tolist())

    umap_x = np.concatenate(xs)
    umap_y = np.concatenate(ys)
    umap_lbl = np.array(labels)

    # 2. Spatial tissue section (3,400 spots inside organic tissue boundary)
    gx, gy = np.meshgrid(np.linspace(-1.05, 1.05, 76), np.linspace(-1.05, 1.05, 76))
    sx = gx.ravel() + rng.normal(0, 0.008, gx.size)
    sy = gy.ravel() + rng.normal(0, 0.008, gy.size)
    theta = np.arctan2(sy, sx)
    r_bound = 0.88 + 0.10 * np.cos(2 * theta - 0.5) + 0.06 * np.sin(3 * theta + 0.4)
    r = np.hypot(sx, sy)
    mask = r <= r_bound
    sx, sy, r, theta = sx[mask], sy[mask], r[mask], theta[mask]

    # Define 4 spatial niches + continuous infiltration score
    core_dist = np.hypot(sx - 0.12, sy - 0.08)
    niche = np.full(sx.shape, 0, dtype=int)  # 0: Stroma, 1: Border, 2: Core, 3: Tertiary lymphoid
    niche[core_dist < 0.58 + 0.06 * np.sin(4 * theta)] = 1
    niche[core_dist < 0.36 + 0.05 * np.cos(3 * theta)] = 2
    tls_dist = np.hypot(sx + 0.44, sy - 0.26)
    niche[tls_dist < 0.22] = 3

    infil = (
        0.85 * np.exp(-((core_dist - 0.46) / 0.17) ** 2)
        + 0.92 * np.exp(-(tls_dist / 0.20) ** 2)
        + 0.14 * (1.0 - r)
        + rng.normal(0, 0.055, sx.shape)
    )
    infil = np.clip(infil, 0.0, 1.05)

    # 3. Annotated heatmap (12 markers x 6 cell states)
    genes = [
        "TCF7", "CCR7",
        "GZMB", "IFNG", "PRF1",
        "PDCD1", "LAG3",
        "NKG7", "KLRD1",
        "LYZ", "CD68",
        "MS4A1",
    ]
    gene_groups = [
        "Naive", "Naive",
        "Cytotoxic", "Cytotoxic", "Cytotoxic",
        "Exhaust.", "Exhaust.",
        "NK", "NK",
        "Myeloid", "Myeloid",
        "B cell",
    ]
    states = ["Naive T", "Effector T", "Exhausted T", "NK cell", "Myeloid", "B / Plasma"]
    base_mat = np.array([
        [ 1.75, -0.45, -1.10, -0.95, -0.80, -0.60],  # TCF7
        [ 1.62, -0.35, -0.95, -1.05, -0.70, -0.40],  # CCR7
        [-0.95,  1.82,  0.68,  1.12, -0.90, -1.15],  # GZMB
        [-0.88,  1.65,  0.42,  0.75, -0.75, -1.05],  # IFNG
        [-0.82,  1.54,  0.30,  1.35, -0.85, -1.10],  # PRF1
        [-1.05,  0.52,  1.88, -0.35, -0.70, -0.95],  # PDCD1
        [-0.95,  0.38,  1.72, -0.15, -0.82, -0.98],  # LAG3
        [-0.78,  0.95,  0.45,  1.78, -0.85, -1.05],  # NKG7
        [-0.92,  0.42,  0.10,  1.85, -0.90, -1.02],  # KLRD1
        [-0.85, -0.78, -0.72, -0.88,  1.88, -0.55],  # LYZ
        [-0.90, -0.82, -0.65, -0.80,  1.74, -0.48],  # CD68
        [-0.80, -0.92, -0.88, -0.95, -0.62,  1.92],  # MS4A1
    ])
    mat = base_mat + rng.normal(0, 0.06, base_mat.shape)

    # 4. Intervention condition distributions (half-violin + jitter)
    cond_names = ["Control", "Low", "High", "Combo"]
    cond_means = [0.34, 0.49, 0.64, 0.77]
    cond_stds = [0.09, 0.10, 0.085, 0.075]
    cond_vals = [
        np.clip(rng.normal(m, s, 95), 0.05, 0.98)
        for m, s in zip(cond_means, cond_stds)
    ]

    # 5. Method benchmark curve across signal-to-noise / sample budgets
    x_curve = np.linspace(0, 100, 50)
    def sat_curve(y0, ymax, k, noise_s):
        mu = y0 + (ymax - y0) * (1.0 - np.exp(-k * x_curve / 100.0))
        sd = noise_s * (0.65 + 0.5 * np.exp(-2.0 * x_curve / 100.0))
        return mu, sd

    curves = {
        "Evolved (Gen 3)": sat_curve(0.46, 0.945, 3.6, 0.015),
        "Ref-only (Gen 1)": sat_curve(0.45, 0.878, 3.1, 0.018),
        "Baseline A": sat_curve(0.44, 0.825, 2.7, 0.019),
        "Baseline B": sat_curve(0.42, 0.765, 2.4, 0.021),
    }

    return {
        "umap": (umap_x, umap_y, umap_lbl),
        "spatial": (sx, sy, niche, infil),
        "heatmap": (genes, gene_groups, states, mat),
        "violin": (cond_names, cond_vals),
        "curves": (x_curve, curves),
    }


def render_gen3_plate(data: dict, out_png: Path, out_pdf: Path):
    W, H = 192.0, 134.0
    fig = plt.figure(figsize=(W / 25.4, H / 25.4), dpi=300, facecolor="white")

    # =========================================================================
    # PANEL a: High-density Single-cell Manifold + Zoom Inset (x=4..98, y=4..66)
    # =========================================================================
    panel_letter(fig, "a", 2.5, 2.5, W, H)
    umap_x, umap_y, umap_lbl = data["umap"]
    rng = np.random.default_rng(7)
    order = rng.permutation(len(umap_x))

    # Overview axes
    ax_a = mm_ax(fig, 11, 9, 49, 51, W, H)
    clean_ax(ax_a)
    for lbl in CLUSTER_COLORS:
        m = umap_lbl[order] == lbl
        ax_a.scatter(
            umap_x[order][m], umap_y[order][m],
            s=1.1, c=CLUSTER_COLORS[lbl], alpha=0.68, linewidths=0, rasterized=True
        )
    ax_a.set_xlim(-5.1, 4.7)
    ax_a.set_ylim(-4.1, 3.8)
    ax_a.set_xlabel("UMAP 1", labelpad=1.5)
    ax_a.set_ylabel("UMAP 2", labelpad=1.5)
    ax_a.set_title("Immune cell manifold (n = 15,200)", loc="left", pad=3.5, fontweight="normal")
    ax_a.set_xticks([-4, -2, 0, 2, 4])
    ax_a.set_yticks([-4, -2, 0, 2])

    # Direct clean cluster labels positioned outside dense cores
    label_pos = {
        "Naive T": (-4.85, -2.95, "left"),
        "NK cell": (-4.75, 3.10, "left"),
        "Myeloid": (4.55, -2.55, "right"),
        "B / Plasma": (0.45, -3.85, "center"),
    }
    for name, (lx, ly, ha) in label_pos.items():
        ax_a.text(lx, ly, name, fontsize=5.8, color="#111111", ha=ha, va="center")

    # Zoom box on Effector -> Exhausted activation transition
    zx0, zx1, zy0, zy1 = -1.45, 2.55, -0.35, 3.25
    rect = Rectangle((zx0, zy0), zx1 - zx0, zy1 - zy0, fill=False, ec="#111111", lw=0.65, zorder=10)
    ax_a.add_patch(rect)

    # Zoom inset axes (right of overview)
    ax_az = mm_ax(fig, 65, 11, 32, 46, W, H)
    clean_ax(ax_az, box=True)
    in_z = (umap_x >= zx0) & (umap_x <= zx1) & (umap_y >= zy0) & (umap_y <= zy1)
    # Soft background scatter
    for lbl in ["Naive T", "NK cell", "Myeloid", "B / Plasma"]:
        m = in_z & (umap_lbl == lbl)
        if m.any():
            ax_az.scatter(umap_x[m], umap_y[m], s=1.6, c="#D9D9D9", alpha=0.55, linewidths=0, rasterized=True)
    for lbl in ["Effector T", "Exhausted T"]:
        m = in_z & (umap_lbl == lbl)
        ax_az.scatter(umap_x[m], umap_y[m], s=2.2, c=CLUSTER_COLORS[lbl], alpha=0.72, linewidths=0, rasterized=True)
        # Density contour lines for zoomed subpopulations
        pts = np.vstack([umap_x[m], umap_y[m]])
        kde = gaussian_kde(pts)
        gx, gy = np.meshgrid(np.linspace(zx0, zx1, 60), np.linspace(zy0, zy1, 60))
        zz = kde(np.vstack([gx.ravel(), gy.ravel()])).reshape(gx.shape)
        levels = np.quantile(zz[zz > zz.max() * 0.15], [0.55, 0.85])
        ax_az.contour(gx, gy, zz, levels=levels, colors=["#1D356B" if lbl == "Effector T" else "#5B4B9A"], linewidths=0.55, alpha=0.85)

    # Clean non-overlapping cluster annotations in zoom whitespace with subtle halo
    halo = dict(facecolor="white", alpha=0.86, edgecolor="none", pad=1.1)
    ax_az.annotate(
        "", xy=(1.52, 2.08), xytext=(-0.42, 0.58),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.9, connectionstyle="arc3,rad=-0.16", mutation_scale=7.5),
        zorder=12,
    )
    ax_az.text(2.38, -0.18, "Effector T", fontsize=5.8, color="#1D356B", fontweight="bold", ha="right", va="bottom", bbox=halo, zorder=14)
    ax_az.plot([1.22, 0.42], [-0.02, 0.25], color="#1D356B", lw=0.5, zorder=13)
    ax_az.text(-1.28, 3.08, "Exhausted T", fontsize=5.8, color="#5B4B9A", fontweight="bold", ha="left", va="top", bbox=halo, zorder=14)
    ax_az.plot([0.38, 1.10], [2.92, 2.48], color="#5B4B9A", lw=0.5, zorder=13)
    ax_az.text(0.28, 1.58, "Activation", fontsize=5.5, color="#111111", rotation=36, ha="center", va="center", bbox=halo, zorder=14)
    ax_az.set_xlim(zx0, zx1)
    ax_az.set_ylim(zy0, zy1)
    ax_az.set_xticks([])
    ax_az.set_yticks([])
    ax_az.set_title("Transition zoom", loc="left", pad=3.0, fontsize=6.5)

    # Clean two-corner leader lines connecting box to zoom
    for (p_a, p_b) in [((zx1, zy1), (zx0, zy1)), ((zx1, zy0), (zx0, zy0))]:
        con = ConnectionPatch(
            xyA=p_a, coordsA=ax_a.transData,
            xyB=p_b, coordsB=ax_az.transData,
            color="#111111", lw=0.55, ls="-", zorder=15
        )
        fig.add_artist(con)

    # =========================================================================
    # PANEL b: Spatial Tissue Microenvironment (x=102..188, y=4..66)
    # =========================================================================
    panel_letter(fig, "b", 101.5, 2.5, W, H)
    sx, sy, niche, infil = data["spatial"]
    niche_palette = ["#E2E6EC", "#7AA6CC", "#E6A9BA", "#3965BB"]
    niche_names = ["Stroma", "Border", "Core", "TLS hub"]

    ax_b1 = mm_ax(fig, 105, 10, 38, 43, W, H)
    ax_b1.set_aspect("equal")
    for k, col in enumerate(niche_palette):
        m = niche == k
        ax_b1.scatter(sx[m], sy[m], s=3.4, c=col, linewidths=0, rasterized=True)
    ax_b1.set_xlim(-1.08, 1.08)
    ax_b1.set_ylim(-1.08, 1.08)
    ax_b1.axis("off")
    ax_b1.set_title("Spatial tissue niches", loc="left", pad=3.0, fontsize=6.8)
    # Scale bar
    ax_b1.plot([0.45, 0.92], [-0.95, -0.95], color="#111111", lw=1.2)
    ax_b1.text(0.685, -1.03, "250 μm", fontsize=5.5, ha="center", va="top")

    # Compact horizontal legend under b1 (no frame)
    ax_bleg = mm_ax(fig, 105, 55, 42, 6, W, H)
    ax_bleg.axis("off")
    for idx, (nm, col) in enumerate(zip(niche_names, niche_palette)):
        xp = idx * 0.255
        ax_bleg.scatter([xp + 0.02], [0.5], s=14, c=col, linewidths=0)
        ax_bleg.text(xp + 0.055, 0.5, nm, fontsize=5.6, va="center", ha="left")
    ax_bleg.set_xlim(0, 1.05)
    ax_bleg.set_ylim(0, 1)

    # b2: Continuous infiltration gradient
    ax_b2 = mm_ax(fig, 146, 10, 38, 43, W, H)
    ax_b2.set_aspect("equal")
    sc = ax_b2.scatter(sx, sy, s=3.4, c=infil, cmap=CMAP_SEQ, vmin=0.0, vmax=1.0, linewidths=0, rasterized=True)
    ax_b2.set_xlim(-1.08, 1.08)
    ax_b2.set_ylim(-1.08, 1.08)
    ax_b2.axis("off")
    ax_b2.set_title("Infiltration score", loc="left", pad=3.0, fontsize=6.8)

    cax_b = mm_ax(fig, 152, 56.5, 26, 2.6, W, H)
    cb_b = fig.colorbar(sc, cax=cax_b, orientation="horizontal")
    cb_b.outline.set_linewidth(0.45)
    cb_b.set_ticks([0.0, 0.5, 1.0])
    cb_b.ax.tick_params(labelsize=5.5, length=1.8, width=0.45, pad=1.2)

    # =========================================================================
    # PANEL c: Annotated Marker Heatmap (x=4..71, y=70..132)
    # =========================================================================
    panel_letter(fig, "c", 2.5, 68.5, W, H)
    genes, gene_groups, states, mat = data["heatmap"]

    # Top state color strip
    ax_ctop = mm_ax(fig, 18, 75, 42, 2.5, W, H)
    for i, st in enumerate(states):
        ax_ctop.add_patch(Rectangle((i, 0), 1, 1, fc=CLUSTER_COLORS[st], ec="white", lw=0.6))
    ax_ctop.set_xlim(0, len(states))
    ax_ctop.set_ylim(0, 1)
    ax_ctop.axis("off")
    ax_ctop.set_title("State marker z-score", loc="left", pad=3.0, fontsize=6.8)

    ax_c = mm_ax(fig, 18, 78.2, 42, 42, W, H)
    norm_div = TwoSlopeNorm(vmin=-1.8, vcenter=0.0, vmax=1.8)
    im = ax_c.imshow(mat, cmap=CMAP_DIV, norm=norm_div, aspect="auto", interpolation="nearest")
    ax_c.set_yticks(np.arange(len(genes)))
    ax_c.set_yticklabels(genes, fontsize=5.6)
    ax_c.set_xticks(np.arange(len(states)))
    ax_c.set_xticklabels(["Naive", "Eff.", "Exh.", "NK", "Myel.", "B"], fontsize=5.6, rotation=28, ha="right")
    ax_c.tick_params(length=1.8, width=0.45)
    for s in ax_c.spines.values():
        s.set_linewidth(0.45)
    # Subtle cell gridlines
    ax_c.set_xticks(np.arange(-0.5, len(states), 1), minor=True)
    ax_c.set_yticks(np.arange(-0.5, len(genes), 1), minor=True)
    ax_c.grid(which="minor", color="white", linewidth=0.55)
    ax_c.tick_params(which="minor", length=0)

    # Vertical colorbar beside heatmap
    cax_c = mm_ax(fig, 62.0, 82, 2.6, 34, W, H)
    cb_c = fig.colorbar(im, cax=cax_c)
    cb_c.outline.set_linewidth(0.45)
    cb_c.set_ticks([-1.5, 0.0, 1.5])
    cb_c.set_label("Row z-score", fontsize=5.6, labelpad=2.0)
    cb_c.ax.tick_params(labelsize=5.5, length=1.8, width=0.45, pad=1.2)

    # =========================================================================
    # PANEL d: Half-Violin + Jitter Distribution (x=73..117, y=70..132)
    # =========================================================================
    panel_letter(fig, "d", 72.5, 68.5, W, H)
    cond_names, cond_vals = data["violin"]
    cond_cols = ["#B8C2CC", "#7AA6CC", "#72B6A1", "#3965BB"]

    ax_d = mm_ax(fig, 83, 76, 36, 46, W, H)
    clean_ax(ax_d)
    y_grid = np.linspace(0.05, 1.0, 120)
    rng_j = np.random.default_rng(19)
    for i, (vals, col) in enumerate(zip(cond_vals, cond_cols)):
        kde = gaussian_kde(vals)
        dens = kde(y_grid)
        dens = dens / dens.max() * 0.34
        # Right half violin (no dark border)
        ax_d.fill_betweenx(y_grid, i + 0.04, i + 0.04 + dens, color=col, alpha=0.72, lw=0)
        # Left jittered points
        jx = i - 0.14 + rng_j.uniform(-0.08, 0.08, len(vals))
        ax_d.scatter(jx, vals, s=2.6, color=col, alpha=0.55, linewidths=0, rasterized=True)
        # Quartile bar + white median dot
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        ax_d.plot([i + 0.04, i + 0.04], [q1, q3], color="#111111", lw=1.6, solid_capstyle="round", zorder=6)
        ax_d.scatter([i + 0.04], [med], s=11, color="white", edgecolor="#111111", lw=0.65, zorder=7)

    # Clean significance bracket
    ax_d.plot([0, 0, 3, 3], [0.955, 0.98, 0.98, 0.955], color="#111111", lw=0.55)
    ax_d.text(1.5, 0.995, "P < 0.001", fontsize=5.8, ha="center", va="bottom")
    ax_d.set_xlim(-0.5, 3.55)
    ax_d.set_ylim(0.05, 1.07)
    ax_d.set_xticks(range(4))
    ax_d.set_xticklabels(cond_names, fontsize=5.8)
    ax_d.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax_d.set_ylabel("Activation score", labelpad=1.5)
    ax_d.set_title("Dose-response shift", loc="left", pad=3.0, fontsize=6.8)

    # =========================================================================
    # PANEL e: Method Comparison Curve + Shaded Gain + Zoom Inset (x=123..191, y=70..132)
    # =========================================================================
    panel_letter(fig, "e", 122.5, 68.5, W, H)
    x_c, curves = data["curves"]
    ax_e = mm_ax(fig, 132.5, 76, 40.5, 46, W, H)
    clean_ax(ax_e)

    mu_ours, sd_ours = curves["Evolved (Gen 3)"]
    mu_ref, sd_ref = curves["Ref-only (Gen 1)"]
    # Subtle gain shading between Gen 3 and Gen 1
    ax_e.fill_between(x_c, mu_ref, mu_ours, color="#3965BB", alpha=0.13, lw=0)

    for name, (mu, sd) in curves.items():
        col = METHOD_COLORS[name]
        lw = 1.35 if name == "Evolved (Gen 3)" else (1.1 if name == "Ref-only (Gen 1)" else 0.9)
        ax_e.fill_between(x_c, mu - sd, mu + sd, color=col, alpha=0.14, lw=0)
        ax_e.plot(x_c, mu, color=col, lw=lw, label=name)

    # Direct end-of-line labels cleanly inside right margin (never clipped)
    short_labels = {
        "Evolved (Gen 3)": ("Gen 3\n(evolved)", 0.012, "#1D356B", "bold"),
        "Ref-only (Gen 1)": ("Gen 1\n(ref-only)", 0.000, "#B34B5A", "normal"),
        "Baseline A": ("Base A", -0.004, "#3C7D6B", "normal"),
        "Baseline B": ("Base B", -0.010, "#444444", "normal"),
    }
    for name, (lbl_txt, dy, tcol, fw) in short_labels.items():
        y_end = curves[name][0][-1] + dy
        ax_e.text(102.5, y_end, lbl_txt, fontsize=5.3, color=tcol, fontweight=fw, va="center", ha="left", linespacing=1.05, clip_on=False)

    ax_e.set_xlim(0, 100)
    ax_e.set_ylim(0.40, 1.00)
    ax_e.set_xticks([0, 25, 50, 75, 100])
    ax_e.set_yticks([0.4, 0.6, 0.8, 1.0])
    ax_e.set_xlabel("Training budget (%)", labelpad=1.5)
    ax_e.set_ylabel("Macro F1 score", labelpad=1.5)
    ax_e.set_title("Benchmark scaling", loc="left", pad=3.0, fontsize=6.8)

    # Highlight box on high-budget regime + crisp nested zoom inset (white backing, right ticks)
    bx0, bx1, by0, by1 = 62, 98, 0.82, 0.96
    ax_e.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ec="#111111", lw=0.55, ls="--", zorder=8))
    ax_ez = mm_ax(fig, 149.0, 99.5, 22.0, 18.0, W, H)
    ax_ez.set_facecolor("white")
    ax_ez.set_zorder(12)
    clean_ax(ax_ez, box=True)
    m_z = (x_c >= bx0) & (x_c <= bx1)
    ax_ez.fill_between(x_c[m_z], mu_ref[m_z], mu_ours[m_z], color="#3965BB", alpha=0.16, lw=0)
    for name in ["Evolved (Gen 3)", "Ref-only (Gen 1)"]:
        mu, sd = curves[name]
        ax_ez.plot(x_c[m_z], mu[m_z], color=METHOD_COLORS[name], lw=1.15 if "Gen 3" in name else 0.95)
    gain_pct = (mu_ours[-1] - mu_ref[-1]) * 100.0
    ax_ez.text(80, 0.946, f"+{gain_pct:.1f}%", fontsize=5.5, color="#1D356B", fontweight="bold", ha="center", va="top")
    ax_ez.set_xlim(bx0, bx1)
    ax_ez.set_ylim(by0, by1)
    ax_ez.set_xticks([70, 95])
    ax_ez.set_yticks([0.84, 0.94])
    ax_ez.yaxis.tick_right()
    ax_ez.tick_params(labelsize=4.9, length=1.5, pad=1.0)
    # Thin connector from dashed box bottom-left to zoom inset top-left
    con_e = ConnectionPatch(
        xyA=(bx0, by0), coordsA=ax_e.transData,
        xyB=(bx0, by1), coordsB=ax_ez.transData,
        color="#111111", lw=0.45, ls="--", zorder=13
    )
    fig.add_artist(con_e)

    # Adjust right margin so direct labels stay cleanly inside figure
    fig.savefig(out_png, dpi=300, facecolor="white")
    fig.savefig(out_pdf, facecolor="white")
    plt.close(fig)


def render_hero_evolution(data: dict, gen3_png: Path, out_hero: Path):
    """Render a crisp 3-stage Gen 0 -> Gen 1 -> Gen 3 README hero banner."""
    W, H = 228.0, 92.0
    fig = plt.figure(figsize=(W / 25.4, H / 25.4), dpi=300, facecolor="white")

    # Subtle stage header strip
    stages = [
        (3.5, 56.0, "Gen 0 · Prompt-only", "No references, no taste memory", "#8C3B44", "#FDF2F3"),
        (64.0, 56.0, "Gen 1 · Reference-guided", "First visual retrieval, single-panel", "#8A6118", "#FDF8EE"),
        (124.5, 100.0, "Gen 3 · Self-Evolved Taste Memory", "After 3 rounds of like / reject & living rules", "#1D356B", "#EFF4FB"),
    ]
    for sx, sw, title, sub, fg, bg in stages:
        ax_h = mm_ax(fig, sx, 2.2, sw, 11.2, W, H)
        ax_h.axis("off")
        ax_h.add_patch(FancyBboxPatch((0.008, 0.08), 0.984, 0.84, boxstyle="round,pad=0.0,rounding_size=0.08", fc=bg, ec=fg, lw=0.7))
        ax_h.text(0.04, 0.67, title, fontsize=7.2, fontweight="bold", color=fg, va="center", ha="left")
        ax_h.text(0.04, 0.29, sub, fontsize=5.7, color="#111111", va="center", ha="left")
        ax_h.set_xlim(0, 1)
        ax_h.set_ylim(0, 1)

    # Arrows between stages
    for ax_pos in [60.2, 120.7]:
        fig.text(ax_pos / W, 1.0 - 44.0 / H, "→", fontsize=14, fontweight="bold", color="#3965BB", ha="center", va="center")

    # Stage 0: Typical ugly default prompt-only scatter (same synthetic data, downsampled)
    umap_x, umap_y, umap_lbl = data["umap"]
    rng = np.random.default_rng(101)
    idx0 = rng.choice(len(umap_x), 420, replace=False)
    default_cols = {
        "Naive T": "#1f77b4",
        "Effector T": "#ff7f0e",
        "Exhausted T": "#2ca02c",
        "NK cell": "#d62728",
        "Myeloid": "#9467bd",
        "B / Plasma": "#8c564b",
    }
    ax0 = mm_ax(fig, 11.0, 18.5, 45.5, 55.0, W, H)
    ax0.grid(True, color="#BBBBBB", lw=0.7)
    for lbl, col in default_cols.items():
        m = umap_lbl[idx0] == lbl
        ax0.scatter(umap_x[idx0][m], umap_y[idx0][m], s=14, c=col, edgecolors="black", lw=0.4, label=lbl)
    ax0.legend(loc="upper left", fontsize=5.0, frameon=True, edgecolor="black", facecolor="white")
    ax0.set_title("Cell Clusters UMAP Plot", fontsize=7.0, fontweight="bold")
    ax0.set_xlabel("umap_1", fontsize=6.0)
    ax0.set_ylabel("umap_2", fontsize=6.0)
    ax0.tick_params(labelsize=5.3)

    def draw_bullets(ax_b, items):
        ax_b.axis("off")
        ax_b.set_xlim(0, 1)
        ax_b.set_ylim(0, 1)
        for idx, (dot_col, txt_col, fw, text) in enumerate(items):
            y = 0.70 if idx == 0 else 0.24
            ax_b.scatter([0.022], [y], s=14, c=dot_col, linewidths=0)
            ax_b.text(0.052, y, text, fontsize=5.5, color=txt_col, fontweight=fw, va="center", ha="left")

    # Bottom critique bar for Gen 0
    ax0_f = mm_ax(fig, 3.5, 81.2, 56.0, 8.8, W, H)
    draw_bullets(ax0_f, [
        ("#C0392B", "#8C3B44", "normal", "Default harsh colors, heavy grid & box"),
        ("#C0392B", "#8C3B44", "normal", "Legend occludes data; single flat panel"),
    ])

    # Stage 1: Cleaner single-panel reference-guided plot
    idx1 = rng.choice(len(umap_x), 1800, replace=False)
    ax1 = mm_ax(fig, 71.5, 18.5, 45.5, 55.0, W, H)
    clean_ax(ax1)
    for lbl, col in CLUSTER_COLORS.items():
        m = umap_lbl[idx1] == lbl
        ax1.scatter(umap_x[idx1][m], umap_y[idx1][m], s=3.0, c=col, alpha=0.75, linewidths=0)
    ax1.set_xlim(-5.1, 4.7)
    ax1.set_ylim(-4.1, 3.8)
    ax1.set_title("Immune cell embedding", loc="left", fontsize=6.8)
    ax1.set_xlabel("UMAP 1", fontsize=6.0)
    ax1.set_ylabel("UMAP 2", fontsize=6.0)
    ax1.tick_params(labelsize=5.3)
    for lbl, (lx, ly) in [
        ("Naive T", (-3.1, -1.6)), ("Effector T", (-0.4, 0.6)), ("Exhausted T", (1.5, 2.2)),
        ("NK cell", (-2.0, 2.3)), ("Myeloid", (2.7, -1.2)), ("B / Plasma", (0.3, -2.8)),
    ]:
        ax1.text(lx, ly, lbl, fontsize=5.3, ha="center", va="center", color="#111111")

    ax1_f = mm_ax(fig, 64.0, 81.2, 56.0, 8.8, W, H)
    draw_bullets(ax1_f, [
        ("#2D6A4F", "#2D6A4F", "normal", "Clean axes & publication palette"),
        ("#B7791F", "#8A6118", "normal", "Still single-panel; labels sit on points"),
    ])

    # Stage 3: Embed the crisp Gen 3 multi-panel plate
    ax3 = mm_ax(fig, 124.5, 14.5, 100.0, 66.0, W, H)
    img3 = Image.open(gen3_png)
    ax3.imshow(img3)
    ax3.set_xticks([])
    ax3.set_yticks([])
    for s in ax3.spines.values():
        s.set_edgecolor("#CBD5E1")
        s.set_linewidth(0.6)

    ax3_f = mm_ax(fig, 124.5, 81.2, 100.0, 8.8, W, H)
    ax3_f.axis("off")
    ax3_f.set_xlim(0, 1)
    ax3_f.set_ylim(0, 1)
    for idx, (fw, text) in enumerate([
        ("bold", "Learned taste: multi-panel story + zoom insets + non-overlapping labels"),
        ("normal", "Enforced anti-patterns: zero gridlines, zero chartjunk, semantic color consistency"),
    ]):
        y = 0.70 if idx == 0 else 0.24
        ax3_f.scatter([0.012], [y], s=14, c="#3965BB", linewidths=0)
        ax3_f.text(0.028, y, text, fontsize=5.5, color="#1D356B", fontweight=fw, va="center", ha="left")

    fig.savefig(out_hero, dpi=300, facecolor="white")
    plt.close(fig)


def make_zoom_crops(png_path: Path, out_dir: Path):
    """Save 2x2 zoom crops so we can inspect every pixel for label collisions."""
    out_dir.mkdir(exist_ok=True)
    im = Image.open(png_path)
    w, h = im.size
    crops = {
        "top_left_a.png": (0, 0, int(w * 0.54), int(h * 0.52)),
        "top_right_b.png": (int(w * 0.50), 0, w, int(h * 0.52)),
        "bottom_left_cd.png": (0, int(h * 0.48), int(w * 0.65), h),
        "bottom_right_e.png": (int(w * 0.60), int(h * 0.48), w, h),
    }
    for name, box in crops.items():
        im.crop(box).save(out_dir / name)


def main():
    data = generate_synthetic_data(seed=42)
    gen3_png = OUT_DIR / "showcase_gen3_nature_plate.png"
    gen3_pdf = OUT_DIR / "showcase_gen3_nature_plate.pdf"
    hero_png = OUT_DIR / "showcase_evolution_hero.png"
    render_gen3_plate(data, gen3_png, gen3_pdf)
    render_hero_evolution(data, gen3_png, hero_png)
    print("Generated:", gen3_png, hero_png)


if __name__ == "__main__":
    main()
