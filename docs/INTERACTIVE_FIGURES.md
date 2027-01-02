# Clickable figures

A finished figure is a picture. A reader who wants to know which sample a dot is, what a row means or how a panel was made has to leave it. `agentfiguregallery.interactive` adds a layer for this without drawing the figure a second time.

- The script that draws the figure also writes `figure.live.json`: for every panel a description, and for every dot, line, heat map and picture its place on the page and what it stands for.
- A small script (`livefig.js`, no other library) puts an invisible layer over the PNG. Moving shows what lies under the pointer, a click keeps the details open at the side.
- The PNG, PDF and SVG for the journal do not change.

Try it with 2,638 public blood cells (PBMC 3k): [examples/interactive_figure](../examples/interactive_figure/README.md). The page reads files, so it has to be served; opening it from disk does not work in most browsers.

## Decide per panel what a click answers

One rule for all panels makes a dull page. Ask for each panel what the reader wants to know next.

| The panel shows | The pointer shows | A click leads to |
|---|---|---|
| samples as dots | name and key values, the same sample marked in the other panels | the sample in its viewer |
| a network | the node and its neighbours | table of the neighbours, each can be clicked |
| curves over time | all curves at this time, same time marked in the other panels | real samples of this age |
| a heat map | row, column, value | meaning of the row, its course with the interval |
| a table of scores | the value with its interval | the row in the full table |
| a picture | what it shows | the original object |

Every panel also has a button About: what it shows, the method text, the table, and a field to find a dot or row by its words. This is also the way in without a mouse.

## In the plotting script

```python
from agentfiguregallery.interactive import LiveFigure, page

live = LiveFigure(fig, links={"viewer": "https://example.org/view"})
live.panel("a", (0, 0, 250, 200), title="Map of samples", about="One dot per sample.",
           methods=["embedding"], data=[("samples.csv", "All samples")], code="figure.py")
live.points("a", ax, df.x, df.y, {"sample": df.name, "age": df.age}, title="{sample}",
            rows=[("age", "{age:.1f} h")], urls=[("Open the sample", "{viewer}?id={sample}")], key="sample")
live.save("figure.live.json")
page("figure.html", "figure.png", "figure.live.json", title="My figure",
     texts={"embedding": {"title": "Embedding", "html": "<p>...</p>"}})
```

- `points`, `lines`, `grid` and `areas` cover most panels. Places come from the axes, so no coordinates are typed by hand.
- `key` links the same thing across panels. With several keys, such as `("cell", "type")`, a cell marks itself in the other map, and a type lights up all its cells. `group` links the same x across panels.
- `within=("genes", 50)` on lines lights up all dots whose column `genes` lies within 50 of the pointer.
- `edges` turns dots into a network. `lookup` offers the nearest real samples at a place on x.
- `{name}`, `{name:.2f}`, `{name:,}` and `{name:+.1f}` are filled from the columns. Words in an address are encoded.
- Call everything after the last change of limits. Save the PNG without `bbox_inches="tight"`, because that moves the picture against the places.

## Before you show it

1. **The picture did not change.** Compare the PNG before and after.
2. **The marks sit on what they describe.** Read the colour of the PNG at every mark and compare it with the colour it must have. Then move all marks by up to three points: the best match has to be at no shift.
3. **Heat maps are not upside down.** Correlate the colour with the value, also with the rows reversed.
4. **The values are those of the picture.** Units too: the table and the axis can differ.
5. **Every link opens.** Collect all addresses and check the ids.

`examples/interactive_figure/check.js` checks for the example that every mark is found at its place and every address is well formed, without a browser.

## Limits

- Texts given to `page(texts=...)` go into the page as they are. Use only your own text there.
- Everything in the JSON can be read by whoever gets the page. Leave out names and values that are not public.
- Every dot is written into the JSON, so very large scatter plots make a large file. Thin them out first.
