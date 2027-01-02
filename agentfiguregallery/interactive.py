"""A clickable layer for a matplotlib figure. The drawn picture is not changed: the script that draws it also writes down what lies where.

    from agentfiguregallery.interactive import LiveFigure, page

    live = LiveFigure(fig, links={"viewer": "https://example.org"})
    live.panel("a", (0, 0, 250, 200), title="Map of samples", about="One dot per sample.", data=["samples.csv"], code="figure.py")
    live.points("a", ax, df.x, df.y, {"sample": df.name, "age": df.age}, title="{sample}", rows=[("age", "{age:.1f} h")], urls=[("Open", "{viewer}/?id={sample}")], key="sample")
    live.save("figure.live.json")                     # next to figure.png
    page("figure.html", "figure.png", "figure.live.json", title="My figure")

Positions are kept in points (1/72 inch) from the top left corner of the page, so the file fits every resolution of the picture. They are read from the axes at save(),
after the last change of limits or layout. Four kinds of marks: points, lines, grid, areas. Needs numpy and matplotlib only."""
from __future__ import annotations

import json
from math import floor, log10
from pathlib import Path

try:
    import numpy as np
except ImportError as exc:
    raise ImportError('agentfiguregallery.interactive requires numpy and matplotlib: pip install -e ".[plot]"') from exc


def _short(x, digits=None):
    """fewer digits for a smaller file: fixed decimals if digits is given, else four decimals or six significant digits, whichever keeps more"""
    return round(x, digits if digits is not None else 4 if x == 0 else max(4, 5 - floor(log10(abs(x)))))


def _plain(v, digits=None, repeat=True):
    """numbers and words as JSON; a column of words that repeat is kept as list of words + positions, unless repeat is False"""
    a = np.asarray(v)
    if a.dtype.kind in "fc":
        return [None if not np.isfinite(x) else _short(float(x), digits) for x in a]
    if a.dtype.kind in "iub":
        return [x.item() for x in a]
    words = [None if x is None or x != x else str(x) for x in a.tolist()]
    seen = list(dict.fromkeys(words))
    if repeat and len(words) > 40 and len(seen) < len(words) / 2:
        at = {w: i for i, w in enumerate(seen)}
        return {"words": seen, "at": [at[w] for w in words]}
    return words


class LiveFigure:
    def __init__(self, fig, title: str = "", links: dict | None = None):
        self.fig, self.title, self.links = fig, title, dict(links or {})
        self.panels, self.marks, self.lookups = [], [], {}

    # ── what the page knows about a panel ─────────────────────────────────────────────────────────────────────────
    def panel(self, id, box, title="", about="", methods=(), data=(), code="", urls=()):
        """box = left, top, width, height in points. about: text. methods: keys of texts given to the page. data: csv files, or (file, label). urls: (label, address)"""
        self.panels.append(dict(id=id, box=[round(float(b), 2) for b in box], title=title, about=about, methods=list(methods), data=[list(d) if isinstance(d, (tuple, list)) else [d, d] for d in data], code=code, urls=[list(u) for u in urls]))

    def lookup(self, name, x, key, url=None, label=""):
        """a sorted list (for example the age of every sample): a click on a line at x then offers the nearest entries"""
        o = np.argsort(np.asarray(x, float))
        self.lookups[name] = dict(x=_plain(np.asarray(x, float)[o]), key=_plain(np.asarray(key)[o]), url=url, label=label)

    # ── the four kinds of marks ───────────────────────────────────────────────────────────────────────────────────
    def points(self, panel, ax, x, y, columns, title="", rows=(), urls=(), key=None, near=6.0, edges=None, edge=None, find=None, colour=None):
        """dots. key: the column that links the same thing in other panels, or several, the closest first: ("cell", "type"). colour: of every dot, used when many light up at once. edges: (i, j, weight) between dots; edge = (heading, "text of a neighbour {column}", "text of the weight {weight:.0f}")"""
        n = len(np.asarray(x))
        bad = [k for k, v in {"y": y, **columns}.items() if len(np.asarray(v)) != n]
        if bad:
            raise ValueError(f"panel {panel}: {n} points, other length in {bad}")
        m = self._mark("points", panel, title, rows, urls, near=near, key=key, find=find, colour=None if colour is None else _plain([_hex(c) for c in colour]), columns={k: _plain(v) for k, v in columns.items()})
        if edges is not None:
            i, j, w = edges
            m["edges"], m["edge"] = [_plain(i), _plain(j), _plain(w)], list(edge or ("neighbours", "{index}", "{weight}"))
        m["_place"] = lambda: dict(zip("xy", (_plain(v, 2) for v in self.at(ax, x, y))))

    def lines(self, panel, ax, x, series, x_name="x", value="{value:.2f}", group=None, lookup=None, title=None, labels=None, within=None):
        """lines over one x. labels: words instead of the numbers of x. series: list of dict(name, colour, y, and if wanted value, low, high, note). value = what is shown when it is not y. group: same x in other panels. within = (column, reach): dots of other panels light up when this column lies within reach of x"""
        x = np.asarray(x, float)
        m = self._mark("lines", panel, title or x_name + " {x:.2f}", (), (), x_name=x_name, value=value, group=group, lookup=lookup, within=None if within is None else list(within), x=_plain(x), columns=None if labels is None else {"label": list(labels)})
        m["series"] = [dict(name=s["name"], colour=_hex(s.get("colour", "#111827")), v=_plain(s.get("value", s["y"])), **{k: _plain(s[k]) for k in ("low", "high", "note") if k in s}) for s in series]

        def place():
            px = self.at(ax, x, np.full(len(x), np.nanmean(np.asarray(series[0]["y"], float))))[0]
            b = self.box_of(ax)
            return dict(box=b, px=_plain(px, 2), py=[_plain(self.at(ax, x, np.asarray(s["y"], float))[1], 2) for s in series])
        m["_place"] = place

    def grid(self, panel, ax, rows_names, cols, values=None, low=None, high=None, notes=None, col_columns=None, title="{row}", rows=(), urls=(), x_name="", value="{value:.2f}", group=None, lookup=None, span=None, unit="", key=None, find=None, digits=None):
        """a heat map that fills its axes, first row on top; ax may also be a box in points. find: column by which the tables are filtered (default: key). cols: number (position on the x axis) or name of every column. notes: a sentence per row. span: part of x that is covered (default: all). digits: decimals of the values, for a smaller file"""
        given = {k: np.asarray(v, float) for k, v in (("values", values), ("low", low), ("high", high)) if v is not None}
        for k, v in given.items():
            if v.shape != (len(rows_names), len(cols)):
                raise ValueError(f"panel {panel}: grid of {len(rows_names)} x {len(cols)}, {k} has {v.shape}")
        m = self._mark("grid", panel, title, rows, urls, names=list(map(str, rows_names)), cols=_plain(cols, repeat=False), x_name=x_name, value=value, group=group, lookup=lookup, unit=unit, key=key, find=find)
        m.update({k: [_plain(r, digits) for r in v] for k, v in given.items()})
        if notes is not None:
            m["notes"] = list(notes)
        if col_columns:
            m["columns"] = {k: _plain(v) for k, v in col_columns.items()}
        m["_place"] = lambda: dict(box=self.box_of(ax) if span is None else self._span(ax, span))

    def areas(self, panel, boxes, columns, title="", rows=(), urls=(), key=None, find=None, note=None):
        """boxes in points (left, top, width, height), note = a sentence below the values; for pictures, bars, cells of a table"""
        self._mark("areas", panel, title, rows, urls, key=key, find=find, note=note, boxes=[[round(float(v), 2) for v in b] for b in boxes], columns={k: _plain(v) for k, v in columns.items()})

    # ── places ────────────────────────────────────────────────────────────────────────────────────────────────────
    def _mark(self, kind, panel, title, rows, urls, **k):
        m = dict(kind=kind, panel=panel, title=title, rows=[list(r) for r in rows], urls=[list(u) for u in urls], **{a: b for a, b in k.items() if b is not None})
        self.marks.append(m)
        return m

    def at(self, ax, x, y):
        """data of an axes -> points from the top left corner of the page"""
        q = ax.transData.transform(np.column_stack([np.asarray(x, float), np.asarray(y, float)])) * 72 / self.fig.dpi
        return q[:, 0], self.fig.get_figheight() * 72 - q[:, 1]

    def box_of(self, ax):
        if isinstance(ax, (tuple, list)):
            return [round(float(v), 2) for v in ax]
        b, k = ax.bbox, 72 / self.fig.dpi                                 # on the whole page, also inside a subfigure
        return [round(float(v), 2) for v in (b.x0 * k, self.fig.get_figheight() * 72 - b.y1 * k, b.width * k, b.height * k)]

    def _span(self, ax, span):
        b, (u, v) = self.box_of(ax), self.at(ax, span, [np.mean(ax.get_ylim())] * 2)[0]
        return [round(float(u), 2), b[1], round(float(v - u), 2), b[3]]

    def save(self, path):
        self.fig.canvas.draw()                                            # limits, aspect and layout are final only now
        known = {p["id"] for p in self.panels}
        lost = sorted({m["panel"] for m in self.marks} - known)
        if lost:
            raise ValueError(f"marks in panels that were not described: {lost}")
        marks = [{**{k: v for k, v in m.items() if k != "_place"}, **(m["_place"]() if "_place" in m else {})} for m in self.marks]
        spec = dict(version=1, title=self.title, width=round(self.fig.get_figwidth() * 72, 2), height=round(self.fig.get_figheight() * 72, 2), links=self.links, lookups=self.lookups, panels=self.panels, marks=marks)
        Path(path).write_text(json.dumps(spec, separators=(",", ":"), allow_nan=False, ensure_ascii=False), encoding="utf-8")
        return spec


def _hex(c):
    from matplotlib.colors import to_hex
    return to_hex(c)


def page(path, picture, spec, title="", texts=None):
    """a page of its own with one figure: picture and spec are files next to it; texts = {key: {"title", "html"}} for the methods (own text only, it goes into the page as it is)"""
    here, out = Path(__file__).parent / "interactive_assets", Path(path)
    for f in ("livefig.js", "livefig.css"):
        (out.parent / f).write_bytes((here / f).read_bytes())
    from hashlib import md5
    from html import escape

    def fresh(name):                                                      # a reload never shows an older file
        f = out.parent / str(name)
        return escape(f"{name}?v={md5(f.read_bytes()).hexdigest()[:8]}" if f.exists() else str(name))
    data = json.dumps(texts or {}, ensure_ascii=False).replace("</", "<\\/")
    out.write_text(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title><link rel="stylesheet" href="{fresh("livefig.css")}"></head>
<body><main style="max-width:1000px;margin:24px auto;padding:0 20px"><div class="livefig" data-spec="{fresh(spec)}"><img src="{fresh(picture)}" alt="{escape(title)}"></div></main>
<script src="{fresh("livefig.js")}"></script><script>LiveFig.texts = {data}; LiveFig.mountAll();</script></body></html>""", encoding="utf-8")
