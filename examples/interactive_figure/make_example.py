"""A clickable figure from a public data set, 2,638 blood cells (PBMC 3k).   python make_example.py -> output/figure.{png,live.json,html}

Data: 10x Genomics, "3k PBMCs from a Healthy Donor", CC BY 4.0, processed with the Scanpy tutorial. Downloaded on the first run (25 MB), not part of this repository."""
import csv
import sys
import urllib.request
from pathlib import Path

import h5py
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patheffects import withStroke

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agentfiguregallery.interactive import LiveFigure, page  # noqa: E402

OUT = Path(__file__).parent / "output"
URL = "https://raw.githubusercontent.com/chanzuckerberg/cellxgene/main/example-dataset/pbmc3k.h5ad"
SOURCE = "https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-1-0"
COLOUR = {"CD4 T cells": "#0072B2", "CD8 T cells": "#56B4E9", "NK cells": "#332288", "B cells": "#009E73", "CD14+ Monocytes": "#D55E00", "FCGR3A+ Monocytes": "#E69F00", "Dendritic cells": "#CC79A7", "Megakaryocytes": "#882255"}
TYPES = list(COLOUR)
SHORT = ["CD4 T", "CD8 T", "NK", "B", "CD14+ mono", "FCGR3A+ mono", "Dendritic", "Megakaryo."]
GENES = {"IL7R": "CD4 T cells", "CD3D": "T cells", "CD8A": "CD8 T cells", "CD8B": "CD8 T cells", "GNLY": "NK cells", "NKG7": "NK and CD8 T cells", "MS4A1": "B cells", "CD79A": "B cells", "CD14": "CD14+ monocytes", "LYZ": "monocytes",
         "FCGR3A": "FCGR3A+ monocytes and NK cells", "MS4A7": "FCGR3A+ monocytes", "FCER1A": "dendritic cells", "CST3": "monocytes and dendritic cells", "PPBP": "megakaryocytes", "PF4": "megakaryocytes"}


def load():
    path = OUT / "pbmc3k.h5ad"
    if not path.exists():
        print("downloading", URL)
        part = path.with_suffix(".part")
        urllib.request.urlretrieve(URL, part)
        part.rename(path)
    with h5py.File(path) as f:
        o, m = f["obs"][:], f["obsm"][:]
        names = [c.decode() for c in f["uns/louvain_categories"][:]]
        kind = np.array([TYPES.index(names[i]) for i in o["louvain"]])
        cells = dict(cell=np.array([b.decode() for b in o["index"]]), kind=kind, genes=o["n_genes"].astype(int), counts=o["n_counts"].astype(int), mito=o["percent_mito"] * 100, umap=m["X_umap"], tsne=m["X_tsne"])
        g = [b.decode() for b in f["raw.var"][:]["index"]]
        col = {g.index(name): i for i, name in enumerate(GENES)}
        x, at, ptr = f["raw.X/data"][:], f["raw.X/indices"][:], f["raw.X/indptr"][:]
        row = np.repeat(np.arange(len(kind)), np.diff(ptr))
        keep = np.isin(at, list(col))
        X = np.zeros((len(kind), len(GENES)))
        X[row[keep], [col[a] for a in at[keep]]] = x[keep]                       # log-normalised expression
        near, start = f["uns/neighbors/distances/indices"][:], f["uns/neighbors/distances/indptr"][:]
    N = np.zeros((len(TYPES), len(TYPES)))                                       # nearest neighbours of cells of type i that are of type j
    np.add.at(N, (kind[np.repeat(np.arange(len(kind)), np.diff(start))], kind[near]), 1)
    return cells, X, N / N.sum(1, keepdims=True) * 100


def table(name, head, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([head, *rows])


def main():
    OUT.mkdir(exist_ok=True)
    C, X, N = load()
    kind, label, c = C["kind"], np.array(TYPES)[C["kind"]], np.array(list(COLOUR.values()))
    n = np.bincount(kind)
    mean = np.array([X[kind == k].mean(0) for k in range(len(TYPES))]).T
    share = np.array([(X[kind == k] > 0).mean(0) for k in range(len(TYPES))]).T * 100
    table("cells.csv", ["cell", "type", "genes", "counts", "mitochondrial_percent"], zip(C["cell"], label, C["genes"], C["counts"], C["mito"].round(2)))
    table("genes.csv", ["gene", "type", "mean_log_expression", "percent_of_cells"], [(g, t, round(mean[i, k], 3), round(share[i, k], 1)) for i, g in enumerate(GENES) for k, t in enumerate(TYPES)])

    plt.rcParams.update({"font.family": ["Helvetica", "Arial", "DejaVu Sans"], "font.size": 7, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6})
    W, H = 520, 474
    fig = plt.figure(figsize=(W / 72, H / 72))
    halo = [withStroke(linewidth=2, foreground="white")]
    box = lambda x, y, w, h: fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H])
    live = LiveFigure(fig, title="2,638 blood cells (PBMC 3k)", links={"protein": "https://www.proteinatlas.org/search", "source": SOURCE})
    for letter, x, y, s in (("a", 4, 12, "UMAP"), ("b", 266, 12, "t-SNE"), ("c", 4, 236, "Marker genes"), ("d", 196, 236, "Neighbouring cell types"), ("e", 362, 236, "Genes per cell")):
        fig.text(x / W, 1 - y / H, letter, fontsize=10, fontweight="bold"), fig.text((x + 13) / W, 1 - y / H, s, fontsize=8, fontweight="bold")
    fig.text(0.995, 0.006, "Data: 10x Genomics, 3k PBMCs from a Healthy Donor, CC BY 4.0", ha="right", fontsize=6, color="#4B5563")
    data = [("cells.csv", "All cells")]

    beside = {("umap", 6): (0, -9), ("umap", 7): (0, -9), ("tsne", 6): (26, 4), ("tsne", 7): (0, 8)}      # names of small groups stand next to them
    for panel, x0, name, key in (("a", 8, "UMAP", "umap"), ("b", 270, "t-SNE", "tsne")):      # the same cells in two maps
        ax, xy = box(x0, 20, 242, 196), C[key]
        ax.scatter(*xy.T, c=c[kind], s=4, lw=0)
        for k, t in enumerate(SHORT):
            ax.annotate(t, np.median(xy[kind == k], 0), beside.get((key, k), (0, 0)), textcoords="offset points", ha="center", va="center", fontsize=7, fontweight="bold", path_effects=halo)
        ax.set_axis_off()
        live.panel(panel, (x0 - 8, 0, 258, 222), name, "One dot per cell, coloured by its cell type. The same cell is marked in the other map.", ["maps"], data, "make_example.py", [("Data set at 10x Genomics", "{source}")])
        live.points(panel, ax, *xy.T, {"cell": C["cell"], "type": label, "genes": C["genes"], "counts": C["counts"], "mito": C["mito"]}, "{type}", [("cell", "{cell}"), ("genes found", "{genes:,}"), ("RNA molecules", "{counts:,}"), ("mitochondrial", "{mito:.1f} %")], key=("cell", "type"), near=4, colour=c[kind])

    ax = box(42, 246, 120, 160)                                                  # genes x cell types
    im = ax.imshow(mean, aspect="auto", cmap="Blues", vmin=0)
    ax.set_yticks(range(len(GENES)), GENES, fontstyle="italic"), ax.set_xticks(range(len(TYPES)), SHORT, rotation=45, ha="right", rotation_mode="anchor")
    ax.tick_params(length=0), ax.spines[:].set_visible(False)
    bar = fig.colorbar(im, cax=box(168, 246, 5, 60))
    bar.outline.set_visible(False), bar.ax.tick_params(length=2, labelsize=6)
    live.panel("c", (0, 224, 188, 236), "Marker genes", "Mean expression of 16 known marker genes in every cell type (log of normalised counts).", ["expression"], [("genes.csv", "Genes and cell types")], "make_example.py")
    live.grid("c", ax, GENES, TYPES, mean, notes=[f"Known marker of {t}." for t in GENES.values()], col_columns={"type": TYPES, "cells": n}, title="{row} in {col}", rows=[("mean expression", "{value:.2f}"), ("cells of this type", "{cells:,}")], urls=[("{row} in the Human Protein Atlas", "{protein}/{row}")], key="type", find="row")

    ax, q = box(204, 246, 140, 176), np.array([np.median(C["umap"][kind == k], 0) for k in range(len(TYPES))])      # cell types as a network
    i, j = np.triu_indices(len(TYPES), 1)
    w = (N[i, j] + N[j, i]) / 2
    i, j, w = i[w > 0.5], j[w > 0.5], w[w > 0.5]
    for a, b, s in zip(i, j, w):
        ax.plot(*q[[a, b]].T, color="#9CA3AF", lw=0.6 + s / 3, zorder=1, solid_capstyle="round")
    ax.scatter(*q.T, c=c, s=20 + n / 5, lw=0.6, ec="white", zorder=2), ax.margins(0.24, 0.1), ax.set_axis_off()
    for k, t in enumerate(SHORT):                                                # names away from the lines
        side, r = {4: "left", 6: "up", 5: "left", 7: "down"}.get(k, "right"), 3 + np.sqrt(20 + n[k] / 5) / 2
        to, ha, va = {"up": ((-8, r), "center", "bottom"), "down": ((0, -r), "center", "top"), "left": ((-r, 0), "right", "center"), "right": ((r, 0), "left", "center")}[side]
        ax.annotate(t.replace(" ", "\n") if side == "left" else t, q[k], to, textcoords="offset points", ha=ha, va=va, fontsize=6.5, path_effects=halo)
    live.panel("d", (190, 224, 164, 236), "Neighbouring cell types", "Size of a dot, number of cells. Width of a line, how often cells of the two types are nearest neighbours.", ["network"], data, "make_example.py")
    live.points("d", ax, *q.T, {"type": TYPES, "cells": n}, "{type}", [("cells", "{cells:,}")], key="type", near=10, edges=(i, j, w), edge=("neighbouring types", "{type}", "{weight:.1f} %"))

    ax, t = box(384, 246, 126, 160), np.linspace(200, 2000, 91)                  # one curve per cell type with at least 100 cells
    many = [k for k in range(len(TYPES)) if n[k] >= 100]
    bell = [np.exp(-((t[:, None] - C["genes"][kind == k]) / 70) ** 2 / 2).mean(1) / (70 * np.sqrt(2 * np.pi)) * 1e4 for k in many]
    for k, v in zip(many, bell):
        ax.plot(t, v, color=c[k], lw=1.4, label=SHORT[k])
    ax.set_xlabel("genes found in the cell"), ax.set_ylabel("cells (% per 100 genes)"), ax.set_ylim(0), ax.set_xlim(200, 2000), ax.set_xticks([500, 1000, 1500, 2000])
    ax.legend(frameon=False, fontsize=6, handlelength=1, labelspacing=0.25, borderaxespad=0, loc="upper right")
    live.lookup("cells", C["genes"], C["cell"], label="Cells with this number of genes")
    live.panel("e", (356, 224, 164, 236), "Genes per cell", "How many genes were found per cell, for the cell types with at least 100 cells. Colours as in a.", ["density"], data, "make_example.py")
    live.lines("e", ax, t, [dict(name=TYPES[k], colour=c[k], y=v) for k, v in zip(many, bell)], x_name="genes", title="{x:,.0f} genes", value="{value:.1f} %", lookup="cells", within=("genes", 50))

    fig.savefig(OUT / "figure.png", dpi=250)
    live.save(OUT / "figure.live.json")
    page(OUT / "figure.html", "figure.png", "figure.live.json", "2,638 blood cells (PBMC 3k)", {k: {"title": a, "html": f"<p>{b}</p>"} for k, a, b in (
        ("maps", "Maps and cell types", "Maps, clusters and cell types are taken from the processed file of the Scanpy tutorial. Nothing was calculated again."),
        ("expression", "Expression", "Counts were normalised per cell and logarithmised. Shown is the mean over all cells of a type."),
        ("network", "Network", "For every cell type, the share of the nearest neighbours that belong to another type. A line is the mean of both directions and is drawn above 0.5 %. Dots lie at the median of their cells in the UMAP."),
        ("density", "Genes per cell", "Smoothed with a Gaussian kernel, width 70 genes."))})
    print("wrote", OUT / "figure.html")


if __name__ == "__main__":
    main()
