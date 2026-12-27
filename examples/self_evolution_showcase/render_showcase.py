#!/usr/bin/env python3
"""Generate AgentFigureGallery's flagship 100% synthetic self-evolution showcase:
  - Iteration 3 (Taste-Evolved): 6-panel non-homogenous Nature-caliber multi-panel plate
    (a: manifold + zoom + regression; b: alluvial flow + bubble matrix; c: violins;
     d: numeric score matrix; e: cohort annotated heatmap + side bars; f: curve zoom + mini distributions)
  - 3-stage Hero Banner: Prompt-only -> Iteration 1 (Reference-guided) -> Iteration 3 (Taste-Evolved)

Zero private data, zero external template imports (numpy, scipy, matplotlib, Pillow only).
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from scipy.stats import gaussian_kde
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import ConnectionPatch, FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path as MplPath
from PIL import Image

OUT_DIR = Path(__file__).resolve().parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 6.2,
    "axes.titlesize": 6.6,
    "axes.labelsize": 6.0,
    "xtick.labelsize": 5.4,
    "ytick.labelsize": 5.4,
    "legend.fontsize": 5.4,
    "text.color": "#111111",
    "axes.labelcolor": "#111111",
    "axes.edgecolor": "#111111",
    "xtick.color": "#111111",
    "ytick.color": "#111111",
    "axes.linewidth": 0.52,
    "xtick.major.width": 0.52,
    "ytick.major.width": 0.52,
    "xtick.major.size": 2.0,
    "ytick.major.size": 2.0,
    "xtick.major.pad": 1.6,
    "ytick.major.pad": 1.6,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
})

# Low-saturation publication palette (semantic consistency across all panels)
CLUSTER_COLORS = {
    "Naive T": "#7AA6CC",
    "Effector T": "#3965BB",
    "Exhausted T": "#8C78C4",
    "NK cell": "#63A996",
    "Myeloid": "#E8B968",
    "B / Plasma": "#DF8EA0",
}
METHOD_COLORS = {
    "Ours": "#3965BB",
    "Ref-Net": "#E9A0AA",
    "Base A": "#5AA69A",
    "Base B": "#A6A6A6",
}

CMAP_DIV = LinearSegmentedColormap.from_list(
    "pub_div", ["#5B4B9A", "#A89CD0", "#F7F7F8", "#EBB97B", "#B86E1D"], N=256
)
CMAP_BLUE = LinearSegmentedColormap.from_list(
    "pub_blue", ["#F4F7FB", "#C7DCF0", "#7AA6CC", "#3965BB", "#1D356B"], N=256
)
CMAP_TEAL = LinearSegmentedColormap.from_list(
    "pub_teal", ["#F6FAF9", "#CBE5DF", "#82C2B6", "#3D8E82", "#1F5E55"], N=256
)


def mm_ax(fig: plt.Figure, x: float, y: float, w: float, h: float, W: float, H: float) -> plt.Axes:
    return fig.add_axes([x / W, 1.0 - (y + h) / H, w / W, h / H])


def clean_ax(ax: plt.Axes, box: bool = False):
    if not box:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    else:
        for s in ax.spines.values():
            s.set_visible(True)
            s.set_linewidth(0.55)
            s.set_color("#111111")


def panel_letter(fig: plt.Figure, letter: str, x_mm: float, y_mm: float, W: float, H: float):
    fig.text(
        x_mm / W,
        1.0 - y_mm / H,
        letter,
        fontsize=9.2,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )


def generate_synthetic_data(seed: int = 42):
    rng = np.random.default_rng(seed)

    # 1. Single-cell manifold (12,500 cells) + tactile anchor subsample
    def curved_cluster(n, cx, cy, sx, sy, angle=0.0, bend=0.0):
        u = rng.normal(0, sx, n)
        v = rng.normal(0, sy, n) + bend * (u ** 2)
        ca, sa = np.cos(angle), np.sin(angle)
        return cx + u * ca - v * sa, cy + u * sa + v * ca

    specs = [
        ("Naive T", 2400, -3.1, -1.6, 0.70, 0.40, 0.35, 0.14),
        ("Effector T", 2700, -0.35, 0.55, 0.80, 0.40, 0.52, -0.16),
        ("Exhausted T", 1900, 1.55, 2.25, 0.58, 0.34, -0.25, 0.15),
        ("NK cell", 1600, -2.05, 2.30, 0.54, 0.34, -0.45, -0.12),
        ("Myeloid", 2000, 2.65, -1.25, 0.72, 0.44, 0.25, 0.10),
        ("B / Plasma", 1300, 0.30, -2.85, 0.50, 0.30, -0.15, 0.12),
    ]
    xs, ys, labels = [], [], []
    for name, n, cx, cy, sx, sy, ang, bend in specs:
        x, y = curved_cluster(n, cx, cy, sx, sy, ang, bend)
        xs.append(x)
        ys.append(y)
        labels.extend([name] * n)
    t_b = rng.uniform(0.0, 1.0, 900)
    bx = -2.5 + 3.9 * t_b + rng.normal(0, 0.22, 900)
    by = -1.2 + 3.4 * t_b + 0.52 * np.sin(t_b * np.pi) + rng.normal(0, 0.19, 900)
    b_lbl = np.where(t_b < 0.34, "Naive T", np.where(t_b < 0.72, "Effector T", "Exhausted T"))
    xs.append(bx)
    ys.append(by)
    labels.extend(b_lbl.tolist())

    umap_x = np.concatenate(xs)
    umap_y = np.concatenate(ys)
    umap_lbl = np.array(labels)

    # Regression inset data (tactile points)
    reg_x = rng.normal(0.0, 1.0, 72)
    reg_y = 0.74 * reg_x + rng.normal(0.0, 0.48, 72)

    # 2. Alluvial flow (4 niches -> 4 functional states) + Signaling bubble matrix (5 pathways x 4 states)
    flow_left = ["TLS hub", "Border", "Core", "Stroma"]
    flow_right = ["Effector", "Exhausted", "NK", "Myeloid"]
    flow_mat = np.array([
        [0.48, 0.14, 0.24, 0.14],  # TLS hub
        [0.42, 0.28, 0.18, 0.12],  # Border
        [0.14, 0.52, 0.10, 0.24],  # Core
        [0.12, 0.14, 0.16, 0.58],  # Stroma
    ])

    pathways = ["IFN-γ", "CXCL9/10", "PD-1", "TNF-α", "TGF-β"]
    bubble_pct = np.array([
        [0.86, 0.42, 0.74, 0.18],
        [0.78, 0.35, 0.48, 0.62],
        [0.34, 0.92, 0.22, 0.14],
        [0.52, 0.44, 0.60, 0.72],
        [0.16, 0.38, 0.14, 0.88],
    ])
    bubble_expr = np.array([
        [0.90, 0.45, 0.78, 0.20],
        [0.82, 0.40, 0.52, 0.65],
        [0.38, 0.94, 0.25, 0.18],
        [0.58, 0.48, 0.64, 0.76],
        [0.18, 0.42, 0.16, 0.91],
    ])

    # 3. Violin distributions (4 dose groups)
    cond_names = ["Ctrl", "Low", "High", "Combo"]
    cond_vals = [
        np.clip(rng.normal(m, s, 85), 0.05, 0.98)
        for m, s in [(0.33, 0.085), (0.48, 0.095), (0.64, 0.080), (0.78, 0.070)]
    ]

    # 4. Compact numeric score matrix (4 methods x 4 metrics)
    score_methods = ["Ours", "Ref-Net", "Base A", "Base B"]
    score_cols = ["F1", "AUROC", "Calib.", "Stab."]
    score_mat = np.array([
        [0.92, 0.95, 0.89, 0.91],
        [0.85, 0.89, 0.80, 0.84],
        [0.78, 0.83, 0.74, 0.79],
        [0.71, 0.76, 0.68, 0.73],
    ])

    # 5. Cohort annotated heatmap (10 pathways x 48 patients: 22 Responder vs 26 Non-responder)
    n_resp, n_non = 22, 26
    n_pat = n_resp + n_non
    pat_score = np.concatenate([
        np.sort(rng.uniform(0.55, 0.96, n_resp)),
        np.sort(rng.uniform(0.10, 0.52, n_non)),
    ])
    pat_stage = np.concatenate([
        rng.choice([0, 1], n_resp, p=[0.65, 0.35]),
        rng.choice([0, 1], n_non, p=[0.30, 0.70]),
    ])
    hm_rows = [
        "Cytotoxic", "IFN response", "T-cell infil.", "Antigen pres.", "TLS signature",
        "Checkpoints", "Glycolysis", "Hypoxia", "ECM stroma", "Angiogenesis",
    ]
    row_effects = np.array([1.25, 1.18, 1.05, 0.92, 0.86, 0.32, -0.58, -0.82, -1.04, -1.16])
    hm = np.zeros((len(hm_rows), n_pat))
    for i, eff in enumerate(row_effects):
        grad = (pat_score - pat_score.mean()) / pat_score.std()
        hm[i] = eff * grad + rng.normal(0, 0.42, n_pat)
    # Realistic missing entries (left white, never 0)
    miss_mask = rng.random(hm.shape) < 0.045
    hm_masked = np.ma.array(hm, mask=miss_mask)
    det_resp = np.clip(0.52 + 0.34 * np.tanh(row_effects) + rng.normal(0, 0.04, len(hm_rows)), 0.15, 0.98)
    det_non = np.clip(0.52 - 0.30 * np.tanh(row_effects) + rng.normal(0, 0.04, len(hm_rows)), 0.15, 0.96)
    corrs = np.clip(0.32 * np.tanh(row_effects) + rng.normal(0, 0.025, len(hm_rows)), -0.35, 0.35)

    # 6. Benchmark scaling curves + mini distribution histograms
    x_curve = np.linspace(0, 100, 50)
    def sat(y0, ymax, k, sd0):
        mu = y0 + (ymax - y0) * (1.0 - np.exp(-k * x_curve / 100.0))
        sd = sd0 * (0.65 + 0.45 * np.exp(-2.0 * x_curve / 100.0))
        return mu, sd

    curves = {
        "Ours": sat(0.46, 0.945, 3.6, 0.014),
        "Ref-Net": sat(0.45, 0.878, 3.1, 0.017),
        "Base A": sat(0.44, 0.822, 2.7, 0.018),
        "Base B": sat(0.42, 0.760, 2.4, 0.020),
    }

    mini_hists = [
        ("Spatial err.", np.clip(rng.gamma(2.2, 0.07, 400), 0, 0.6), np.clip(rng.gamma(3.4, 0.085, 400), 0, 0.6)),
        ("Calib. gap", np.clip(rng.gamma(2.0, 0.05, 400), 0, 0.5), np.clip(rng.gamma(3.2, 0.07, 400), 0, 0.5)),
        ("Batch drift", np.clip(rng.gamma(2.1, 0.06, 400), 0, 0.55), np.clip(rng.gamma(3.3, 0.08, 400), 0, 0.55)),
    ]

    return {
        "umap": (umap_x, umap_y, umap_lbl),
        "reg": (reg_x, reg_y),
        "flow": (flow_left, flow_right, flow_mat),
        "bubble": (pathways, flow_right, bubble_pct, bubble_expr),
        "violin": (cond_names, cond_vals),
        "scores": (score_methods, score_cols, score_mat),
        "cohort": (n_resp, n_non, pat_score, pat_stage, hm_rows, hm_masked, det_resp, det_non, corrs),
        "curves": (x_curve, curves),
        "mini_hists": mini_hists,
    }


def draw_ribbon(ax: plt.Axes, x0, x1, y0a, y0b, y1a, y1b, color, alpha=0.45):
    xm = 0.5 * (x0 + x1)
    verts = [
        (x0, y0a), (xm, y0a), (xm, y1a), (x1, y1a),
        (x1, y1b), (xm, y1b), (xm, y0b), (x0, y0b), (x0, y0a),
    ]
    codes = [
        MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CLOSEPOLY,
    ]
    ax.add_patch(PathPatch(MplPath(verts, codes), fc=color, ec="none", alpha=alpha))


def render_iter3_plate(data: dict, out_png: Path, out_pdf: Path):
    W, H = 198.0, 146.0
    fig = plt.figure(figsize=(W / 25.4, H / 25.4), dpi=300, facecolor="white")

    # =========================================================================
    # PANEL a: Manifold + Zoom Inset + Tactile Regression Inset (x=2..103, y=2..68)
    # =========================================================================
    panel_letter(fig, "a", 2.0, 2.0, W, H)
    umap_x, umap_y, umap_lbl = data["umap"]
    rng = np.random.default_rng(7)
    order = rng.permutation(len(umap_x))

    ax_a = mm_ax(fig, 10.5, 8.5, 49.0, 52.0, W, H)
    clean_ax(ax_a)
    # Soft background density cloud + crisp tactile foreground anchors (retaining dot quality!)
    for lbl, col in CLUSTER_COLORS.items():
        m = umap_lbl[order] == lbl
        pts_x, pts_y = umap_x[order][m], umap_y[order][m]
        ax_a.scatter(pts_x, pts_y, s=1.4, c=col, alpha=0.42, linewidths=0, rasterized=True)
        # Tactile crisp foreground subset with delicate dark-tinted rim
        sub = np.arange(0, len(pts_x), 18)
        ax_a.scatter(pts_x[sub], pts_y[sub], s=6.8, c=col, alpha=0.92, edgecolors="#1F2937", linewidths=0.28, rasterized=True)

    ax_a.set_xlim(-5.1, 4.7)
    ax_a.set_ylim(-4.1, 3.8)
    ax_a.set_xlabel("UMAP 1", labelpad=1.2)
    ax_a.set_ylabel("UMAP 2", labelpad=1.2)
    ax_a.set_title("Immune manifold (n = 12,800)", loc="left", pad=3.0)
    ax_a.set_xticks([-4, -2, 0, 2, 4])
    ax_a.set_yticks([-4, -2, 0, 2])
    for name, (lx, ly, ha) in {
        "Naive T": (-4.85, -3.05, "left"),
        "NK cell": (-4.80, 3.15, "left"),
        "Myeloid": (4.55, -2.65, "right"),
        "B / Plasma": (0.40, -3.85, "center"),
    }.items():
        ax_a.text(lx, ly, name, fontsize=5.4, color="#111111", ha=ha, va="center")

    zx0, zx1, zy0, zy1 = -1.45, 2.55, -0.35, 3.25
    ax_a.add_patch(Rectangle((zx0, zy0), zx1 - zx0, zy1 - zy0, fill=False, ec="#111111", lw=0.6, zorder=10))

    # Zoom inset (upper right of Panel a)
    ax_az = mm_ax(fig, 65.5, 8.5, 35.0, 28.5, W, H)
    clean_ax(ax_az, box=True)
    in_z = (umap_x >= zx0) & (umap_x <= zx1) & (umap_y >= zy0) & (umap_y <= zy1)
    for lbl in ["Naive T", "NK cell", "Myeloid", "B / Plasma"]:
        m = in_z & (umap_lbl == lbl)
        if m.any():
            ax_az.scatter(umap_x[m], umap_y[m], s=1.8, c="#DCE1E8", alpha=0.6, linewidths=0, rasterized=True)
    for lbl in ["Effector T", "Exhausted T"]:
        m = in_z & (umap_lbl == lbl)
        px, py = umap_x[m], umap_y[m]
        ax_az.scatter(px, py, s=2.2, c=CLUSTER_COLORS[lbl], alpha=0.45, linewidths=0, rasterized=True)
        sub = np.arange(0, len(px), 16)
        ax_az.scatter(px[sub], py[sub], s=9.5, c=CLUSTER_COLORS[lbl], alpha=0.95, edgecolors="#1F2937", linewidths=0.32, rasterized=True)
        kde = gaussian_kde(np.vstack([px, py]))
        gx, gy = np.meshgrid(np.linspace(zx0, zx1, 50), np.linspace(zy0, zy1, 50))
        zz = kde(np.vstack([gx.ravel(), gy.ravel()])).reshape(gx.shape)
        lv = np.quantile(zz[zz > zz.max() * 0.18], [0.6, 0.88])
        ax_az.contour(gx, gy, zz, levels=lv, colors=["#1D356B" if lbl == "Effector T" else "#5B4B9A"], linewidths=0.5, alpha=0.85)

    halo = dict(facecolor="white", alpha=0.88, edgecolor="none", pad=0.9)
    ax_az.annotate(
        "", xy=(1.50, 2.08), xytext=(-0.38, 0.58),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.85, connectionstyle="arc3,rad=-0.16", mutation_scale=7),
        zorder=12,
    )
    ax_az.text(-1.32, 3.12, "Exhausted T", fontsize=5.3, color="#5B4B9A", fontweight="bold", ha="left", va="top", bbox=halo, zorder=14)
    ax_az.text(2.42, -0.22, "Effector T", fontsize=5.3, color="#1D356B", fontweight="bold", ha="right", va="bottom", bbox=halo, zorder=14)
    ax_az.text(0.28, 1.56, "Activation", fontsize=5.0, color="#111111", rotation=32, ha="center", va="center", bbox=halo, zorder=14)
    ax_az.set_xlim(zx0, zx1)
    ax_az.set_ylim(zy0, zy1)
    ax_az.set_xticks([])
    ax_az.set_yticks([])
    ax_az.set_title("Transition zoom", loc="left", pad=2.2, fontsize=6.2)

    for p_a, p_b in [((zx1, zy1), (zx0, zy1)), ((zx1, zy0), (zx0, zy0))]:
        fig.add_artist(ConnectionPatch(xyA=p_a, coordsA=ax_a.transData, xyB=p_b, coordsB=ax_az.transData, color="#111111", lw=0.5, zorder=15))

    # Tactile Regression Sub-panel directly beneath zoom inset (inspired by Nature Plate a)
    reg_x, reg_y = data["reg"]
    ax_ar = mm_ax(fig, 70.5, 42.5, 30.0, 18.0, W, H)
    clean_ax(ax_ar)
    coef = np.polyfit(reg_x, reg_y, 1)
    xr = np.linspace(-2.4, 2.4, 50)
    yr = coef[0] * xr + coef[1]
    ax_ar.fill_between(xr, yr - 0.38, yr + 0.38, color="#8C78C4", alpha=0.18, lw=0)
    ax_ar.plot(xr, yr, color="#5B4B9A", lw=1.0)
    ax_ar.scatter(reg_x, reg_y, s=11.0, c="#8C78C4", alpha=0.92, edgecolors="#1F2937", linewidths=0.35, zorder=5)
    r_val = np.corrcoef(reg_x, reg_y)[0, 1]
    ax_ar.text(-2.25, 2.25, f"r = {r_val:.2f}", fontsize=5.2, color="#111111", ha="left", va="top")
    ax_ar.set_xlim(-2.5, 2.5)
    ax_ar.set_ylim(-2.4, 2.5)
    ax_ar.set_xticks([-2, 0, 2])
    ax_ar.set_yticks([-2, 0, 2])
    ax_ar.set_xlabel("Cytotoxic score", fontsize=5.4, labelpad=1.0)
    ax_ar.set_ylabel("IFN signal", fontsize=5.4, labelpad=1.0)
    ax_ar.tick_params(labelsize=4.9, length=1.6)

    # =========================================================================
    # PANEL b: NON-SCATTER! Alluvial Niche Flow + Tactile Bubble Matrix (x=106..196, y=2..34)
    # =========================================================================
    panel_letter(fig, "b", 105.0, 2.0, W, H)
    flow_left, flow_right, flow_mat = data["flow"]
    left_cols = ["#3965BB", "#7AA6CC", "#DF8EA0", "#B8C2CC"]
    right_cols = ["#3965BB", "#8C78C4", "#63A996", "#E8B968"]

    ax_bf = mm_ax(fig, 114.5, 8.2, 30.0, 24.5, W, H)
    ax_bf.axis("off")
    ax_bf.set_title("Niche-to-state flow", loc="left", pad=2.5, fontsize=6.2)
    row_sums = flow_mat.sum(axis=1)
    col_sums = flow_mat.sum(axis=0)
    gap = 0.05
    # Normalize heights to [0, 1]
    def stack_bounds(vals):
        tot = vals.sum()
        avail = 1.0 - gap * (len(vals) - 1)
        out = []
        y = 1.0
        for v in vals:
            h_v = (v / tot) * avail
            out.append((y - h_v, y))
            y = y - h_v - gap
        return out

    lb = stack_bounds(row_sums)
    rb = stack_bounds(col_sums)
    l_cur = [b[1] for b in lb]
    r_cur = [b[1] for b in rb]
    for i in range(len(flow_left)):
        for j in range(len(flow_right)):
            v = flow_mat[i, j]
            lh = (v / row_sums[i]) * (lb[i][1] - lb[i][0])
            rh = (v / col_sums[j]) * (rb[j][1] - rb[j][0])
            draw_ribbon(ax_bf, 0.08, 0.92, l_cur[i] - lh, l_cur[i], r_cur[j] - rh, r_cur[j], left_cols[i], alpha=0.38)
            l_cur[i] -= lh
            r_cur[j] -= rh

    for i, (y0, y1) in enumerate(lb):
        ax_bf.add_patch(Rectangle((0.0, y0), 0.08, y1 - y0, fc=left_cols[i], ec="#111111", lw=0.35))
        ax_bf.text(-0.04, 0.5 * (y0 + y1), flow_left[i], fontsize=5.1, ha="right", va="center")
    for j, (y0, y1) in enumerate(rb):
        ax_bf.add_patch(Rectangle((0.92, y0), 0.08, y1 - y0, fc=right_cols[j], ec="#111111", lw=0.35))
        ax_bf.text(1.04, 0.5 * (y0 + y1), flow_right[j], fontsize=5.1, ha="left", va="center")
    ax_bf.set_xlim(-0.34, 1.38)
    ax_bf.set_ylim(-0.02, 1.02)

    # Right half of Panel b: Tactile Signaling Bubble Matrix (size = % active, color = intensity, crisp rims)
    pathways, b_states, b_pct, b_expr = data["bubble"]
    ax_bb = mm_ax(fig, 161.5, 8.2, 27.5, 22.0, W, H)
    clean_ax(ax_bb, box=True)
    for sp in ax_bb.spines.values():
        sp.set_linewidth(0.45)
        sp.set_color("#94A3B8")
    for i in range(len(pathways)):
        for j in range(len(b_states)):
            ax_bb.scatter(
                [j], [i],
                s=14.0 + 62.0 * b_pct[i, j],
                c=[b_expr[i, j]], cmap=CMAP_BLUE, vmin=0.05, vmax=1.0,
                edgecolors="#1F2937", linewidths=0.42, zorder=5,
            )
    ax_bb.set_xlim(-0.55, len(b_states) - 0.45)
    ax_bb.set_ylim(len(pathways) - 0.45, -0.55)
    ax_bb.set_xticks(range(len(b_states)))
    ax_bb.set_xticklabels(["Eff.", "Exh.", "NK", "Mye."], fontsize=5.0)
    ax_bb.set_yticks(range(len(pathways)))
    ax_bb.set_yticklabels(pathways, fontsize=5.0)
    ax_bb.tick_params(length=1.5, pad=1.2)
    ax_bb.set_title("Pathway dot matrix", loc="left", pad=2.5, fontsize=6.2)

    # Mini colorbar right of bubble matrix
    cax_bb = mm_ax(fig, 190.5, 10.5, 2.2, 17.5, W, H)
    sm_bb = mpl.cm.ScalarMappable(norm=mpl.colors.Normalize(0.05, 1.0), cmap=CMAP_BLUE)
    cb_bb = fig.colorbar(sm_bb, cax=cax_bb)
    cb_bb.outline.set_linewidth(0.4)
    cb_bb.set_ticks([0.2, 0.9])
    cb_bb.ax.tick_params(labelsize=4.8, length=1.4, pad=1.0)

    # =========================================================================
    # PANEL c & d: Violins (c) + Numeric Score Matrix (d) (x=106..196, y=36..68)
    # =========================================================================
    panel_letter(fig, "c", 105.0, 35.5, W, H)
    cond_names, cond_vals = data["violin"]
    cond_cols = ["#B8C2CC", "#7AA6CC", "#63A996", "#3965BB"]
    ax_c = mm_ax(fig, 113.5, 41.0, 35.5, 21.5, W, H)
    clean_ax(ax_c)
    yg = np.linspace(0.05, 1.0, 100)
    rng_j = np.random.default_rng(19)
    for i, (vals, col) in enumerate(zip(cond_vals, cond_cols)):
        dens = gaussian_kde(vals)(yg)
        dens = dens / dens.max() * 0.34
        ax_c.fill_betweenx(yg, i + 0.03, i + 0.03 + dens, color=col, alpha=0.72, lw=0)
        jx = i - 0.14 + rng_j.uniform(-0.07, 0.07, len(vals))
        # Tactile crisp jitter dots with subtle edge
        ax_c.scatter(jx[::2], vals[::2], s=5.5, color=col, alpha=0.88, edgecolors="#1F2937", linewidths=0.22, rasterized=True)
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        ax_c.plot([i + 0.03, i + 0.03], [q1, q3], color="#111111", lw=1.4, solid_capstyle="round", zorder=6)
        ax_c.scatter([i + 0.03], [med], s=9, color="white", edgecolor="#111111", lw=0.6, zorder=7)
    ax_c.plot([0, 0, 3, 3], [0.95, 0.985, 0.985, 0.95], color="#111111", lw=0.5)
    ax_c.text(1.5, 1.00, "P < 0.001", fontsize=5.1, ha="center", va="bottom")
    ax_c.set_xlim(-0.48, 3.55)
    ax_c.set_ylim(0.05, 1.12)
    ax_c.set_xticks(range(4))
    ax_c.set_xticklabels(cond_names, fontsize=5.2)
    ax_c.set_yticks([0.2, 0.6, 1.0])
    ax_c.set_ylabel("Activation", fontsize=5.6, labelpad=1.0)
    ax_c.set_title("Dose-response shift", loc="left", pad=2.2, fontsize=6.2)

    panel_letter(fig, "d", 153.0, 35.5, W, H)
    s_methods, s_cols, s_mat = data["scores"]
    ax_d = mm_ax(fig, 163.5, 41.0, 30.5, 21.5, W, H)
    im_d = ax_d.imshow(s_mat, cmap=CMAP_TEAL, vmin=0.62, vmax=0.98, aspect="auto")
    for i in range(len(s_methods)):
        for j in range(len(s_cols)):
            v = s_mat[i, j]
            ax_d.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=5.2,
                      color="white" if v > 0.87 else "#111111", fontweight="bold" if i == 0 else "normal")
    ax_d.set_xticks(range(len(s_cols)))
    ax_d.set_xticklabels(s_cols, fontsize=5.1)
    ax_d.set_yticks(range(len(s_methods)))
    ax_d.set_yticklabels(s_methods, fontsize=5.2)
    ax_d.set_xticks(np.arange(-0.5, len(s_cols), 1), minor=True)
    ax_d.set_yticks(np.arange(-0.5, len(s_methods), 1), minor=True)
    ax_d.grid(which="minor", color="white", lw=0.9)
    ax_d.tick_params(which="minor", length=0)
    ax_d.tick_params(length=1.5, pad=1.2)
    for sp in ax_d.spines.values():
        sp.set_visible(False)
    ax_d.set_title("Benchmark scores", loc="left", pad=2.2, fontsize=6.2)

    # =========================================================================
    # PANEL e: Nature-grade Cohort Annotated Heatmap + Side Bars (x=2..126, y=69..144)
    # =========================================================================
    panel_letter(fig, "e", 2.0, 68.5, W, H)
    n_resp, n_non, pat_score, pat_stage, hm_rows, hm_masked, det_resp, det_non, corrs = data["cohort"]
    n_pat = n_resp + n_non

    # Group header bars
    ax_eg = mm_ax(fig, 22.0, 72.5, 67.0, 3.2, W, H)
    ax_eg.axis("off")
    w_r = n_resp / n_pat
    ax_eg.add_patch(Rectangle((0, 0), w_r - 0.01, 1, fc="#3965BB", ec="none"))
    ax_eg.add_patch(Rectangle((w_r + 0.01, 0), 1 - w_r - 0.01, 1, fc="#E9A0AA", ec="none"))
    ax_eg.text(w_r * 0.5, 0.5, f"Responder (n = {n_resp})", color="white", fontsize=5.3, fontweight="bold", ha="center", va="center")
    ax_eg.text(w_r + (1 - w_r) * 0.5, 0.5, f"Non-responder (n = {n_non})", color="#111111", fontsize=5.3, fontweight="bold", ha="center", va="center")
    ax_eg.set_xlim(0, 1)
    ax_eg.set_ylim(0, 1)

    # Top per-sample response bar strip
    ax_eb = mm_ax(fig, 22.0, 76.5, 67.0, 7.5, W, H)
    clean_ax(ax_eb)
    bcols = ["#3965BB"] * n_resp + ["#E9A0AA"] * n_non
    ax_eb.bar(np.arange(n_pat), pat_score, width=0.78, color=bcols, lw=0)
    ax_eb.set_xlim(-0.6, n_pat - 0.4)
    ax_eb.set_ylim(0, 1.05)
    ax_eb.set_xticks([])
    ax_eb.set_yticks([0.0, 1.0])
    ax_eb.set_ylabel("Score", fontsize=5.0, labelpad=1.2)
    ax_eb.tick_params(labelsize=4.8, length=1.4)

    # Covariate stage strip
    ax_es = mm_ax(fig, 22.0, 84.8, 67.0, 2.3, W, H)
    stage_cols = np.array([[0.48, 0.65, 0.80], [0.85, 0.72, 0.48]])[pat_stage]
    ax_es.imshow(stage_cols[None, :, :], aspect="auto")
    ax_es.set_xticks([])
    ax_es.set_yticks([0])
    ax_es.set_yticklabels(["Stage"], fontsize=4.9)
    ax_es.tick_params(length=0, pad=1.5)
    for sp in ax_es.spines.values():
        sp.set_visible(False)

    # Main cohort heatmap (purple - light gray - amber, missing = white)
    ax_eh = mm_ax(fig, 22.0, 88.0, 67.0, 47.0, W, H)
    cmap_hm = CMAP_DIV.copy()
    cmap_hm.set_bad(color="white")
    im_e = ax_eh.imshow(hm_masked, cmap=cmap_hm, norm=TwoSlopeNorm(vmin=-2.2, vcenter=0.0, vmax=2.2), aspect="auto", interpolation="nearest")
    ax_eh.axvline(n_resp - 0.5, color="white", lw=1.6)
    ax_eh.set_yticks(range(len(hm_rows)))
    ax_eh.set_yticklabels(hm_rows, fontsize=5.3)
    ax_eh.set_xticks([])
    ax_eh.set_xlabel("Patients ordered by response score within group", fontsize=5.4, labelpad=3.0)
    ax_eh.set_yticks(np.arange(-0.5, len(hm_rows), 1), minor=True)
    ax_eh.grid(which="minor", axis="y", color="white", lw=0.65)
    ax_eh.tick_params(which="minor", length=0)
    ax_eh.tick_params(length=1.6, pad=1.5)
    for sp in ax_eh.spines.values():
        sp.set_linewidth(0.45)

    # Compact horizontal colorbar above right side bars
    cax_e = mm_ax(fig, 93.0, 74.0, 28.0, 2.4, W, H)
    cb_e = fig.colorbar(im_e, cax=cax_e, orientation="horizontal")
    cb_e.outline.set_linewidth(0.4)
    cb_e.set_ticks([-2, 0, 2])
    cb_e.ax.tick_params(labelsize=4.8, length=1.4, pad=1.0)
    cax_e.set_title("Within-pathway z-score", fontsize=5.1, pad=2.0)

    # Side bar 1: Detected % (Responder blue vs Non-responder pink)
    ax_ed = mm_ax(fig, 92.5, 88.0, 15.5, 47.0, W, H)
    clean_ax(ax_ed)
    y_pos = np.arange(len(hm_rows))
    ax_ed.barh(y_pos - 0.17, det_resp * 100, height=0.32, color="#3965BB", lw=0)
    ax_ed.barh(y_pos + 0.17, det_non * 100, height=0.32, color="#E9A0AA", lw=0)
    ax_ed.set_ylim(len(hm_rows) - 0.5, -0.5)
    ax_ed.set_xlim(0, 105)
    ax_ed.set_yticks([])
    ax_ed.set_xticks([0, 50, 100])
    ax_ed.set_xlabel("Active (%)", fontsize=5.1, labelpad=2.0)
    ax_ed.tick_params(labelsize=4.8, length=1.4)

    # Side bar 2: Diverging correlation bars
    ax_ec = mm_ax(fig, 111.5, 88.0, 14.5, 47.0, W, H)
    clean_ax(ax_ec)
    c_cols = ["#6B4E9B" if c >= 0 else "#A89BB8" for c in corrs]
    ax_ec.barh(y_pos, corrs, height=0.62, color=c_cols, lw=0)
    ax_ec.axvline(0.0, color="#111111", lw=0.45)
    ax_ec.set_ylim(len(hm_rows) - 0.5, -0.5)
    ax_ec.set_xlim(-0.36, 0.36)
    ax_ec.set_yticks([])
    ax_ec.set_xticks([-0.3, 0, 0.3])
    ax_ec.set_xlabel("Corr. (r)", fontsize=5.1, labelpad=2.0)
    ax_ec.tick_params(labelsize=4.8, length=1.4)

    # =========================================================================
    # PANEL f: Two-tier Zoomed Scaling Curve + 1x3 Mini Histograms (x=130..196, y=69..144)
    # =========================================================================
    panel_letter(fig, "f", 129.5, 68.5, W, H)
    x_c, curves = data["curves"]
    mu_ours, sd_ours = curves["Ours"]
    mu_ref, sd_ref = curves["Ref-Net"]

    # Top overview mini-curve
    ax_f0 = mm_ax(fig, 138.0, 73.5, 45.0, 10.2, W, H)
    clean_ax(ax_f0)
    for name, (mu, sd) in curves.items():
        ax_f0.plot(x_c, mu, color=METHOD_COLORS[name], lw=0.9 if name == "Ours" else 0.7)
    bx0, bx1, by0, by1 = 55, 100, 0.78, 0.97
    ax_f0.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ec="#111111", lw=0.55, zorder=10))
    ax_f0.set_xlim(0, 102)
    ax_f0.set_ylim(0.40, 1.00)
    ax_f0.set_xticks([0, 50])
    ax_f0.set_yticks([0.4, 1.0])
    ax_f0.tick_params(labelsize=4.6, length=1.4, pad=1.0)
    ax_f0.set_title("Scaling overview → high-budget zoom", loc="left", pad=2.0, fontsize=6.0)

    # Expanded zoom curve below with exact computed gain arrow
    ax_fz = mm_ax(fig, 138.0, 88.5, 45.0, 24.5, W, H)
    clean_ax(ax_fz, box=True)
    mz = (x_c >= bx0) & (x_c <= bx1)
    ax_fz.fill_between(x_c[mz], mu_ref[mz], mu_ours[mz], color="#3965BB", alpha=0.14, lw=0)
    for name, (mu, sd) in curves.items():
        col = METHOD_COLORS[name]
        lw = 1.3 if name == "Ours" else (1.05 if name == "Ref-Net" else 0.85)
        ax_fz.fill_between(x_c[mz], mu[mz] - sd[mz], mu[mz] + sd[mz], color=col, alpha=0.12, lw=0)
        ax_fz.plot(x_c[mz], mu[mz], color=col, lw=lw)

    # Exact vertical gain arrow at x = 80
    idx80 = int(np.argmin(np.abs(x_c - 80.0)))
    gap_pts = (mu_ours[idx80] - mu_ref[idx80]) * 100.0
    ax_fz.annotate(
        "", xy=(x_c[idx80], mu_ours[idx80]), xytext=(x_c[idx80], mu_ref[idx80]),
        arrowprops=dict(arrowstyle="<->", color="#111111", lw=0.7, mutation_scale=6),
        zorder=10,
    )
    ax_fz.text(x_c[idx80] + 1.8, 0.5 * (mu_ours[idx80] + mu_ref[idx80]), f"+{gap_pts:.1f}%", fontsize=5.3, fontweight="bold", color="#1D356B", va="center", ha="left")

    # Direct right-edge labels (completely inside canvas)
    for name, dy, col, fw in [
        ("Ours", 0.004, "#1D356B", "bold"),
        ("Ref-Net", 0.000, "#B34B5A", "normal"),
        ("Base A", -0.002, "#3C7D6B", "normal"),
    ]:
        ax_fz.text(101.2, curves[name][0][-1] + dy, name, fontsize=5.1, color=col, fontweight=fw, va="center", ha="left", clip_on=False)

    ax_fz.set_xlim(bx0, bx1)
    ax_fz.set_ylim(by0, by1)
    ax_fz.set_xticks([60, 80, 100])
    ax_fz.set_yticks([0.80, 0.88, 0.96])
    ax_fz.set_xlabel("Training budget (%)", fontsize=5.2, labelpad=1.0)
    ax_fz.set_ylabel("Macro F1", fontsize=5.2, labelpad=1.0)
    ax_fz.tick_params(labelsize=4.8, length=1.5)

    for pa, pb in [((bx0, by0), (bx0, by1)), ((bx1, by0), (bx1, by1))]:
        fig.add_artist(ConnectionPatch(xyA=pa, coordsA=ax_f0.transData, xyB=pb, coordsB=ax_fz.transData, color="#111111", lw=0.45, zorder=15))

    # Bottom 1x3 mini overlapping histograms (inspired by Nature Plate k bottom row)
    mini_hists = data["mini_hists"]
    for idx, (mtitle, v_ours, v_ref) in enumerate(mini_hists):
        mx = 136.5 + idx * 20.5
        ax_m = mm_ax(fig, mx, 122.0, 17.5, 16.0, W, H)
        clean_ax(ax_m)
        bins = np.linspace(0, max(v_ref.max(), 0.45), 14)
        ax_m.hist(v_ref, bins=bins, density=True, color="#E9A0AA", alpha=0.52, histtype="stepfilled", ec="#C9606F", lw=0.5)
        ax_m.hist(v_ours, bins=bins, density=True, color="#3965BB", alpha=0.52, histtype="stepfilled", ec="#1D356B", lw=0.5)
        ax_m.axvline(np.median(v_ours), color="#1D356B", ls="--", lw=0.6)
        ax_m.axvline(np.median(v_ref), color="#C9606F", ls="--", lw=0.6)
        ax_m.set_title(mtitle, fontsize=5.1, pad=1.8)
        ax_m.set_yticks([])
        ax_m.set_xticks([0, round(float(bins[-1]) * 0.5, 1)])
        ax_m.tick_params(labelsize=4.6, length=1.3, pad=1.0)
        if idx == 0:
            ax_m.set_ylabel("Density", fontsize=4.9, labelpad=1.0)

    fig.savefig(out_png, dpi=300, facecolor="white")
    fig.savefig(out_pdf, facecolor="white")
    plt.close(fig)


def render_hero_evolution(data: dict, iter3_png: Path, out_hero: Path):
    """Render 3-stage Hero banner without confusing abbreviations:
    Prompt-only -> Iteration 1 (Reference-guided) -> Iteration 3 (Taste-Evolved).
    """
    W, H = 232.0, 96.0
    fig = plt.figure(figsize=(W / 25.4, H / 25.4), dpi=300, facecolor="white")

    stages = [
        (3.5, 56.0, "01", "Prompt-only (Baseline)", "No references, no taste memory", "#B55D66", "#1F2937"),
        (64.5, 56.0, "02", "Iteration 1 · Reference-guided", "First retrieval, single-panel draft", "#B08234", "#1F2937"),
        (125.5, 103.0, "03", "Iteration 3 · Taste-Evolved", "After 3 rounds of preferences & Living Style Guide", "#2F5AA8", "#1D356B"),
    ]
    for sx, sw, num, title, sub, accent, title_col in stages:
        ax_h = mm_ax(fig, sx, 2.2, sw, 10.6, W, H)
        ax_h.axis("off")
        ax_h.set_xlim(0, sw)
        ax_h.set_ylim(0, 10.6)
        # Clean editorial top accent rule + subtle bottom hairline (zero clunky boxes)
        ax_h.add_patch(Rectangle((0.0, 9.85), sw, 0.72, fc=accent, ec="none"))
        ax_h.plot([0.0, sw], [0.25, 0.25], color="#E5E7EB", lw=0.6)
        ax_h.text(0.4, 6.65, f"{num}", fontsize=6.2, fontweight="bold", color=accent, va="center", ha="left")
        ax_h.text(5.2, 6.65, title, fontsize=7.0, fontweight="bold", color=title_col, va="center", ha="left")
        ax_h.text(5.2, 2.75, sub, fontsize=5.5, color="#4B5563", va="center", ha="left")

    for ax_pos in [60.6, 121.6]:
        fig.text(ax_pos / W, 1.0 - 46.0 / H, "→", fontsize=14, fontweight="bold", color="#3965BB", ha="center", va="center")

    umap_x, umap_y, umap_lbl = data["umap"]
    rng = np.random.default_rng(101)

    # Stage 0: Prompt-only (tactile outlined dots, but harsh default colors, heavy grid & occluding boxed legend)
    idx0 = rng.choice(len(umap_x), 420, replace=False)
    default_cols = {
        "Naive T": "#1f77b4",
        "Effector T": "#ff7f0e",
        "Exhausted T": "#2ca02c",
        "NK cell": "#d62728",
        "Myeloid": "#9467bd",
        "B / Plasma": "#8c564b",
    }
    ax0 = mm_ax(fig, 11.0, 19.0, 45.5, 56.0, W, H)
    ax0.grid(True, color="#BBBBBB", lw=0.7)
    for lbl, col in default_cols.items():
        m = umap_lbl[idx0] == lbl
        ax0.scatter(umap_x[idx0][m], umap_y[idx0][m], s=14, c=col, edgecolors="black", lw=0.4, label=lbl)
    ax0.legend(loc="upper left", fontsize=4.9, frameon=True, edgecolor="black", facecolor="white")
    ax0.set_title("Cell Clusters UMAP Plot", fontsize=6.9, fontweight="bold")
    ax0.set_xlabel("umap_1", fontsize=5.9)
    ax0.set_ylabel("umap_2", fontsize=5.9)
    ax0.tick_params(labelsize=5.2)

    # Stage 1: Iteration 1 (retains refined tactile dot edge quality + clean publication palette, still single-panel)
    idx1 = rng.choice(len(umap_x), 750, replace=False)
    ax1 = mm_ax(fig, 72.0, 19.0, 45.5, 56.0, W, H)
    clean_ax(ax1)
    for lbl, col in CLUSTER_COLORS.items():
        m = umap_lbl[idx1] == lbl
        ax1.scatter(umap_x[idx1][m], umap_y[idx1][m], s=11.0, c=col, alpha=0.88, edgecolors="#1F2937", linewidths=0.32)
    ax1.set_xlim(-5.1, 4.7)
    ax1.set_ylim(-4.1, 3.8)
    ax1.set_title("Immune cell embedding", loc="left", fontsize=6.7)
    ax1.set_xlabel("UMAP 1", fontsize=5.9)
    ax1.set_ylabel("UMAP 2", fontsize=5.9)
    ax1.tick_params(labelsize=5.2)
    for lbl, (lx, ly) in [
        ("Naive T", (-3.1, -1.6)), ("Effector T", (-0.35, 0.55)), ("Exhausted T", (1.55, 2.25)),
        ("NK cell", (-2.05, 2.3)), ("Myeloid", (2.65, -1.25)), ("B / Plasma", (0.3, -2.85)),
    ]:
        ax1.text(lx, ly, lbl, fontsize=5.2, ha="center", va="center", color="#111111")

    # Stage 3: Embed the crisp 6-panel non-homogenous Iteration 3 plate
    ax3 = mm_ax(fig, 125.5, 14.5, 103.0, 69.0, W, H)
    ax3.imshow(Image.open(iter3_png))
    ax3.set_xticks([])
    ax3.set_yticks([])
    for s in ax3.spines.values():
        s.set_edgecolor("#CBD5E1")
        s.set_linewidth(0.6)

    def draw_bullets(ax_b, items, x_dot=0.022, x_txt=0.052):
        ax_b.axis("off")
        ax_b.set_xlim(0, 1)
        ax_b.set_ylim(0, 1)
        for idx, (dot_col, txt_col, fw, text) in enumerate(items):
            y = 0.72 if idx == 0 else 0.25
            ax_b.scatter([x_dot], [y], s=13, c=dot_col, linewidths=0)
            ax_b.text(x_txt, y, text, fontsize=5.4, color=txt_col, fontweight=fw, va="center", ha="left")

    draw_bullets(mm_ax(fig, 3.5, 84.5, 56.0, 9.0, W, H), [
        ("#C0392B", "#8C3B44", "normal", "Harsh default colors, heavy grid & box"),
        ("#C0392B", "#8C3B44", "normal", "Legend occludes points; flat single panel"),
    ])
    draw_bullets(mm_ax(fig, 64.5, 84.5, 56.0, 9.0, W, H), [
        ("#2D6A4F", "#2D6A4F", "normal", "Clean axes, soft palette & crisp dot rims"),
        ("#B7791F", "#8A6118", "normal", "Still single-panel; labels sit on points"),
    ])
    draw_bullets(mm_ax(fig, 125.5, 84.5, 103.0, 9.0, W, H), [
        ("#3965BB", "#1D356B", "bold", "6 distinct chart grammars (zero scatter repetition), 2 zoom insets & cohort heatmap"),
        ("#3965BB", "#1D356B", "normal", "Preserves crisp dot definition while enforcing anti-patterns from Living Style Guide"),
    ], x_dot=0.012, x_txt=0.028)

    fig.savefig(out_hero, dpi=300, facecolor="white")
    plt.close(fig)


def make_zoom_crops(png_path: Path, out_dir: Path):
    out_dir.mkdir(exist_ok=True)
    im = Image.open(png_path)
    w, h = im.size
    for name, box in {
        "q1_panel_a.png": (0, 0, int(w * 0.54), int(h * 0.49)),
        "q2_panel_bcd.png": (int(w * 0.51), 0, w, int(h * 0.49)),
        "q3_panel_e.png": (0, int(h * 0.46), int(w * 0.66), h),
        "q4_panel_f.png": (int(w * 0.64), int(h * 0.46), w, h),
    }.items():
        im.crop(box).save(out_dir / name)


def main():
    data = generate_synthetic_data(seed=42)
    plate_png = OUT_DIR / "showcase_iter3_nature_plate.png"
    plate_pdf = OUT_DIR / "showcase_iter3_nature_plate.pdf"
    hero_png = OUT_DIR / "showcase_evolution_hero.png"
    render_iter3_plate(data, plate_png, plate_pdf)
    render_hero_evolution(data, plate_png, hero_png)
    print("Generated:", plate_png, hero_png)


if __name__ == "__main__":
    main()
