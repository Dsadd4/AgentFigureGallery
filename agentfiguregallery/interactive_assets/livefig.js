/* A clickable layer over the picture of a figure. Reads the file that livefig.py wrote; no other library.
   <div class="livefig" data-spec="figure.live.json"><img src="figure.png"></div>   then   LiveFig.mountAll()
   move: what lies under the pointer, the same thing marked in the other panels.  click: the details stay open at the side, with links, methods and data. */
(function (root) {
  'use strict';
  // ── without a browser: reading the file, finding the mark ──────────────────────────────────────────────────────
  const col = (c, i) => (c == null ? null : Array.isArray(c) ? c[i] : c.words[c.at[i]]);
  const num = (v, f) => {
    if (v == null || v === '') return '–';
    if (!f || typeof v !== 'number') return String(v);
    const m = /^(\+?)(,?)(?:\.(\d+)f)?$/.exec(f); if (!m) return String(v);
    const d = m[3] == null ? (Number.isInteger(v) ? 0 : 2) : +m[3];
    let s = m[2] ? v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }) : v.toFixed(d);
    if (/^-0(\.0*)?$/.test(s)) s = s.slice(1);
    return ((m[1] && v > 0) ? '+' : '') + s.replace('-', '−');
  };
  const fill = (t, get, enc) => String(t).replace(/\{(\w+)(?::([^}]*))?\}/g, (_, k, f) => { const v = get(k); return enc && !k.startsWith('_') ? (enc[k] ? v : encodeURIComponent(v == null ? '' : v)) : num(v, f); });
  const inside = (b, x, y, e = 0) => x >= b[0] - e && y >= b[1] - e && x <= b[0] + b[2] + e && y <= b[1] + b[3] + e;
  const nearest = (a, v) => { let k = -1, d = Infinity; for (let i = 0; i < a.length; i++) if (a[i] != null && Math.abs(a[i] - v) < d) { d = Math.abs(a[i] - v); k = i; } return k; };
  const range = a => { let lo = Infinity, hi = -Infinity; for (const v of a) if (v != null) { if (v < lo) lo = v; if (v > hi) hi = v; } return [lo, hi]; };
  const BIN = 12;
  function bins(m) {
    if (m._bins) return m._bins;
    const B = m._bins = new Map();
    for (let i = 0; i < m.x.length; i++) { if (m.x[i] == null || m.y[i] == null) continue; const k = `${Math.floor(m.x[i] / BIN)},${Math.floor(m.y[i] / BIN)}`; (B.get(k) || B.set(k, []).get(k)).push(i); }
    return B;
  }
  /** x, y in points of the page -> {mark, i, j} or null. A dot wins over what lies behind it. */
  function find(spec, x, y) {
    let hit = null, best = Infinity;
    for (const m of spec.marks) {
      if (m.kind !== 'points') continue;
      const r = Math.ceil(m.near / BIN), gx = Math.floor(x / BIN), gy = Math.floor(y / BIN), B = bins(m);
      for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) for (const i of B.get(`${gx + a},${gy + b}`) || []) { const d = Math.hypot(m.x[i] - x, m.y[i] - y); if (d <= m.near && d < best) { best = d; hit = { mark: m, i }; } }
    }
    if (hit) return hit;
    for (const m of spec.marks) {
      if (m.kind === 'areas') { let k = -1, s = Infinity; m.boxes.forEach((b, i) => { if (inside(b, x, y) && b[2] * b[3] < s) { s = b[2] * b[3]; k = i; } }); if (k >= 0) return { mark: m, i: k }; }
      if (m.kind === 'grid' && inside(m.box, x, y)) { const n = m.names.length, c = m.cols.length; return { mark: m, i: Math.min(n - 1, Math.floor((y - m.box[1]) / m.box[3] * n)), j: Math.min(c - 1, Math.floor((x - m.box[0]) / m.box[2] * c)) }; }
    }
    for (const m of spec.marks) if (m.kind === 'lines' && inside(m.box, x, y, 1)) { const i = nearest(m.px, x); if (i >= 0) return { mark: m, i, s: closest(m, i, y) }; }
    return null;
  }
  const closest = (m, i, y) => { let k = 0, d = Infinity; m.py.forEach((p, s) => { if (p[i] != null && Math.abs(p[i] - y) < d) { d = Math.abs(p[i] - y); k = s; } }); return k; };
  /** the value of a name for this mark: a column, or row / col / value of a grid */
  function getter(spec, h) {
    const m = h.mark;
    return k => {
      if (m.columns && k in m.columns) return col(m.columns[k], m.kind === 'grid' ? h.j : h.i);
      if (m.kind === 'grid') { if (k === 'row') return m.names[h.i]; if (k === 'col') return m.cols[h.j]; if (k === 'note') return m.notes ? m.notes[h.i] : ''; const t = k === 'value' ? m.values : m[k]; if (t && (k === 'value' || k === 'low' || k === 'high')) return t[h.i][h.j]; }
      if (m.kind === 'lines' && k === 'x') return m.x[h.i];
      if (k === 'index') return h.i;
      return k in spec.links ? spec.links[k] : null;
    };
  }
  /** the words of the small box: {title, rows: [[name, value, colour]], note} */
  function describe(spec, h) {
    const m = h.mark, get = getter(spec, h), rows = m.rows.map(([n, t]) => [n, fill(t, get)]);
    if (m.kind === 'lines') m.series.map((s, k) => ({ s, k, v: s.v[h.i] })).filter(q => q.v != null).sort((a, b) => b.v - a.v).forEach(({ s, k }) => rows.push([s.name, fill(m.value, q => (q === 'value' ? s.v[h.i] : q === 'name' ? s.name : s[q] && typeof s[q] === 'object' ? col(s[q], h.i) : null)) + (col(s.note, h.i) ? ` ${col(s.note, h.i)}` : ''), s.colour, k === h.s]));
    return { title: fill(m.title, get), rows, note: m.notes ? m.notes[h.i] : m.note ? fill(m.note, get) : '', urls: m.urls.map(([l, u]) => [fill(l, get), fill(u, get, spec.links)]).filter(([, u]) => safe(u)) };
  }
  const safe = u => /^(https?:\/\/|[\w./#?-])/.test(u) && !/^\s*(javascript|data|vbscript):/i.test(u);
  const neighbours = (m, i) => { const [a, b, w] = m.edges, out = []; for (let k = 0; k < a.length; k++) { if (a[k] === i) out.push([b[k], w[k]]); else if (b[k] === i) out.push([a[k], w[k]]); } return out.sort((p, q) => q[1] - p[1]); };
  const keys = m => (m.key == null ? [] : [].concat(m.key)), MANY = 12;
  /** the same thing in the other panels: by the first key both have, by the same place on a shared x, or by a column of the dots that lies near x. Many dots at once come as {mark, lit: [..]} */
  function linked(spec, h) {
    const m = h.mark, out = [];
    const get = getter(spec, h);
    const at = m.group ? (m.kind === 'lines' ? m.x[h.i] : m.cols[h.j]) : null;
    for (const o of spec.marks) {
      const name = keys(m).find(k => keys(o).includes(k)), key = name ? get(name) : null;
      if (key != null) {
        const c = o.columns[name], n = Array.isArray(c) ? c.length : c.at.length, w = Array.isArray(c) ? null : c.words.indexOf(key), I = [];
        for (let i = 0; i < n; i++) if ((w == null ? c[i] === key : c.at[i] === w) && !(o === m && i === (m.kind === 'grid' ? h.j : h.i))) I.push(i);
        if (o.kind === 'points' && I.length > MANY) out.push({ mark: o, lit: I }); else for (const i of I) out.push(o.kind === 'grid' ? { mark: o, i: null, j: i } : { mark: o, i });
      }
      if (o !== m && m.within && o.kind === 'points' && o.columns[m.within[0]]) { const c = o.columns[m.within[0]], I = []; for (let i = 0; i < c.length; i++) if (c[i] != null && Math.abs(c[i] - m.x[h.i]) <= m.within[1]) I.push(i); out.push({ mark: o, lit: I }); }
      if (o !== m && o.within && m.kind === 'points' && m.columns[o.within[0]]) { const v = get(o.within[0]); const [lo, hi] = range(o.x); if (v != null && v >= lo && v <= hi) out.push({ mark: o, i: nearest(o.x, v) }); }
      if (at != null && o !== m && o.group === m.group) { const X = o.kind === 'lines' ? o.x : o.cols, [lo, hi] = range(X); if (at >= lo - 1e-9 && at <= hi + 1e-9) { const k = nearest(X, at); out.push(o.kind === 'lines' ? { mark: o, i: k } : { mark: o, i: null, j: k }); } }
    }
    return out;
  }
  function lookup(spec, name, v, n = 4) { const L = spec.lookups[name]; if (!L) return []; const k = L.x.map((x, i) => [x == null ? Infinity : Math.abs(x - v), i]).filter(q => q[0] < Infinity).sort((a, b) => a[0] - b[0]).slice(0, n).map(q => q[1]); return k.map(i => { const key = col(L.key, i); return { x: L.x[i], key, url: L.url ? fill(L.url, q => (q === 'key' ? key : spec.links[q]), spec.links) : null }; }); }
  function csv(t) { const R = []; let r = [''], q = false; for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (c === '"') { if (t[i + 1] === '"') { r[r.length - 1] += '"'; i++; } else q = false; } else r[r.length - 1] += c; } else if (c === '"') q = true; else if (c === ',') r.push(''); else if (c === '\n') { R.push(r); r = ['']; } else if (c !== '\r') r[r.length - 1] += c; } if (r.length > 1 || r[0]) R.push(r); return { head: R[0] || [], rows: R.slice(1) }; }
  const core = { find, describe, linked, neighbours, lookup, fill, num, csv, getter, safe };
  if (typeof module !== 'undefined' && module.exports) { module.exports = core; return; }

  // ── in the browser ────────────────────────────────────────────────────────────────────────────────────────────
  const el = (t, a = {}, ...kids) => { const e = document.createElement(t); for (const [k, v] of Object.entries(a)) { if (v == null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : v); } e.append(...kids.filter(k => k != null)); return e; };
  const link = (l, u) => el('a', { href: u, target: '_blank', rel: 'noopener' }, l);
  const LF = Object.assign({ texts: {} }, core);
  let tip, drawer, active = null;

  function showTip(d, x, y) {
    tip = tip || document.body.appendChild(el('div', { class: 'lf-tip', role: 'status' }));
    tip.replaceChildren(el('b', {}, d.title), ...d.rows.map(([n, v, c, me]) => el('div', { class: 'r' }, el('span', { style: me ? 'font-weight:700' : null }, ...(c ? [el('i', { style: `background:${c}` })] : []), n), el('span', { style: me ? 'font-weight:700' : null }, v))), ...(d.note ? [el('p', {}, d.note)] : []));
    tip.hidden = false;
    const b = tip.getBoundingClientRect();
    tip.style.left = `${Math.max(6, x + 16 + b.width > innerWidth ? x - b.width - 14 : x + 16)}px`; tip.style.top = `${Math.max(6, Math.min(y + 14, innerHeight - b.height - 6))}px`;
  }
  const hideTip = () => { if (tip) tip.hidden = true; };

  /** one row of a grid, or the lines of a panel, as a small chart */
  function curve(xs, v, low, high, at, value, x_name) {
    const W = 400, H = 150, L = 40, R = 8, T = 8, B = 26, [lo, hi] = range([0, ...range(v), ...range(low || []), ...range(high || [])].filter(Number.isFinite));
    const x0 = xs[0], x1 = xs[xs.length - 1], X = q => L + (q - x0) / (x1 - x0 || 1) * (W - L - R), Y = q => T + (hi - q) / (hi - lo || 1) * (H - T - B);
    const NS = 'http://www.w3.org/2000/svg', s = (t, a, txt) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (txt != null) e.textContent = txt; return e; };
    const at2 = (q, i) => `${X(xs[i]).toFixed(1)} ${Y(q).toFixed(1)}`, path = a => a.map((q, i) => (q == null ? '' : (i && a[i - 1] != null ? 'L' : 'M') + at2(q, i))).join('');
    const g = s('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': 'course of the selected row' });
    if (low && high) for (let i = 0, top = [], bot = []; i <= xs.length; i++) { if (i < xs.length && low[i] != null && high[i] != null) { top.push(at2(high[i], i)); bot.unshift(at2(low[i], i)); } else if (top.length) { g.append(s('polygon', { points: [...top, ...bot].join(' '), fill: '#9ca3af', opacity: .35 })); top = []; bot = []; } }
    g.append(s('line', { x1: L, x2: W - R, y1: Y(0), y2: Y(0), stroke: '#9aa1ac', 'stroke-dasharray': '4 3' }), s('path', { d: path(v), fill: 'none', stroke: '#111827', 'stroke-width': xs.length > 400 ? 1 : 2 }));
    if (at != null) g.append(s('line', { x1: X(xs[at]), x2: X(xs[at]), y1: T, y2: H - B, stroke: '#1d4ed8', 'stroke-width': 1.5 }));
    for (const q of [lo, hi]) g.append(s('text', { x: L - 5, y: Y(q) + 4, 'text-anchor': 'end' }, num(q, '.1f')));
    g.append(s('text', { x: L, y: H - 10 }, num(x0, Number.isInteger(x0) ? '' : '.2f')), s('text', { x: W - R, y: H - 10, 'text-anchor': 'end' }, num(x1, Number.isInteger(x1) ? '' : '.2f')), s('text', { x: (L + W - R) / 2, y: H - 10, 'text-anchor': 'middle' }, x_name || ''));
    return g;
  }

  function table(body, file, label, want) {
    const box = el('div', { class: 'lf-wide' }), note = el('p', { class: 'lf-note' }, 'Loading the table.'), input = el('input', { type: 'search', placeholder: 'Filter rows', 'aria-label': `Filter ${label}` });
    body.append(el('h4', {}, label), input, note, box);
    fetch(file).then(r => { if (!r.ok) throw new Error(`${r.status}`); return r.text(); }).then(t => {
      const { head, rows } = csv(t); let by = -1, up = true; if (want && rows.some(r => r.includes(want))) input.value = want;
      const draw = () => {
        const q = input.value.trim().toLowerCase(); let R = q ? rows.filter(r => r.some(c => c.toLowerCase() === q)) : rows; if (q && !R.length) R = rows.filter(r => r.some(c => c.toLowerCase().includes(q)));
        if (by >= 0) R = [...R].sort((a, b) => { const x = +a[by], y = +b[by], d = Number.isNaN(x) || Number.isNaN(y) ? a[by].localeCompare(b[by]) : x - y; return up ? d : -d; });
        note.replaceChildren(`${R.length.toLocaleString('en-US')} of ${rows.length.toLocaleString('en-US')} rows${R.length > 100 ? ', the first 100 are shown' : ''}. `, el('a', { href: file, download: '' }, 'Download CSV'));
        const cell = c => (c !== '' && !Number.isNaN(+c) && /\.\d{4,}/.test(c) ? String(+(+c).toPrecision(4)) : c);
        box.replaceChildren(el('table', {}, el('thead', {}, el('tr', {}, ...head.map((h, k) => el('th', { scope: 'col', 'aria-sort': k === by ? (up ? 'ascending' : 'descending') : null, onclick: () => { up = by === k ? !up : true; by = k; draw(); } }, h)))), el('tbody', {}, ...R.slice(0, 100).map(r => el('tr', {}, ...r.map(c => el('td', {}, cell(c))))))));
      };
      input.oninput = draw; draw();
    }).catch(e => { note.textContent = `The table could not be loaded (${e.message}).`; });
  }

  /** find a dot, row or place by its words and open it: the way in without a mouse */
  function finder(F, m) {
    const n = (m.kind === 'grid' ? m.names : m.kind === 'areas' ? m.boxes : m.x).length, cols = m.kind === 'grid' ? m.cols.length : 1, J = i => (m.kind === 'grid' ? { mark: m, i, j: +(pick && pick.value) || 0 } : m.kind === 'lines' ? { mark: m, i, s: 0 } : { mark: m, i });
    const all = Object.values(m.kind === 'grid' ? {} : m.columns || {}), words = i => (m.kind === 'grid' ? m.names[i] : m.kind === 'lines' ? describe(F.spec, J(i)).title : all.map(c => col(c, i)).join(' '));
    const pick = cols > 1 ? el('select', { 'aria-label': 'Column' }, ...m.cols.map((c, j) => el('option', { value: j }, num(c)))) : null;
    const input = el('input', { type: 'search', placeholder: `Find one of ${n.toLocaleString('en-US')}`, 'aria-label': `Find in panel ${m.panel}` }), list = el('ul', { class: 'lf-find' });
    const draw = () => {
      const q = (input.value || '').trim().toLowerCase(), hits = [];
      for (let i = 0; i < n && hits.length < 8; i++) if ((m.kind !== 'points' || m.x[i] != null) && (!q || words(i).toLowerCase().includes(q))) hits.push(i);
      list.replaceChildren(...hits.map(i => { const d = describe(F.spec, J(i)); return el('li', {}, el('button', { type: 'button', onclick: () => F.select(J(i)) }, m.kind === 'grid' ? m.names[i] : d.title, m.kind !== 'lines' && m.kind !== 'grid' && d.rows[0] ? `, ${d.rows[0][1]}` : '')); }), ...(hits.length ? [] : [el('li', {}, 'Nothing found.')]));
    };
    input.oninput = draw; draw();
    return [input, ...(pick ? [pick] : []), list];
  }

  function openDrawer(F, panel, h) {
    if (!drawer) { drawer = document.body.appendChild(el('aside', { class: 'lf-drawer', 'aria-label': 'Details' })); document.addEventListener('keydown', e => { if (e.key === 'Escape' && !drawer.hidden) LF.close(); }); }
    const spec = F.spec, d = h ? describe(spec, h) : null, body = el('div', { class: 'lf-body', tabindex: '0' });
    const from = drawer.hidden || !active ? document.activeElement : drawer._from;
    drawer._from = from;
    const close = () => { drawer.hidden = true; if (from && from.focus) from.focus({ preventScroll: true }); F.pin = null; F.draw(); document.body.classList.remove('lf-open'); };
    LF.close = close;
    if (active && active !== F) { active.pin = null; active.draw(); }
    active = F;
    const views = {
      ...(d && { Details() {
        const go = el('div', { class: 'lf-go' }, ...d.urls.map(([l, u]) => link(l, u)));
        if (d.urls.length) body.append(go);
        if (d.note) body.append(el('p', {}, d.note));
        if (d.rows.length) body.append(el('dl', {}, ...d.rows.flatMap(([n, v]) => [el('dt', {}, n), el('dd', {}, v)])));
        const m = h.mark;
        if (m.kind === 'grid' && m.values && m.cols.every(c => typeof c === 'number')) body.append(el('h4', {}, `${m.names[h.i]}${m.unit ? `, ${m.unit}` : ''}`), curve(m.cols, m.values[h.i], m.low && m.low[h.i], m.high && m.high[h.i], h.j, m.value, m.x_name));
        if (m.edges) { const N = neighbours(m, h.i), [head, name, w] = m.edge; body.append(el('h4', {}, `${N.length} ${head}`), el('table', {}, el('tbody', {}, ...N.map(([k, v]) => el('tr', { style: 'cursor:pointer', onclick: () => F.select({ mark: m, i: k }) }, el('td', {}, el('button', { class: 'lf-x', style: 'font-size:13px;padding:0;color:#1d4ed8', type: 'button' }, fill(name, q => (q === 'index' ? k : col(m.columns[q], k))))), el('td', { style: 'text-align:right' }, fill(w, () => v))))))); }
        const at = m.kind === 'lines' ? m.x[h.i] : m.cols && m.cols[h.j];
        if (m.lookup) { const L = spec.lookups[m.lookup]; body.append(el('h4', {}, L.label), el('ul', {}, ...lookup(spec, m.lookup, at).map(q => el('li', {}, q.url ? link(q.key, q.url) : q.key, ` (${num(q.x, '.3f')})`)))); }
      } }),
      Panel() { body.append(el('p', {}, panel.about || 'No description yet.')); if (panel.urls.length) body.append(el('div', { class: 'lf-go' }, ...panel.urls.map(([l, u]) => link(l, fill(u, k => spec.links[k], spec.links))))); if (panel.code) body.append(el('h4', {}, 'Drawn by'), el('code', {}, panel.code)); const M = spec.marks.filter(m => m.panel === panel.id); if (M.length) body.append(el('h4', {}, 'Find'), ...M.flatMap(m => finder(F, m))); },
      Methods() { const T = panel.methods.map(k => LF.texts[k]).filter(Boolean); if (!T.length) body.append(el('p', {}, 'There is no Methods text for this panel yet.')); for (const t of T) { const b = el('div'); b.innerHTML = t.html; body.append(el('h4', {}, t.title), ...(t.status ? [el('p', { class: 'lf-note' }, t.status)] : []), b); } },
      Data() { if (!panel.data.length) body.append(el('p', {}, 'No table is attached to this panel.')); const want = h && (h.mark.find || h.mark.key) ? getter(spec, h)(h.mark.find || keys(h.mark)[0]) : h && h.mark.kind === 'grid' ? h.mark.names[h.i] : null; for (const [f, l] of panel.data) table(body, new URL(f, F.base).href, l, want && String(want)); },
    };
    const names = Object.keys(views), tabs = el('div', { class: 'lf-tabs', role: 'tablist' });
    const show = n => { body.replaceChildren(); body.scrollTop = 0; for (const b of tabs.children) b.setAttribute('aria-selected', b.textContent === n); views[n](); };
    tabs.append(...names.map(n => el('button', { type: 'button', role: 'tab', onclick: () => show(n) }, n)));
    drawer.replaceChildren(el('header', {}, el('h3', {}, d ? d.title : `${panel.id}  ${panel.title}`), el('button', { class: 'lf-x', type: 'button', 'aria-label': 'Close', onclick: close }, '×')), tabs, body);
    drawer.hidden = false; document.body.classList.add('lf-open');
    show(d ? 'Details' : 'Panel'); body.focus({ preventScroll: true });
  }

  function mount(host) {
    if (host._lf) return host._lf;
    const F = host._lf = { spec: null, hover: null, pin: null, base: new URL(host.dataset.spec, document.baseURI) }, img = host.querySelector('img'), cv = el('canvas', { 'aria-hidden': 'true' }), g = cv.getContext('2d');
    host.append(cv);
    const S = () => host.clientWidth / F.spec.width;
    F.draw = () => {
      if (!F.spec) return;
      const r = devicePixelRatio || 1, w = host.clientWidth, H = host.clientHeight, s = S();
      if (cv.width !== Math.round(w * r) || cv.height !== Math.round(H * r)) { cv.width = Math.round(w * r); cv.height = Math.round(H * r); }
      g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, H);
      if (F.hover || F.pin) for (const o of linked(F.spec, F.hover || F.pin)) if (o.lit) light(o, s);
      for (const h of [F.pin, F.hover]) if (h) { for (const o of linked(F.spec, h)) if (!o.lit) paint(o, false, s); paint(h, true, s); }
    };
    /** many dots at once: the panel fades, the dots are drawn again in their colour, or kept from the picture when no colour is given */
    const light = ({ mark: m, lit }, s) => {
      const e = m.near, [top, low] = range(m.y), [x, , w] = F.spec.panels.find(p => p.id === m.panel).box, y = top - e, r = e * .3 * s;
      g.fillStyle = 'rgba(255,255,255,.82)'; g.fillRect(x * s, y * s, w * s, (low + e - y) * s);
      if (!m.colour) g.globalCompositeOperation = 'destination-out';
      for (const i of lit) if (m.x[i] != null && m.y[i] != null) { g.fillStyle = m.colour ? col(m.colour, i) : '#000'; g.beginPath(); g.arc(m.x[i] * s, m.y[i] * s, r, 0, 7); g.fill(); }
      g.globalCompositeOperation = 'source-over';
    };
    const ring = (x, y, q, c, lw) => { g.beginPath(); g.arc(x, y, q, 0, 7); g.lineWidth = lw + 2; g.strokeStyle = '#fff'; g.stroke(); g.lineWidth = lw; g.strokeStyle = c; g.stroke(); };
    const rect = (b, s, lw) => { g.lineWidth = lw + 2; g.strokeStyle = 'rgba(255,255,255,.9)'; g.strokeRect(b[0] * s, b[1] * s, b[2] * s, b[3] * s); g.lineWidth = lw; g.strokeStyle = '#111827'; g.strokeRect(b[0] * s, b[1] * s, b[2] * s, b[3] * s); };
    function paint(h, main, s) {
      const m = h.mark;
      if (m.kind === 'points') {
        if (m.x[h.i] == null) return;
        if (main && m.edges) for (const [k] of neighbours(m, h.i)) { if (m.x[k] == null) continue; g.beginPath(); g.moveTo(m.x[h.i] * s, m.y[h.i] * s); g.lineTo(m.x[k] * s, m.y[k] * s); g.lineWidth = 3; g.strokeStyle = '#f59e0b'; g.stroke(); ring(m.x[k] * s, m.y[k] * s, 5, '#111827', 1.5); }
        ring(m.x[h.i] * s, m.y[h.i] * s, main ? 8 : 6, main ? '#111827' : '#d97706', main ? 2.5 : 2);
      } else if (m.kind === 'areas') rect(m.boxes[h.i], s, main ? 2 : 1.5);
      else if (m.kind === 'grid') {
        const [x, y, w, H] = m.box, c = w / m.cols.length, r = H / m.names.length, X = (x + (h.j + .5) * c) * s;
        g.beginPath(); g.moveTo(X, y * s); g.lineTo(X, (y + H) * s); g.lineWidth = 1.5; g.strokeStyle = '#111827'; g.stroke();
        if (h.i != null) rect([x, y + h.i * r, w, r], s, 1.5);
      } else {
        const X = m.px[h.i] * s, [, y, , H] = m.box;
        g.beginPath(); g.moveTo(X, y * s); g.lineTo(X, (y + H) * s); g.lineWidth = 1.2; g.strokeStyle = '#111827'; g.stroke();
        m.py.forEach((p, k) => { if (p[h.i] == null) return; g.beginPath(); g.arc(X, p[h.i] * s, main && k === h.s ? 5 : 3.5, 0, 7); g.fillStyle = m.series[k].colour; g.fill(); g.lineWidth = 1.5; g.strokeStyle = '#fff'; g.stroke(); });
      }
    }
    F.select = h => { F.pin = h; F.hover = null; F.draw(); hideTip(); openDrawer(F, F.spec.panels.find(p => p.id === h.mark.panel), h); };
    const place = e => { const b = host.getBoundingClientRect(), s = b.width / F.spec.width; return [(e.clientX - b.left) / s, (e.clientY - b.top) / s]; };
    const same = (a, b) => a === b || (a && b && a.mark === b.mark && a.i === b.i && a.j === b.j && a.s === b.s);
    fetch(F.base).then(r => r.json()).then(spec => {
      F.spec = spec;
      for (const p of spec.panels) { const c = el('button', { class: 'lf-chip', type: 'button', style: `left:${(p.box[0] + p.box[2]) / spec.width * 100}%;top:${p.box[1] / spec.height * 100}%`, 'aria-label': `About panel ${p.id}, ${p.title}`, onclick: e => { e.stopPropagation(); F.pin = null; F.draw(); openDrawer(F, p, null); } }, 'About'); p._chip = c; host.append(c); }
      host.addEventListener('pointermove', e => {
        if (e.pointerType === 'touch' || (e.target.closest && e.target.closest('.lf-chip'))) return;
        const [x, y] = place(e), h = find(spec, x, y);
        for (const p of spec.panels) p._chip.classList.toggle('show', inside(p.box, x, y));
        if (!same(h, F.hover)) { F.hover = h; F.draw(); host.classList.toggle('on-mark', !!h); }
        if (h) showTip(describe(spec, h), e.clientX, e.clientY); else hideTip();
      });
      host.addEventListener('pointerleave', () => { F.hover = null; F.draw(); hideTip(); for (const p of spec.panels) p._chip.classList.remove('show'); });
      host.addEventListener('click', e => { const [x, y] = place(e), h = find(spec, x, y); if (h) F.select(h); });
      new ResizeObserver(F.draw).observe(host); host.dataset.ready = '1';
    }).catch(e => { console.error('livefig', host.dataset.spec, e); });
    return F;
  }
  LF.mount = mount;
  LF.mountAll = (where = document) => { const io = new IntersectionObserver(E => { for (const e of E) if (e.isIntersecting) { io.unobserve(e.target); mount(e.target); } }, { rootMargin: '600px' }); where.querySelectorAll('.livefig').forEach(h => io.observe(h)); };
  root.LiveFig = LF;
})(typeof window !== 'undefined' ? window : globalThis);
