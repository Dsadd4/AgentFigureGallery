"""Lightweight, taste-token-driven scientific plotting primitives for AgentFigureGallery.

Turns personal taste memory (`~/.agentfiguregallery/taste_tokens.json`) directly into
clean, millimeter-accurate publication panels with zero private dependencies:

  - FigureCanvas: millimeter grid canvas, crisp panel letters, zoom connectors,
    and panel-diversity validation to prevent adjacent chart repetition.
  - 7 reusable non-homogenous primitives matching the flagship showcase grammars:
      1. draw_manifold_zoom
      2. draw_alluvial_flow
      3. draw_dot_matrix
      4. draw_half_violin
      5. draw_score_matrix
      6. draw_cohort_heatmap
      7. draw_scaling_zoom (+ draw_mini_histograms)

Optional plotting stack (`numpy`, `scipy`, `matplotlib`) is imported lazily so the core
CLI and gallery server stay lightweight (Pillow-only).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from .evolution import _sanitize_taste_tokens, build_taste_tokens, load_taste_tokens, peek_taste_profile


def _require_plotting_stack():
    try:
        import numpy as np
        import matplotlib as mpl
        import matplotlib.pyplot as plt
        from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
        from matplotlib.patches import ConnectionPatch, PathPatch, Rectangle
        from matplotlib.path import Path as MplPath
        from scipy.stats import gaussian_kde
    except ImportError as exc:
        raise ImportError(
            "agentfiguregallery.plotkit requires numpy, scipy, and matplotlib. "
            'Install optional plotting dependencies with: pip install -e ".[plot]"'
        ) from exc
    return np, mpl, plt, LinearSegmentedColormap, TwoSlopeNorm, ConnectionPatch, PathPatch, Rectangle, MplPath, gaussian_kde


def apply_taste_rcparams(tokens: dict[str, Any] | None = None) -> dict[str, Any]:
    """Apply evolved typography, pure-black text, and crisp hairline settings to matplotlib."""
    _, mpl, _, _, _, _, _, _, _, _ = _require_plotting_stack()
    defaults = build_taste_tokens(peek_taste_profile(Path.cwd()))
    tok = _sanitize_taste_tokens(tokens, defaults) if tokens is not None else load_taste_tokens()
    typo = tok.get("typography", {})
    lines = tok.get("lines", {})
    ink = typo.get("text_color", "#111111")
    axis_lw = float(lines.get("axis_lw", 0.52))
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": typo.get("font_family", ["Arial", "Helvetica", "DejaVu Sans"]),
            "font.size": float(typo.get("base_pt", 6.2)),
            "axes.titlesize": float(typo.get("title_pt", 6.6)),
            "axes.labelsize": float(typo.get("label_pt", 6.0)),
            "xtick.labelsize": float(typo.get("tick_pt", 5.4)),
            "ytick.labelsize": float(typo.get("tick_pt", 5.4)),
            "legend.fontsize": float(typo.get("tick_pt", 5.4)),
            "text.color": ink,
            "axes.labelcolor": ink,
            "axes.edgecolor": ink,
            "xtick.color": ink,
            "ytick.color": ink,
            "axes.linewidth": axis_lw,
            "xtick.major.width": axis_lw,
            "ytick.major.width": axis_lw,
            "xtick.major.size": 2.0,
            "ytick.major.size": 2.0,
            "xtick.major.pad": 1.6,
            "ytick.major.pad": 1.6,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
        }
    )
    return tok


def clean_ax(ax, *, box: bool = False, tokens: dict[str, Any] | None = None):
    tok = tokens or {}
    ink = tok.get("typography", {}).get("text_color", "#111111")
    axis_lw = float(tok.get("lines", {}).get("axis_lw", 0.52))
    if not box:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    else:
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(axis_lw + 0.04)
            sp.set_color(ink)
    if not tok.get("lines", {}).get("show_grid", False):
        ax.grid(False)
    return ax


def validate_panel_diversity(
    panel_grammars: Sequence[str],
    *,
    tokens: dict[str, Any] | None = None,
) -> list[str]:
    """Check a planned panel sequence for adjacent or excessive chart-type repetition."""
    tok = tokens or load_taste_tokens()
    warnings: list[str] = []
    norm = [str(g).strip().lower() for g in panel_grammars if str(g).strip()]
    for i in range(1, len(norm)):
        if norm[i] == norm[i - 1]:
            warnings.append(
                f"Adjacent panels {i} and {i + 1} repeat the same chart grammar ({norm[i]!r}); "
                "switch one panel to a distinct grammar (e.g., alluvial_flow, dot_matrix, heatmap, violin, or scaling_zoom)."
            )
    counts: dict[str, int] = {}
    for g in norm:
        counts[g] = counts.get(g, 0) + 1
    strict = bool(tok.get("layout", {}).get("strict_panel_diversity", False))
    cap = 1 if strict else 2
    for g, cnt in counts.items():
        if cnt > cap:
            warnings.append(
                f"Chart grammar {g!r} appears {cnt} times (limit {cap}); diversify panels to avoid visual homogeneity."
            )
    return warnings


class FigureCanvas:
    """Millimeter-coordinate multi-panel canvas driven by taste_tokens.json."""

    def __init__(
        self,
        width_mm: float = 198.0,
        height_mm: float = 146.0,
        *,
        dpi: int | None = None,
        tokens: dict[str, Any] | None = None,
        profile_root: Path | None = None,
    ) -> None:
        _, _, plt, LinearSegmentedColormap, _, _, _, _, _, _ = _require_plotting_stack()
        self.tokens = apply_taste_rcparams(tokens or load_taste_tokens(profile_root))
        self.width_mm = float(width_mm)
        self.height_mm = float(height_mm)
        self.dpi = int(dpi or self.tokens.get("layout", {}).get("min_dpi", 300))
        self.fig = plt.figure(
            figsize=(self.width_mm / 25.4, self.height_mm / 25.4),
            dpi=self.dpi,
            facecolor="white",
        )
        pal = self.tokens["palette"]
        self.cmap_div = LinearSegmentedColormap.from_list("afg_div", pal["diverging"], N=256)
        self.cmap_blue = LinearSegmentedColormap.from_list("afg_blue", pal["sequential_blue"], N=256)
        self.cmap_teal = LinearSegmentedColormap.from_list("afg_teal", pal["sequential_teal"], N=256)
        self.panel_grammars: list[str] = []

    def ax(self, x_mm: float, y_mm: float, w_mm: float, h_mm: float, *, box: bool = False):
        """Create an Axes at top-left millimeter coordinates (x, y, width, height)."""
        axes = self.fig.add_axes(
            [
                x_mm / self.width_mm,
                1.0 - (y_mm + h_mm) / self.height_mm,
                w_mm / self.width_mm,
                h_mm / self.height_mm,
            ]
        )
        return clean_ax(axes, box=box, tokens=self.tokens)

    def letter(self, label: str, x_mm: float, y_mm: float) -> None:
        typo = self.tokens.get("typography", {})
        self.fig.text(
            x_mm / self.width_mm,
            1.0 - y_mm / self.height_mm,
            label,
            fontsize=float(typo.get("panel_letter_pt", 9.2)),
            fontweight="bold",
            color=typo.get("text_color", "#111111"),
            ha="left",
            va="top",
        )

    def connect_zoom(self, ax_src, ax_dst, corners: Sequence[tuple[tuple[float, float], tuple[float, float]]], *, lw: float = 0.48) -> None:
        _, _, _, _, _, ConnectionPatch, _, _, _, _ = _require_plotting_stack()
        ink = self.tokens.get("typography", {}).get("text_color", "#111111")
        for p_a, p_b in corners:
            self.fig.add_artist(
                ConnectionPatch(
                    xyA=p_a,
                    coordsA=ax_src.transData,
                    xyB=p_b,
                    coordsB=ax_dst.transData,
                    color=ink,
                    lw=lw,
                    zorder=15,
                )
            )

    def register_grammar(self, grammar: str) -> None:
        self.panel_grammars.append(grammar)

    def check_diversity(self) -> list[str]:
        return validate_panel_diversity(self.panel_grammars, tokens=self.tokens)

    def save(self, out_stem: str | Path, *, formats: Sequence[str] = ("png", "pdf")) -> dict[str, str]:
        _, _, plt, _, _, _, _, _, _, _ = _require_plotting_stack()
        stem = Path(out_stem)
        stem.parent.mkdir(parents=True, exist_ok=True)
        saved: dict[str, str] = {}
        for ext in formats:
            clean_ext = ext.lstrip(".").lower()
            target = stem.with_suffix(f".{clean_ext}")
            kwargs = {"facecolor": "white"}
            if clean_ext == "png":
                kwargs["dpi"] = self.dpi
            self.fig.savefig(target, **kwargs)
            saved[clean_ext] = str(target)
        plt.close(self.fig)
        return saved


# ---------------------------------------------------------------------------
# 7 Reusable Non-Homogenous Primitives (driven by FigureCanvas.tokens)
# ---------------------------------------------------------------------------


def draw_manifold_zoom(
    canvas: FigureCanvas,
    *,
    x,
    y,
    labels,
    overview_box: tuple[float, float, float, float],
    zoom_box: tuple[float, float, float, float],
    zoom_limits: tuple[float, float, float, float],
    focus_labels: Sequence[str],
    color_map: dict[str, str] | None = None,
    title: str = "Embedding manifold",
    zoom_title: str = "Zoom inset",
    xlabel: str = "UMAP 1",
    ylabel: str = "UMAP 2",
    direct_labels: dict[str, tuple[float, float, str]] | None = None,
    arrow: tuple[tuple[float, float], tuple[float, float], str] | None = None,
    zoom_label_pos: dict[str, tuple[float, float, str, str]] | None = None,
    subsample_step: int = 16,
):
    """Grammar 1: High-density manifold cloud + tactile outlined foreground anchors + zoom inset."""
    np, _, _, _, _, _, _, Rectangle, _, gaussian_kde = _require_plotting_stack()
    canvas.register_grammar("manifold_zoom")
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    labels = np.asarray(labels)
    unique_labels = list(dict.fromkeys(labels.tolist()))
    cat = canvas.tokens["palette"]["categorical"]
    cmap = color_map or {lbl: cat[i % len(cat)] for i, lbl in enumerate(unique_labels)}

    markers = canvas.tokens.get("markers", {})
    use_edge = bool(markers.get("tactile_dot_edges", True))
    edge_col = markers.get("dot_edge_color", "#1F2937")
    edge_lw = float(markers.get("dot_edge_lw", 0.30))

    ax_ov = canvas.ax(*overview_box)
    rng = np.random.default_rng(7)
    order = rng.permutation(len(x))
    for lbl in unique_labels:
        m = labels[order] == lbl
        px, py = x[order][m], y[order][m]
        ax_ov.scatter(px, py, s=1.4, c=cmap[lbl], alpha=0.42, linewidths=0, rasterized=True)
        if use_edge and len(px) > 0:
            step = max(1, subsample_step)
            ax_ov.scatter(
                px[::step], py[::step],
                s=6.8, c=cmap[lbl], alpha=0.92,
                edgecolors=edge_col, linewidths=edge_lw, rasterized=True,
            )

    ax_ov.set_xlabel(xlabel, labelpad=1.2)
    ax_ov.set_ylabel(ylabel, labelpad=1.2)
    ax_ov.set_title(title, loc="left", pad=3.0)
    if direct_labels:
        for lbl, (lx, ly, ha) in direct_labels.items():
            ax_ov.text(lx, ly, lbl, fontsize=5.4, color="#111111", ha=ha, va="center")

    zx0, zx1, zy0, zy1 = zoom_limits
    ax_ov.add_patch(Rectangle((zx0, zy0), zx1 - zx0, zy1 - zy0, fill=False, ec="#111111", lw=0.6, zorder=10))

    ax_z = canvas.ax(*zoom_box, box=True)
    in_z = (x >= zx0) & (x <= zx1) & (y >= zy0) & (y <= zy1)
    focus_set = set(focus_labels)
    for lbl in unique_labels:
        if lbl in focus_set:
            continue
        m = in_z & (labels == lbl)
        if m.any():
            ax_z.scatter(x[m], y[m], s=1.8, c="#DCE1E8", alpha=0.6, linewidths=0, rasterized=True)

    for lbl in focus_labels:
        m = in_z & (labels == lbl)
        if not m.any():
            continue
        px, py = x[m], y[m]
        ax_z.scatter(px, py, s=2.2, c=cmap[lbl], alpha=0.45, linewidths=0, rasterized=True)
        if use_edge:
            step = max(1, subsample_step)
            ax_z.scatter(
                px[::step], py[::step],
                s=9.2, c=cmap[lbl], alpha=0.95,
                edgecolors=edge_col, linewidths=edge_lw + 0.02, rasterized=True,
            )
        if len(px) >= 12 and float(np.std(px)) > 1e-9 and float(np.std(py)) > 1e-9:
            try:
                kde = gaussian_kde(np.vstack([px, py]))
                gx, gy = np.meshgrid(np.linspace(zx0, zx1, 48), np.linspace(zy0, zy1, 48))
                zz = kde(np.vstack([gx.ravel(), gy.ravel()])).reshape(gx.shape)
                pos_z = zz[zz > zz.max() * 0.18]
                if len(pos_z) > 4:
                    ax_z.contour(gx, gy, zz, levels=np.quantile(pos_z, [0.60, 0.88]), colors=[cmap[lbl]], linewidths=0.55, alpha=0.9)
            except (ValueError, np.linalg.LinAlgError):
                pass

    halo = dict(facecolor="white", alpha=0.88, edgecolor="none", pad=0.9)
    if arrow is not None:
        import math

        (x0, y0), (x1, y1), txt = arrow
        ax_z.annotate(
            "", xy=(x1, y1), xytext=(x0, y0),
            arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.85, connectionstyle="arc3,rad=-0.16", mutation_scale=7),
            zorder=12,
        )
        if txt:
            dx = (x1 - x0) / max(1e-9, zx1 - zx0)
            dy = (y1 - y0) / max(1e-9, zy1 - zy0)
            ang = math.degrees(math.atan2(dy, dx))
            if ang > 90:
                ang -= 180
            elif ang < -90:
                ang += 180
            # Offset slightly perpendicular to arrow direction so text never crosses shaft
            norm = max(1e-9, math.hypot(dx, dy))
            nx, ny = -dy / norm, dx / norm
            tx = 0.5 * (x0 + x1) + nx * 0.08 * (zx1 - zx0)
            ty = 0.5 * (y0 + y1) + ny * 0.08 * (zy1 - zy0)
            ax_z.text(tx, ty, txt, fontsize=5.0, color="#111111", rotation=ang, ha="center", va="center", bbox=halo, zorder=14)
    if zoom_label_pos:
        for lbl, (lx, ly, ha, va) in zoom_label_pos.items():
            ax_z.text(lx, ly, lbl, fontsize=5.3, color=cmap.get(lbl, "#111111"), fontweight="bold", ha=ha, va=va, bbox=halo, zorder=14)

    ax_z.set_xlim(zx0, zx1)
    ax_z.set_ylim(zy0, zy1)
    ax_z.set_xticks([])
    ax_z.set_yticks([])
    ax_z.set_title(zoom_title, loc="left", pad=2.2, fontsize=6.2)
    canvas.connect_zoom(ax_ov, ax_z, [((zx1, zy1), (zx0, zy1)), ((zx1, zy0), (zx0, zy0))])
    return ax_ov, ax_z


def draw_regression_inset(
    canvas: FigureCanvas,
    *,
    box: tuple[float, float, float, float],
    x,
    y,
    xlabel: str,
    ylabel: str,
    color: str | None = None,
):
    """Compact tactile scatter + linear fit + confidence band."""
    np, _, _, _, _, _, _, _, _, _ = _require_plotting_stack()
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    cat = canvas.tokens["palette"]["categorical"]
    col = color or cat[2 % len(cat)]
    markers = canvas.tokens.get("markers", {})
    edge_col = markers.get("dot_edge_color", "#1F2937")
    edge_lw = float(markers.get("dot_edge_lw", 0.30)) if markers.get("tactile_dot_edges", True) else 0.0

    ax = canvas.ax(*box)
    if len(x) == 0 or len(y) == 0:
        ax.set_xlabel(xlabel, fontsize=5.4, labelpad=1.0)
        ax.set_ylabel(ylabel, fontsize=5.4, labelpad=1.0)
        return ax
    if len(x) >= 2 and float(np.std(x)) > 1e-9:
        coef = np.polyfit(x, y, 1)
        xr = np.linspace(float(x.min()), float(x.max()), 50)
        yr = coef[0] * xr + coef[1]
        resid_sd = float(np.std(y - (coef[0] * x + coef[1]))) * 0.75
        ax.fill_between(xr, yr - resid_sd, yr + resid_sd, color=col, alpha=0.18, lw=0)
        ax.plot(xr, yr, color="#374151", lw=0.95)
        r_val = float(np.corrcoef(x, y)[0, 1]) if float(np.std(y)) > 1e-9 else 0.0
        ax.text(0.05, 0.94, f"r = {r_val:.2f}", transform=ax.transAxes, fontsize=5.2, color="#111111", ha="left", va="top")
    ax.scatter(x, y, s=11.0, c=col, alpha=0.92, edgecolors=edge_col, linewidths=edge_lw, zorder=5)
    ax.set_xlabel(xlabel, fontsize=5.4, labelpad=1.0)
    ax.set_ylabel(ylabel, fontsize=5.4, labelpad=1.0)
    ax.tick_params(labelsize=4.9, length=1.6)
    return ax


def draw_alluvial_flow(
    canvas: FigureCanvas,
    *,
    box: tuple[float, float, float, float],
    left_labels: Sequence[str],
    right_labels: Sequence[str],
    flow_matrix,
    left_colors: Sequence[str] | None = None,
    right_colors: Sequence[str] | None = None,
    title: str = "State flow",
):
    """Grammar 2: Smooth cubic-Bezier alluvial / Sankey flow diagram."""
    np, _, _, _, _, _, PathPatch, Rectangle, MplPath, _ = _require_plotting_stack()
    canvas.register_grammar("alluvial_flow")
    mat = np.asarray(flow_matrix, dtype=float)
    cat = canvas.tokens["palette"]["categorical"]
    lcols = list(left_colors or [cat[i % len(cat)] for i in range(len(left_labels))])
    rcols = list(right_colors or [cat[(i + 1) % len(cat)] for i in range(len(right_labels))])

    ax = canvas.ax(*box)
    ax.axis("off")
    ax.set_title(title, loc="left", pad=2.5, fontsize=6.2)
    if mat.ndim != 2 or mat.size == 0 or not left_labels or not right_labels:
        return ax

    row_sums = mat.sum(axis=1)
    col_sums = mat.sum(axis=0)
    gap = 0.05

    def _stack(vals):
        tot = max(1e-9, float(vals.sum()))
        avail = 1.0 - gap * max(0, len(vals) - 1)
        out = []
        y = 1.0
        for v in vals:
            h = (float(v) / tot) * avail
            out.append((y - h, y))
            y = y - h - gap
        return out

    lb = _stack(row_sums)
    rb = _stack(col_sums)
    l_cur = [b[1] for b in lb]
    r_cur = [b[1] for b in rb]
    for i in range(len(left_labels)):
        for j in range(len(right_labels)):
            v = float(mat[i, j])
            if v <= 0:
                continue
            lh = (v / max(1e-9, float(row_sums[i]))) * (lb[i][1] - lb[i][0])
            rh = (v / max(1e-9, float(col_sums[j]))) * (rb[j][1] - rb[j][0])
            xm = 0.5
            verts = [
                (0.08, l_cur[i] - lh), (xm, l_cur[i] - lh), (xm, r_cur[j] - rh), (0.92, r_cur[j] - rh),
                (0.92, r_cur[j]), (xm, r_cur[j]), (xm, l_cur[i]), (0.08, l_cur[i]), (0.08, l_cur[i] - lh),
            ]
            codes = [
                MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
                MplPath.LINETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CLOSEPOLY,
            ]
            ax.add_patch(PathPatch(MplPath(verts, codes), fc=lcols[i], ec="none", alpha=0.38))
            l_cur[i] -= lh
            r_cur[j] -= rh

    for i, (y0, y1) in enumerate(lb):
        ax.add_patch(Rectangle((0.0, y0), 0.08, y1 - y0, fc=lcols[i], ec="#111111", lw=0.35))
        ax.text(-0.04, 0.5 * (y0 + y1), left_labels[i], fontsize=5.1, ha="right", va="center")
    for j, (y0, y1) in enumerate(rb):
        ax.add_patch(Rectangle((0.92, y0), 0.08, y1 - y0, fc=rcols[j], ec="#111111", lw=0.35))
        ax.text(1.04, 0.5 * (y0 + y1), right_labels[j], fontsize=5.1, ha="left", va="center")
    ax.set_xlim(-0.36, 1.40)
    ax.set_ylim(-0.02, 1.02)
    return ax


def draw_dot_matrix(
    canvas: FigureCanvas,
    *,
    box: tuple[float, float, float, float],
    row_labels: Sequence[str],
    col_labels: Sequence[str],
    size_matrix,
    color_matrix,
    colorbar_box: tuple[float, float, float, float] | None = None,
    title: str = "Pathway dot matrix",
):
    """Grammar 3: Tactile bubble / dot matrix encoding proportion (size) + intensity (color)."""
    np, mpl, _, _, _, _, _, _, _, _ = _require_plotting_stack()
    canvas.register_grammar("dot_matrix")
    sm = np.asarray(size_matrix, dtype=float)
    cm = np.asarray(color_matrix, dtype=float)
    ax = canvas.ax(*box, box=True)
    if sm.size == 0 or cm.size == 0 or not row_labels or not col_labels:
        ax.set_title(title, loc="left", pad=2.5, fontsize=6.2)
        return ax
    smax = max(1e-9, float(sm.max()))
    cmin, cmax = float(cm.min()), float(cm.max())
    if cmax <= cmin:
        cmax = cmin + 1.0
    for sp in ax.spines.values():
        sp.set_linewidth(0.45)
        sp.set_color("#94A3B8")

    markers = canvas.tokens.get("markers", {})
    edge_col = markers.get("dot_edge_color", "#1F2937")
    edge_lw = float(markers.get("dot_edge_lw", 0.30)) + 0.12 if markers.get("tactile_dot_edges", True) else 0.0

    for i in range(len(row_labels)):
        for j in range(len(col_labels)):
            ax.scatter(
                [j], [i],
                s=14.0 + 62.0 * (float(sm[i, j]) / smax),
                c=[float(cm[i, j])],
                cmap=canvas.cmap_blue,
                vmin=cmin,
                vmax=cmax,
                edgecolors=edge_col,
                linewidths=edge_lw,
                zorder=5,
            )
    ax.set_xlim(-0.55, len(col_labels) - 0.45)
    ax.set_ylim(len(row_labels) - 0.45, -0.55)
    ax.set_xticks(range(len(col_labels)))
    ax.set_xticklabels(col_labels, fontsize=5.0)
    ax.set_yticks(range(len(row_labels)))
    ax.set_yticklabels(row_labels, fontsize=5.0)
    ax.tick_params(length=1.5, pad=1.2)
    ax.set_title(title, loc="left", pad=2.5, fontsize=6.2)

    if colorbar_box is not None:
        cax = canvas.ax(*colorbar_box, box=True)
        mappable = mpl.cm.ScalarMappable(norm=mpl.colors.Normalize(cmin, cmax), cmap=canvas.cmap_blue)
        cb = canvas.fig.colorbar(mappable, cax=cax)
        cb.outline.set_linewidth(0.4)
        cb.set_ticks([round(cmin, 1), round(cmax, 1)])
        cb.ax.tick_params(labelsize=4.8, length=1.4, pad=1.0)
    return ax


def draw_half_violin(
    canvas: FigureCanvas,
    *,
    box: tuple[float, float, float, float],
    group_labels: Sequence[str],
    group_values: Sequence[Sequence[float]],
    colors: Sequence[str] | None = None,
    ylabel: str = "Score",
    title: str = "Distribution shift",
    pvalue_label: str = "",
):
    """Grammar 4: Half-violin + tactile outlined jitter points + quartile bar + median dot."""
    np, _, _, _, _, _, _, _, _, gaussian_kde = _require_plotting_stack()
    canvas.register_grammar("half_violin")
    cat = canvas.tokens["palette"]["categorical"]
    cols = list(colors or ["#B8C2CC", cat[0], cat[3 % len(cat)], cat[1 % len(cat)]])
    arrays = [np.asarray(v, dtype=float) for v in group_values]
    non_empty = [a for a in arrays if a.size > 0]
    ax = canvas.ax(*box)
    if not non_empty:
        ax.set_ylabel(ylabel, fontsize=5.6, labelpad=1.0)
        ax.set_title(title, loc="left", pad=2.2, fontsize=6.2)
        return ax
    ymin = min(float(a.min()) for a in non_empty)
    ymax = max(float(a.max()) for a in non_empty)
    span = max(1e-6, ymax - ymin)
    yg = np.linspace(ymin - 0.05 * span, ymax + 0.05 * span, 100)

    markers = canvas.tokens.get("markers", {})
    edge_col = markers.get("dot_edge_color", "#1F2937")
    edge_lw = float(markers.get("dot_edge_lw", 0.30)) - 0.06 if markers.get("tactile_dot_edges", True) else 0.0

    rng_j = np.random.default_rng(19)
    for i, vals in enumerate(arrays):
        if vals.size == 0:
            continue
        col = cols[i % len(cols)]
        if vals.size >= 2 and float(np.std(vals)) > 1e-9:
            try:
                dens = gaussian_kde(vals)(yg)
                dens = dens / max(1e-9, float(dens.max())) * 0.34
                ax.fill_betweenx(yg, i + 0.03, i + 0.03 + dens, color=col, alpha=0.72, lw=0)
            except (ValueError, np.linalg.LinAlgError):
                pass
        jx = i - 0.14 + rng_j.uniform(-0.07, 0.07, len(vals))
        step = max(1, len(vals) // 45)
        ax.scatter(jx[::step], vals[::step], s=5.5, color=col, alpha=0.88, edgecolors=edge_col, linewidths=max(0.0, edge_lw), rasterized=True)
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        ax.plot([i + 0.03, i + 0.03], [q1, q3], color="#111111", lw=1.4, solid_capstyle="round", zorder=6)
        ax.scatter([i + 0.03], [med], s=9, color="white", edgecolor="#111111", lw=0.6, zorder=7)

    top_lim = ymax + 0.14 * span
    if pvalue_label and len(arrays) >= 2:
        by = ymax + 0.06 * span
        ax.plot([0, 0, len(arrays) - 1, len(arrays) - 1], [by - 0.03 * span, by, by, by - 0.03 * span], color="#111111", lw=0.5)
        ax.text(0.5 * (len(arrays) - 1), by + 0.015 * span, pvalue_label, fontsize=5.1, ha="center", va="bottom")
        top_lim = ymax + 0.22 * span

    ax.set_xlim(-0.48, len(arrays) - 0.45)
    ax.set_ylim(ymin - 0.08 * span, top_lim)
    ax.set_xticks(range(len(group_labels)))
    ax.set_xticklabels(group_labels, fontsize=5.2)
    ax.set_ylabel(ylabel, fontsize=5.6, labelpad=1.0)
    ax.set_title(title, loc="left", pad=2.2, fontsize=6.2)
    return ax


def draw_score_matrix(
    canvas: FigureCanvas,
    *,
    box: tuple[float, float, float, float],
    row_labels: Sequence[str],
    col_labels: Sequence[str],
    matrix,
    title: str = "Benchmark scores",
    fmt: str = "{:.2f}",
):
    """Grammar 5: Compact numeric heatmap matrix with adaptive dark/white text contrast."""
    np, _, _, _, _, _, _, _, _, _ = _require_plotting_stack()
    canvas.register_grammar("score_matrix")
    mat = np.asarray(matrix, dtype=float)
    ax = canvas.ax(*box)
    if mat.size == 0 or not row_labels or not col_labels:
        ax.set_title(title, loc="left", pad=2.2, fontsize=6.2)
        return ax
    vmin = float(mat.min()) - 0.08 * max(1e-6, float(mat.max() - mat.min()))
    vmax = float(mat.max()) + 0.05 * max(1e-6, float(mat.max() - mat.min()))
    mid_thresh = vmin + 0.68 * (vmax - vmin)
    ax.imshow(mat, cmap=canvas.cmap_teal, vmin=vmin, vmax=vmax, aspect="auto")
    for i in range(len(row_labels)):
        for j in range(len(col_labels)):
            v = float(mat[i, j])
            ax.text(
                j, i, fmt.format(v),
                ha="center", va="center", fontsize=5.2,
                color="white" if v >= mid_thresh else "#111111",
                fontweight="bold" if i == 0 else "normal",
            )
    ax.set_xticks(range(len(col_labels)))
    ax.set_xticklabels(col_labels, fontsize=5.1)
    ax.set_yticks(range(len(row_labels)))
    ax.set_yticklabels(row_labels, fontsize=5.2)
    ax.set_xticks(np.arange(0.5, len(col_labels) - 0.5, 1), minor=True)
    ax.set_yticks(np.arange(0.5, len(row_labels) - 0.5, 1), minor=True)
    ax.grid(which="minor", color="white", lw=0.95)
    ax.tick_params(which="minor", length=0)
    ax.tick_params(length=1.5, pad=1.2)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(title, loc="left", pad=2.2, fontsize=6.2)
    return ax


def draw_cohort_heatmap(
    canvas: FigureCanvas,
    *,
    x_mm: float,
    y_mm: float,
    heatmap_w_mm: float,
    heatmap_h_mm: float,
    group_counts: tuple[int, int],
    group_names: tuple[str, str],
    sample_scores,
    covariate_binary,
    covariate_label: str,
    row_labels: Sequence[str],
    matrix_masked,
    side_pct_pair: tuple[Sequence[float], Sequence[float]],
    side_corr: Sequence[float],
    xlabel: str = "Samples ordered within group",
    colorbar_title: str = "Within-feature z-score",
    pct_xlabel: str = "Active (%)",
    corr_xlabel: str = "Corr. (r)",
):
    """Grammar 6: Nature-style cohort annotated heatmap + top strips + dual side bar plots."""
    np, _, _, _, TwoSlopeNorm, _, _, Rectangle, _, _ = _require_plotting_stack()
    canvas.register_grammar("cohort_heatmap")
    n_a, n_b = group_counts
    n_tot = n_a + n_b
    m_pal = canvas.tokens["palette"]["methods"]
    col_a, col_b = m_pal["primary"], m_pal["secondary"]

    # Group header strip
    ax_g = canvas.ax(x_mm, y_mm, heatmap_w_mm, 3.2)
    ax_g.axis("off")
    w_a = n_a / max(1, n_tot)
    if n_a > 0:
        ax_g.add_patch(Rectangle((0, 0), max(0.0, w_a - (0.01 if n_b > 0 else 0.0)), 1, fc=col_a, ec="none"))
        ax_g.text(w_a * 0.5, 0.5, f"{group_names[0]} (n = {n_a})", color="white", fontsize=5.3, fontweight="bold", ha="center", va="center")
    if n_b > 0:
        x_b = w_a + (0.01 if n_a > 0 else 0.0)
        ax_g.add_patch(Rectangle((x_b, 0), max(0.0, 1.0 - x_b), 1, fc=col_b, ec="none"))
        ax_g.text(w_a + (1 - w_a) * 0.5, 0.5, f"{group_names[1]} (n = {n_b})", color="#111111", fontsize=5.3, fontweight="bold", ha="center", va="center")
    ax_g.set_xlim(0, 1)
    ax_g.set_ylim(0, 1)

    # Top per-sample score strip
    ax_b = canvas.ax(x_mm, y_mm + 4.0, heatmap_w_mm, 7.4)
    scores = np.asarray(sample_scores, dtype=float)
    ax_b.bar(np.arange(n_tot), scores, width=0.78, color=[col_a] * n_a + [col_b] * n_b, lw=0)
    ax_b.set_xlim(-0.6, n_tot - 0.4)
    ax_b.set_ylim(0, max(1.05, float(scores.max()) * 1.08))
    ax_b.set_xticks([])
    ax_b.set_yticks([0.0, round(float(scores.max()), 1)])
    ax_b.set_ylabel("Score", fontsize=5.0, labelpad=1.2)
    ax_b.tick_params(labelsize=4.8, length=1.4)

    # Covariate binary strip
    ax_s = canvas.ax(x_mm, y_mm + 12.2, heatmap_w_mm, 2.3)
    cov = np.asarray(covariate_binary, dtype=int)
    cov_rgb = np.array([[0.48, 0.65, 0.80], [0.85, 0.72, 0.48]])[np.clip(cov, 0, 1)]
    ax_s.imshow(cov_rgb[None, :, :], aspect="auto")
    ax_s.set_xticks([])
    ax_s.set_yticks([0])
    ax_s.set_yticklabels([covariate_label], fontsize=4.9)
    ax_s.tick_params(length=0, pad=1.5)
    for sp in ax_s.spines.values():
        sp.set_visible(False)

    # Main diverging heatmap (missing left white)
    hm_y = y_mm + 15.4
    ax_h = canvas.ax(x_mm, hm_y, heatmap_w_mm, heatmap_h_mm, box=True)
    cmap_hm = canvas.cmap_div.copy()
    cmap_hm.set_bad(color="white")
    im = ax_h.imshow(matrix_masked, cmap=cmap_hm, norm=TwoSlopeNorm(vmin=-2.2, vcenter=0.0, vmax=2.2), aspect="auto", interpolation="nearest")
    ax_h.axvline(n_a - 0.5, color="white", lw=1.6)
    ax_h.set_yticks(range(len(row_labels)))
    ax_h.set_yticklabels(row_labels, fontsize=5.3)
    ax_h.set_xticks([])
    ax_h.set_xlabel(xlabel, fontsize=5.4, labelpad=3.0)
    ax_h.set_yticks(np.arange(-0.5, len(row_labels), 1), minor=True)
    ax_h.grid(which="minor", axis="y", color="white", lw=0.65)
    ax_h.tick_params(which="minor", length=0)
    ax_h.tick_params(length=1.6, pad=1.5)
    for sp in ax_h.spines.values():
        sp.set_linewidth(0.45)

    # Horizontal colorbar above side bars
    cax = canvas.ax(x_mm + heatmap_w_mm + 4.0, y_mm + 1.5, 28.0, 2.4, box=True)
    cb = canvas.fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.outline.set_linewidth(0.4)
    cb.set_ticks([-2, 0, 2])
    cb.ax.tick_params(labelsize=4.8, length=1.4, pad=1.0)
    cax.set_title(colorbar_title, fontsize=5.1, pad=2.0)

    # Side bar 1: Paired % bars
    y_pos = np.arange(len(row_labels))
    ax_d = canvas.ax(x_mm + heatmap_w_mm + 3.5, hm_y, 15.5, heatmap_h_mm)
    ax_d.barh(y_pos - 0.17, np.asarray(side_pct_pair[0]) * 100.0, height=0.32, color=col_a, lw=0)
    ax_d.barh(y_pos + 0.17, np.asarray(side_pct_pair[1]) * 100.0, height=0.32, color=col_b, lw=0)
    ax_d.set_ylim(len(row_labels) - 0.5, -0.5)
    ax_d.set_xlim(0, 105)
    ax_d.set_yticks([])
    ax_d.set_xticks([0, 50, 100])
    ax_d.set_xlabel(pct_xlabel, fontsize=5.1, labelpad=2.0)
    ax_d.tick_params(labelsize=4.8, length=1.4)

    # Side bar 2: Diverging correlation bars
    ax_c = canvas.ax(x_mm + heatmap_w_mm + 22.5, hm_y, 14.5, heatmap_h_mm)
    corrs = np.asarray(side_corr, dtype=float)
    div_pal = canvas.tokens["palette"].get("diverging", ["#5B4B9A", "#A89CD0", "#F7F7F8", "#EBB97B", "#B86E1D"])
    pos_col = div_pal[0] if len(div_pal) >= 1 else "#6B4E9B"
    neg_col = div_pal[-1] if len(div_pal) >= 2 else "#B86E1D"
    ax_c.barh(y_pos, corrs, height=0.62, color=[pos_col if v >= 0 else neg_col for v in corrs], lw=0)
    ax_c.axvline(0.0, color="#111111", lw=0.45)
    ax_c.set_ylim(len(row_labels) - 0.5, -0.5)
    lim_c = max(0.36, float(np.abs(corrs).max()) * 1.15)
    ax_c.set_xlim(-lim_c, lim_c)
    ax_c.set_yticks([])
    tick_c = round(lim_c * 0.8, 1)
    ax_c.set_xticks([-tick_c, 0, tick_c])
    ax_c.set_xlabel(corr_xlabel, fontsize=5.1, labelpad=2.0)
    ax_c.tick_params(labelsize=4.8, length=1.4)
    return ax_h


def draw_scaling_zoom(
    canvas: FigureCanvas,
    *,
    overview_box: tuple[float, float, float, float],
    zoom_box: tuple[float, float, float, float],
    x,
    curves: dict[str, tuple[Sequence[float], Sequence[float]]],
    zoom_xlim: tuple[float, float],
    zoom_ylim: tuple[float, float],
    primary_key: str,
    compare_key: str,
    xlabel: str = "Training budget (%)",
    ylabel: str = "Macro F1",
    title: str = "Scaling overview → zoom",
    gain_unit: str = "%",
):
    """Grammar 7: Two-tier overview curve -> zoomed curve with exact computed gain arrow & direct labels."""
    np, _, _, _, _, _, _, Rectangle, _, _ = _require_plotting_stack()
    canvas.register_grammar("scaling_zoom")
    xc = np.asarray(x, dtype=float)
    m_pal = canvas.tokens["palette"]["methods"]
    color_cycle = [m_pal["primary"], m_pal["secondary"], m_pal["tertiary"], m_pal["neutral"]]
    text_cycle = [m_pal["primary_text"], m_pal["secondary_text"], m_pal["tertiary_text"], m_pal["neutral_text"]]
    keys = list(curves.keys())
    col_map = {k: color_cycle[i % len(color_cycle)] for i, k in enumerate(keys)}
    txt_map = {k: text_cycle[i % len(text_cycle)] for i, k in enumerate(keys)}

    ax0 = canvas.ax(*overview_box)
    axz = canvas.ax(*zoom_box, box=True)
    if xc.size == 0 or not curves:
        ax0.set_title(title, loc="left", pad=2.0, fontsize=6.0)
        return ax0, axz
    for k in keys:
        mu = np.asarray(curves[k][0], dtype=float)
        ax0.plot(xc, mu, color=col_map[k], lw=0.95 if k == primary_key else 0.72)
    bx0, bx1 = zoom_xlim
    by0, by1 = zoom_ylim
    x_min, x_max = float(xc.min()), float(xc.max())
    x_span = max(1e-9, x_max - x_min)
    ax0.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ec="#111111", lw=0.55, zorder=10))
    ax0.set_xlim(x_min, x_max + 0.02 * x_span)
    x_mid_ov = 0.5 * (x_min + x_max)
    if abs(x_min - round(x_min)) < 1e-6 and abs(x_max - round(x_max)) < 1e-6 and x_span >= 4:
        ax0.set_xticks([int(round(x_min)), int(round(x_mid_ov)), int(round(x_max))])
    else:
        ax0.set_xticks([round(x_min, 1), round(x_mid_ov, 1)])
    ax0.tick_params(labelsize=4.6, length=1.4, pad=1.0)
    ax0.set_title(title, loc="left", pad=2.0, fontsize=6.0)

    mz = (xc >= bx0) & (xc <= bx1)
    mu_p = np.asarray(curves[primary_key][0], dtype=float)
    mu_c = np.asarray(curves[compare_key][0], dtype=float)
    axz.fill_between(xc[mz], mu_c[mz], mu_p[mz], color=col_map[primary_key], alpha=0.14, lw=0)
    for k in keys:
        mu = np.asarray(curves[k][0], dtype=float)
        sd = np.asarray(curves[k][1], dtype=float)
        lw = 1.3 if k == primary_key else (1.05 if k == compare_key else 0.85)
        axz.fill_between(xc[mz], mu[mz] - sd[mz], mu[mz] + sd[mz], color=col_map[k], alpha=0.12, lw=0)
        axz.plot(xc[mz], mu[mz], color=col_map[k], lw=lw)

    # Exact computed vertical gain arrow at 55% across zoom window
    x_mid = bx0 + 0.55 * (bx1 - bx0)
    idx_m = int(np.argmin(np.abs(xc - x_mid)))
    raw_diff = float(mu_p[idx_m]) - float(mu_c[idx_m])
    if gain_unit == "%":
        gain_text = f"{raw_diff * 100.0:+.1f}%"
    elif gain_unit:
        gain_text = f"{raw_diff:+.2f} {gain_unit}"
    else:
        gain_text = f"{raw_diff:+.2f}"
    axz.annotate(
        "", xy=(xc[idx_m], mu_p[idx_m]), xytext=(xc[idx_m], mu_c[idx_m]),
        arrowprops=dict(arrowstyle="<->", color="#111111", lw=0.7, mutation_scale=6),
        zorder=10,
    )
    axz.text(
        xc[idx_m] + 0.04 * (bx1 - bx0),
        0.5 * (float(mu_p[idx_m]) + float(mu_c[idx_m])),
        gain_text,
        fontsize=5.3,
        fontweight="bold",
        color=txt_map[primary_key],
        va="center",
        ha="left",
    )

    for k in keys:
        y_end = float(curves[k][0][-1])
        if by0 <= y_end <= by1:
            axz.text(
                bx1 + 0.025 * (bx1 - bx0),
                y_end,
                k,
                fontsize=5.1,
                color=txt_map[k],
                fontweight="bold" if k == primary_key else "normal",
                va="center",
                ha="left",
                clip_on=False,
            )

    axz.set_xlim(bx0, bx1)
    axz.set_ylim(by0, by1)
    axz.set_xlabel(xlabel, fontsize=5.2, labelpad=1.0)
    axz.set_ylabel(ylabel, fontsize=5.2, labelpad=1.0)
    axz.tick_params(labelsize=4.8, length=1.5)
    canvas.connect_zoom(ax0, axz, [((bx0, by0), (bx0, by1)), ((bx1, by0), (bx1, by1))], lw=0.45)
    return ax0, axz


def draw_mini_histograms(
    canvas: FigureCanvas,
    *,
    x_mm: float,
    y_mm: float,
    w_mm: float,
    h_mm: float,
    gap_mm: float,
    items: Sequence[tuple[str, Sequence[float], Sequence[float]]],
):
    """Row of compact paired step-filled histograms with median reference lines."""
    np, _, _, _, _, _, _, _, _, _ = _require_plotting_stack()
    m_pal = canvas.tokens["palette"]["methods"]
    axes = []
    for idx, (title, v_primary, v_secondary) in enumerate(items):
        vp = np.asarray(v_primary, dtype=float)
        vs = np.asarray(v_secondary, dtype=float)
        ax = canvas.ax(x_mm + idx * (w_mm + gap_mm), y_mm, w_mm, h_mm)
        if vp.size == 0 or vs.size == 0:
            ax.set_title(title, fontsize=5.1, pad=1.8)
            axes.append(ax)
            continue
        lo_raw = min(float(vp.min()), float(vs.min()))
        hi_raw = max(float(vp.max()), float(vs.max()))
        lo = 0.0 if lo_raw >= 0.0 else lo_raw
        hi = max(hi_raw, lo + 0.1)
        bins = np.linspace(lo, hi, 14)
        ax.hist(vs, bins=bins, density=True, color=m_pal["secondary"], alpha=0.52, histtype="stepfilled", ec=m_pal["secondary_text"], lw=0.5)
        ax.hist(vp, bins=bins, density=True, color=m_pal["primary"], alpha=0.52, histtype="stepfilled", ec=m_pal["primary_text"], lw=0.5)
        ax.axvline(float(np.median(vp)), color=m_pal["primary_text"], ls="--", lw=0.6)
        ax.axvline(float(np.median(vs)), color=m_pal["secondary_text"], ls="--", lw=0.6)
        ax.set_title(title, fontsize=5.1, pad=1.8)
        ax.set_yticks([])
        mid_tick = round(0.5 * (lo + hi), 1)
        if lo < 0.0:
            ax.set_xticks([round(lo, 1), 0.0, round(hi, 1)])
        else:
            ax.set_xticks([0.0, mid_tick])
        ax.tick_params(labelsize=4.6, length=1.3, pad=1.0)
        if idx == 0:
            ax.set_ylabel("Density", fontsize=4.9, labelpad=1.0)
        axes.append(ax)
    return axes
