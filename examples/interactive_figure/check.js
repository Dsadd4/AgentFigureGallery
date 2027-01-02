// node check.js: every mark of the example is found where it lies, its text has no gaps, its links are valid. No browser needed.
const fs = require('fs'), path = require('path'), core = require('../../agentfiguregallery/interactive_assets/livefig.js');
const spec = JSON.parse(fs.readFileSync(path.join(__dirname, 'output/figure.live.json'), 'utf8')); let n = 0; const bad = [];
for (const m of spec.marks) {
  const at = m.kind === 'points' ? m.x.map((x, i) => [x, m.y[i], i]) : m.kind === 'areas' ? m.boxes.map((b, i) => [b[0] + b[2] / 2, b[1] + b[3] / 2, i]) : m.kind === 'grid' ? m.names.flatMap((_, r) => m.cols.map((_, c) => [m.box[0] + (c + .5) * m.box[2] / m.cols.length, m.box[1] + (r + .5) * m.box[3] / m.names.length, r, c])) : m.px.map((x, i) => [x, m.box[1] + m.box[3] / 2, i]);
  for (const [x, y, i, j] of at) {
    n++; const h = core.find(spec, x, y);
    if (!h || h.mark !== m || (h.i !== i && !(m.kind === 'points' && m.x[h.i] === x && m.y[h.i] === y)) || (j != null && h.j !== j)) { bad.push(`${m.panel} ${m.kind} ${i}: not found at its place`); continue; }
    const d = core.describe(spec, h); if (/undefined|NaN|null|\{/.test(JSON.stringify([d.title, d.rows.map(r => r.slice(0, 2)), d.urls]))) bad.push(`${m.panel} ${i}: ${JSON.stringify(d)}`);
    for (const [, u] of d.urls) new URL(u);
  }
}
if (core.fill('{v}?id={s}', k => ({ v: 'https://example.org', s: 'a b&c' }[k]), { v: 1 }) !== 'https://example.org?id=a%20b%26c') bad.push('words in an address are not encoded');
const mark = (p, k) => spec.marks.find(m => m.panel === p && m.kind === k), lit = h => core.linked(spec, h).filter(o => o.lit);      // what lights up in the two maps
const net = mark('d', 'points'), grid = mark('c', 'grid'), curves = mark('e', 'lines');
net.columns.type.forEach((t, i) => { for (const L of [lit({ mark: net, i }), lit({ mark: grid, i: 0, j: i })]) if (L.length !== 2 || L.some(o => o.lit.length !== net.columns.cells[i])) bad.push(`${t}: wrong cells light up`); });
curves.x.forEach((x, i) => { const L = lit({ mark: curves, i }); if (L.length !== 2 || L.some(o => o.lit.length !== o.mark.columns.genes.filter(v => Math.abs(v - x) <= 50).length)) bad.push(`${x} genes: wrong cells light up`); });
const near = core.lookup({ links: {}, lookups: { s: { x: [null, 1, 3], key: ['none', 'one', 'three'] } } }, 's', 0);                // entries without a value are never offered
if (near.map(q => q.key).join() !== 'one,three') bad.push('a missing value is offered as nearest');
if (core.safe('javascript:alert(1)')) bad.push('unsafe address accepted');
console.log(`${n} marks checked, ${bad.length} problems`); bad.slice(0, 10).forEach(b => console.log(b)); process.exit(bad.length ? 1 : 0);
