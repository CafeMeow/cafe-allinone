// Capture a deterministic web page to MP4, frame by frame.
// The page must set window.READY = true when loaded and expose window.seek(t) (may return a Promise).
// usage: node capture.mjs PROJECT_DIR [--page index.html] [--fps 30] [--dur 12] [--size 1920x1080]
//                         [--out out/video.mp4] [--start 0] [--frames N] [--selector canvas] [--jpeg [q]]
//                         [--workers N] [--keep-frames]
// Speed tips:
//   --jpeg        PNG screenshots are ~10x slower than JPEG in Playwright (632ms vs 52ms per 1080p frame).
//                 Prefer --jpeg (q95) unless you need lossless intermediates. Encode always emits yuv420p/tv.
//   --workers N   Render with N browser pages in parallel into a temp frame dir, then encode once.
//                 Good when a single page can't saturate the CPU (screenshot encode is per-page).
//   Fix one scene? Re-render only that span (--start/--frames) and losslessly concat segments
//   encoded with identical params:  ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

const argv = process.argv.slice(2);
const dir = path.resolve(argv[0] || '.');
const opt = (k, d) => { const i = argv.indexOf('--' + k); return i < 0 ? d : (argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : true); };
const page_ = opt('page', 'index.html'), fps = +opt('fps', 30), [W, H] = String(opt('size', '1920x1080')).split('x').map(Number);
const out = path.resolve(dir, opt('out', 'out/video.mp4')), sel = opt('selector', null);
const jpegQ = argv.includes('--jpeg') ? (opt('jpeg', 95) === true ? 95 : Math.min(100, Math.max(1, +opt('jpeg', 95) || 95))) : 0;
const workers = Math.max(1, +opt('workers', 1) || 1);
const keepFrames = !!opt('keep-frames', false);

const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml',
  '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff': 'font/woff', '.woff2': 'font/woff2', '.wasm': 'application/wasm' };
const server = http.createServer((req, res) => {
  const p = path.join(dir, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(dir) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/${page_}`;

// Import from the project folder first, so a local node_modules is found.
const { createRequire } = await import('node:module');
const req = createRequire(path.join(dir, 'package.json'));
const load = async name => { try { return req(name); } catch { return import(name); } };
const glArgs = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
let browser, lib;
try { lib = await load('playwright'); } catch { lib = null; }
if (lib) {
  browser = await lib.chromium.launch({ args: glArgs });   // launch errors (missing system libs) surface here
} else {
  const puppeteer = (await load('puppeteer')).default;      // throws if neither is installed
  browser = await puppeteer.launch({ args: glArgs });
}
const errors = [];
const newPage = async () => {
  const page = await browser.newPage(lib ? { viewport: { width: W, height: H }, deviceScaleFactor: 1 } : {});
  if (!lib) await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  await page.waitForFunction(() => window.READY === true && typeof window.seek === 'function', null, { timeout: 120000 });
  return page;
};
const dur = +opt('dur', 0) || await (await newPage()).evaluate(() => window.DUR || 0);
if (!dur) throw new Error('give --dur or set window.DUR');
const start = +opt('start', 0), total = +opt('frames', 0) || Math.round(dur * fps) - start;

fs.mkdirSync(path.dirname(out), { recursive: true });
const t0 = Date.now();

// Encode args shared by both paths. JPEG/PNG pipes decode as full-range RGB -> force tv-range yuv420p.
const ENC = ['-v', 'error', '-y', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-color_range', 'tv',
  '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
  '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', '-an', out];

if (workers === 1) {
  // Single-page pipe mode (original behaviour).
  const page = await newPage();
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
    ...(jpegQ ? ['-vf', 'scale=in_range=pc:out_range=tv:flags=lanczos,format=yuv420p'] : []), ...ENC],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  const target = sel ? await page.$(sel) : page;
  for (let i = start; i < start + total; i++) {
    await page.evaluate(async t => { await window.seek(t); }, i / fps);
    const buf = await target.screenshot(jpegQ ? { type: 'jpeg', quality: jpegQ } : { type: 'png' });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (errors.length) { console.error('page error at frame', i, errors); break; }
    if ((i - start) % (fps * 5) === 0) process.stdout.write(`\rframe ${i - start + 1}/${total}  ${((Date.now() - t0) / (i - start + 1)).toFixed(0)} ms/frame`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await page.close();
} else {
  // Multi-page parallel mode: workers write numbered frames to a temp dir, then one encode pass.
  const frameDir = out.replace(/\.mp4$/, '') + '.frames';
  fs.rmSync(frameDir, { recursive: true, force: true });
  fs.mkdirSync(frameDir, { recursive: true });
  const ext = jpegQ ? 'jpg' : 'png';
  let next = start, done = 0;
  const grab = async () => {
    const page = await newPage();
    const target = sel ? await page.$(sel) : page;
    for (;;) {
      const i = next++;
      if (i >= start + total) break;
      await page.evaluate(async t => { await window.seek(t); }, i / fps);
      const buf = await target.screenshot(jpegQ ? { type: 'jpeg', quality: jpegQ } : { type: 'png' });
      fs.writeFileSync(path.join(frameDir, `f_${String(i).padStart(6, '0')}.${ext}`), buf);
      done++;
      if (errors.length) { console.error('page error at frame', i, errors); break; }
      if (done % (fps * 5) === 0) process.stdout.write(`\rframe ${done}/${total}  ${((Date.now() - t0) / done).toFixed(0)} ms/frame  (${workers} workers)`);
    }
    await page.close();
  };
  await Promise.all(Array.from({ length: workers }, grab));
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2', '-framerate', String(fps),
    '-start_number', String(start), '-i', path.join(frameDir, `f_%06d.${ext}`), ...ENC],
    { stdio: ['ignore', 'inherit', 'inherit'] });
  await new Promise(r => ff.on('close', r));
  if (!keepFrames) fs.rmSync(frameDir, { recursive: true, force: true });
}
await browser.close(); server.close();
console.log(`\nwrote ${out}  (${((Date.now() - t0) / 1000).toFixed(0)}s total)`);
if (errors.length) process.exit(1);
