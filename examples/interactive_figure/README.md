# Clickable Figure Example (PBMC 3k)

A finished matplotlib figure as a clickable page, with a public data set that many people know: 2,638 blood cells. The picture itself is not changed. The plotting script also writes down what lies where, and a small script without other libraries puts an invisible layer over the PNG.

- **a**, **b**: a click on a cell gives its type, genes and molecules; the same cell is marked in the other map, its type in c and d, its number of genes in e
- **c**: a click on a gene gives its expression, all cells of this type light up in the maps, and a link opens the gene in the Human Protein Atlas
- **d**: a click on a cell type lights up its cells and lists its neighbours, each of which can be clicked
- **e**: a click gives all curves at this number of genes, and the cells within 50 genes of it light up in the maps

Every panel also has a button About with its description, method and table.

## Run

```bash
pip install -e ".[plot]" h5py
python examples/interactive_figure/make_example.py
python -m http.server -d examples/interactive_figure/output
```

Then open `figure.html` on the address that is printed. The first run downloads the data (25 MB). Data and outputs stay in `output/` and are not committed.

## Check

```bash
node examples/interactive_figure/check.js
```

Every mark must be found at its place, without gaps in its text. No browser is needed.

## Data

[3k PBMCs from a Healthy Donor](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-1-0), 10x Genomics, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Processed with the clustering tutorial of [Scanpy](https://scanpy.readthedocs.io), file from the [cellxgene](https://github.com/chanzuckerberg/cellxgene) repository. Maps, clusters and cell types are theirs; means, neighbour shares and curves are calculated in the script.

The guide for your own figures is [docs/INTERACTIVE_FIGURES.md](../../docs/INTERACTIVE_FIGURES.md).
