// Data-layer text audit — catches text-on-text overlaps, text leaving the safe area, text smaller than
// spec, and leftover "ghost" text after a transition WITHOUT decoding pixels (~milliseconds per check).
// Hooks CanvasRenderingContext2D.fillText (main canvas) and reads DOM text nodes' getBoundingClientRect().
// usage:
//   node text_audit.mjs PROJECT_DIR [--page index.html] [--times 2.2,8.5,33] [--step 1]
//     [--min-size 24] [--safe 24] [--min-alpha 0.25] [--allow "textA|textB,textC|textD"]
//     [--forbid "title part,30.0,46.0; caption snippet,40.0,46.0"]   (text containing substring must be gone)
//     [--ignore-dom "#player,.hud"]   (skip that DOM text entirely; data-audit-ignore is always skipped)
//     [--out build/text_audit.json] [--warn-only]
// Notes:
//  - Canvas 2D text drawn with ctx.fillText / ctx.fillText on the main <canvas> is captured.
//  - Same string drawn twice at identical coordinates is ignored (glow passes); different strings overlapping >12% are flagged.
//  - Coexists with pure-canvas code and HTML/CSS layouts; do not combine DOM overlays positioned over text labels unintentionally.
import path from 'node:path';
import fs from 'node:fs';
import http from 'node:http';
import { createRequire } from 'node:module';

const argv = process.argv.slice(2);
const dir = path.resolve(argv[0] || '.');
const opt = (k, d) => { const i = argv.indexOf('--' + k); return i < 0 ? d : (argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : true); };
const pageName = opt('page', 'index.html');
const minSize = +opt('min-size', 24), safe = +opt('safe', 24), minAlpha = +opt('min-alpha', 0.25);
const allow = opt('allow', '') ? String(opt('allow', '')).split(',').filter(Boolean).map(s => s.split('|')) : [];
const forbid = opt('forbid', '') ? String(opt('forbid', '')).split(';').filter(Boolean).map(s => { const [sub, a, b] = s.split(','); return { sub, a: +a, b: +b }; }) : [];
const outJson = opt('out', null), warnOnly = argv.includes('--warn-only');
// Skip chrome that is not part of the film: any element marked data-audit-ignore, plus --ignore-dom selectors.
const ignoreDom = opt('ignore-dom', '') ? String(opt('ignore-dom', '')).split(',').map(s => s.trim()).filter(Boolean) : [];

const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.ttf': 'font/ttf', '.woff2': 'font/woff2' };
const server = http.createServer((rq, rs) => {
  const p = path.join(dir, decodeURIComponent(rq.url.split('?')[0]));
  if (!p.startsWith(dir) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': types[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(rs);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));

const req = createRequire(path.join(dir, 'package.json'));
let chromium;
try { chromium = req('playwright').chromium; } catch { chromium = (await import('playwright')).chromium; }
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
await page.addInitScript(() => {
  window.__boxes = []; window.__rec = false;
  const orig = CanvasRenderingContext2D.prototype.fillText;
  CanvasRenderingContext2D.prototype.fillText = function (s, x, y, maxW) {
    if (window.__rec) {
      try {
        const m = this.measureText(String(s));
        const fs = (this.font.match(/(\d+(?:\.\d+)?)px/) || [])[1];
        const w = maxW !== undefined ? Math.min(maxW, m.width) : m.width, sz = fs ? +fs : 16;
        const asc = m.actualBoundingBoxAscent || sz * 0.85, desc = m.actualBoundingBoxDescent || sz * 0.25;
        let bx = x;
        if (this.textAlign === 'right' || this.textAlign === 'end') bx = x - w;
        else if (this.textAlign === 'center') bx = x - w / 2;
        let by = y - asc; const bh = asc + desc;
        if (this.textBaseline === 'middle') by = y - bh / 2;
        else if (this.textBaseline === 'top') by = y;
        else if (this.textBaseline === 'bottom') by = y - bh;
        window.__boxes.push({ text: String(s), x: bx, y: by, w, h: bh, size: sz, alpha: this.globalAlpha });
      } catch (e) {}
    }
    return orig.call(this, s, x, y, maxW);
  };
});
await page.goto(`http://127.0.0.1:${server.address().port}/${pageName}`);
await page.waitForFunction(() => window.READY === true && typeof window.seek === 'function', null, { timeout: 120000 });
const W = +opt('w', 1920), H = +opt('h', 1080);
const dur = +(await page.evaluate(() => window.DUR || 0)) || 1;
const times = opt('times', null) ? String(opt('times', '')).split(',').map(Number) : (() => {
  const st = +opt('step', 1), a = [];
  for (let t = 0.5; t < dur - 0.05; t += st) a.push(+t.toFixed(3));
  return a;
})();

const collect = async t => {
  const r = await page.evaluate(async ([tt, ignore]) => {
    window.__boxes = []; window.__rec = true;
    await window.seek(tt);
    window.__rec = false;
    const dom = [];
    for (const el of document.body.querySelectorAll('*')) {
      if (['SCRIPT', 'STYLE', 'CANVAS'].includes(el.tagName)) continue;
      if (el.hasAttribute('data-audit-ignore') || el.closest('[data-audit-ignore]')) continue;
      if (ignore.length && ignore.some(sel => { try { return el.matches(sel) || el.closest(sel); } catch { return false; } })) continue;
      const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join('');
      if (!own) continue;
      const st = getComputedStyle(el), b = el.getBoundingClientRect();
      if (st.visibility === 'hidden' || st.display === 'none' || +st.opacity === 0 || b.width === 0) continue;
      dom.push({ text: own, x: b.left, y: b.top, w: b.width, h: b.height, size: parseFloat(st.fontSize), alpha: +st.opacity, dom: true });
    }
    return { boxes: window.__boxes, dom, w: innerWidth, h: innerHeight };
  }, [t, ignoreDom]);

  const issues = [];
  const items = [...r.boxes.filter(b => b.alpha >= minAlpha), ...r.dom.filter(b => b.alpha >= minAlpha)];
  for (const b of items) {
    if (b.size < minSize) issues.push({ kind: 'small', text: b.text.slice(0, 24), detail: `${b.size.toFixed(1)}px < ${minSize}px` });
    const right = b.x + b.w, bottom = b.y + b.h;
    if (b.x < safe || b.y < safe || right > r.w - safe || bottom > r.h - safe)
      issues.push({ kind: 'bounds', text: b.text.slice(0, 24), detail: `box (${b.x.toFixed(0)},${b.y.toFixed(0)},${right.toFixed(0)},${bottom.toFixed(0)}) outside margin ${safe}` });
  }
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    const a = items[i], b = items[j];
    if (a.text === b.text && Math.abs(a.x - b.x) < 3 && Math.abs(a.y - b.y) < 3) continue;   // intentional double-strike/glow
    if (allow.some(([x, y]) => (a.text.includes(x) && b.text.includes(y)) || (a.text.includes(y) && b.text.includes(x)))) continue;
    const iw = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x), ih = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
    if (iw < 10 || ih < 10) continue;
    const ov = (iw * ih) / Math.min(a.w * a.h, b.w * b.h);
    issues.push({ kind: 'overlap', text: `${a.text.slice(0, 20)} × ${b.text.slice(0, 20)}`, detail: `intersect ${iw.toFixed(0)}x${ih.toFixed(0)}px (${(ov * 100).toFixed(0)}% of smaller box)` });
  }
  for (const f of forbid) if (t >= f.a && t <= f.b) for (const b of items)
    if (b.text.includes(f.sub)) issues.push({ kind: 'forbidden', text: b.text.slice(0, 24), detail: `visible in [${f.a}, ${f.b}]` });
  return { t, nText: items.length, issues };
};

const results = [];
for (const t of times) {
  const r = await collect(t);
  results.push(r);
  if (r.issues.length) console.log(`t=${t.toFixed(2)}s  (${r.nText} texts)  ` + r.issues.map(i => `[${i.kind}] ${i.text} (${i.detail})`).join('  '));
}
await browser.close(); server.close();
const bad = results.filter(r => r.issues.length);
console.log(`checked ${results.length} timestamps: ${bad.length} with issues, ${results.length - bad.length} clean`);
if (outJson) { fs.mkdirSync(path.dirname(path.resolve(dir, outJson)), { recursive: true }); fs.writeFileSync(path.resolve(dir, outJson), JSON.stringify(results, null, 1)); console.log(`wrote ${outJson}`); }
process.exit(bad.length && !warnOnly ? 1 : 0);
