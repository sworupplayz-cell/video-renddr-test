// Frames out of a headless Chromium, straight into ffmpeg. Same idea as the repo's zach-d-films
// renderer, but writing tmp/frames so a CI job can make a contact sheet before encoding.
//
//   node tools/render.mjs stills 1.5,6.8,14 stills [--subs]   -> PNG stills
//   node tools/render.mjs frames [fps] [from] [to]             -> tmp/frames/f_00000.png ...
//   node tools/render.mjs video out.mp4 [fps] [from] [to]      -> silent H.264 (ffmpeg on PATH)
import { chromium } from 'playwright';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const types = {
  '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.woff2': 'font/woff2', '.png': 'image/png', '.wav': 'audio/wav', '.m4a': 'audio/mp4',
};
const server = http.createServer((req, res) => {
  let p;
  try { p = path.resolve(ROOT, '.' + path.posix.normalize('/' + decodeURIComponent(req.url.split('?')[0]))); }
  catch { res.writeHead(400); res.end(); return; }
  if (p.includes('\0') || (p !== ROOT && !p.startsWith(ROOT + path.sep))) { res.writeHead(403); res.end(); return; }
  fs.readFile(p, (e, d) => {
    if (e) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' });
    res.end(d);
  });
}).listen(0, '127.0.0.1');
if (!server.listening) await new Promise((ok, fail) => { server.once('listening', ok); server.once('error', fail); });
const port = server.address().port;

// GL=swiftshader forces software WebGL; GL=egl tries the GPU (GitHub runners can use it)
const HEADLESS = process.env.HEADED ? false : true;
const GL = process.env.GL === 'swiftshader'
  ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']
  : process.env.GL === 'egl' ? ['--use-gl=angle', '--use-angle=gl-egl'] : ['--enable-gpu'];
// HEADED=1 runs the full Chromium (not the headless shell): some GPU/driver paths only exist there
const browser = await chromium.launch({ headless: HEADLESS, args: [...GL, '--ignore-gpu-blocklist', '--disable-dev-shm-usage'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
const pageErrors = [];
page.on('console', (m) => {
  if (m.type() === 'error' || m.type() === 'warning') {
    const loc = m.location();
    console.log('[page]', m.text(), loc && loc.url ? `(${loc.url.split('/').pop()}:${loc.lineNumber})` : '');
  }
});
page.on('pageerror', (e) => { pageErrors.push(e); console.log('[pageerror]', e.message, '\n', e.stack || ''); });
page.on('requestfailed', (r) => console.log('[requestfailed]', r.url(), r.failure()?.errorText));
await page.goto(`http://127.0.0.1:${port}/index.html?render=1`);
await page.waitForFunction(() => window.renderAt && window.ready);
await page.evaluate(() => window.ready);

const [mode, a, b, c, d] = process.argv.slice(2);
const shot = () => page.screenshot({ clip: { x: 0, y: 0, width: 1080, height: 1920 }, type: 'png' });

if (mode === 'stills') {
  const out = b || 'stills';
  const withSubs = process.argv.includes('--subs');
  if (withSubs) await page.evaluate(() => document.body.classList.add('subs'));
  fs.mkdirSync(out, { recursive: true });
  for (const t of a.split(',').map(Number)) {
    const t0 = Date.now();
    await page.evaluate((t) => window.renderAt(t), t);
    fs.writeFileSync(path.join(out, `t_${t.toFixed(2)}.png`), await shot());
    console.log('still', t, Date.now() - t0, 'ms');
  }
} else if (mode === 'frames') {
  // from/to are SECONDS (the workflow computes them from frame numbers). Explicit NaN/0 handling:
  // `Number(c || dur)` silently turned a legitimate 0 into the whole film, which let every chunk
  // of a long render write the opening seconds and the stitch then assembled eight copies of it.
  const fps = Number(a || 30);
  const dur = await page.evaluate(() => window.DURATION);
  const parse = (v, dflt) => {
    if (v === undefined || v === '' || v === null) return dflt;
    const x = Number(v);
    return Number.isFinite(x) ? x : dflt;
  };
  // Chunks are cut on frame numbers, so accept frame numbers: `f` and `t` carry them through
  // exactly. Seconds (the old form) round-trip through a 3-decimal string and lose a frame at
  // boundaries like 469/30, which left a hole at 468, 585, 702... in an eight-chunk render.
  const frameArg = (v, dflt) => {
    if (v === undefined || v === null) return dflt;
    const m = /^f(\d+)$/.exec(String(v));
    if (m) return Number(m[1]);
    const x = parse(v, NaN);
    return Number.isFinite(x) ? Math.round(x * fps) : dflt;
  };
  const n0 = Math.max(0, frameArg(b, 0));
  const n1 = Math.min(frameArg(c, Math.round(dur * fps)), Math.round(dur * fps));
  if (!(n1 > n0)) {
    console.log(`frames: empty window ${n0}..${n1} (duration ${dur})`);
    await browser.close(); server.close();
    process.exit(1);
  }
  console.log(`frames ${n0}..${n1 - 1} (${((n1 - n0) / fps).toFixed(2)} s of ${dur.toFixed(2)} s)`);
  const dir = path.join(ROOT, 'tmp', 'frames');
  fs.mkdirSync(dir, { recursive: true });
  const T0 = Date.now();
  for (let n = n0; n < n1; n++) {
    const p = path.join(dir, `f_${String(n).padStart(5, '0')}.png`);
    if (fs.existsSync(p) && fs.statSync(p).size > 0) continue;   // resumable
    await page.evaluate((t) => window.renderAt(t), n / fps);
    fs.writeFileSync(p, await shot());
    if (n % 30 === 0) console.log(`frame ${n}/${n1} ${((Date.now() - T0) / (n - n0 + 1)).toFixed(0)} ms/frame`);
  }
  console.log(`frames ${n0}..${n1 - 1} done in ${((Date.now() - T0) / 1000).toFixed(1)} s`);
} else if (mode === 'video') {
  const fps = Number(b || 30), dur = await page.evaluate(() => window.DURATION);
  const from = Number(c === undefined || c === '' ? 0 : c);
  const to = Math.min(Number(d === undefined || d === '' ? dur : d), dur);
  const n0 = Math.round(from * fps), n1 = Math.floor(to * fps);
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', a], { stdio: ['pipe', 'inherit', 'inherit'] });
  const T0 = Date.now();
  for (let n = n0; n < n1; n++) {
    await page.evaluate((t) => window.renderAt(t), n / fps);
    const buf = await shot();
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (n % 30 === 0) console.log(`frame ${n}/${n1} ${((Date.now() - T0) / (n - n0 + 1)).toFixed(0)} ms/frame`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
} else if (mode === 'shots') {
  // one JPEG per shot at a chosen fraction inside it: enough to judge an edit, small enough to
  // put on screen in Colab. fracs: "0.35,0.8"; shots: "1,3,5" (default: all)
  const timing = JSON.parse(fs.readFileSync(path.join(ROOT, 'tools', 'timing.json'), 'utf8'));
  const fracs = (a || '0.35,0.8').split(',').map(Number);
  const want = b ? b.split(',').map(Number) : timing.shots.map((_, i) => i + 1);
  const out = c || 'stills';
  fs.mkdirSync(out, { recursive: true });
  for (const n of want) {
    const sh = timing.shots[n - 1];
    if (!sh) continue;
    for (const f of fracs) {
      const t = +(sh.start + (sh.end - sh.start) * f).toFixed(2);
      await page.evaluate((t) => window.renderAt(t), t);
      fs.writeFileSync(path.join(out, `shot${String(n).padStart(2, '0')}_${t.toFixed(2)}.jpg`),
        await page.screenshot({ clip: { x: 0, y: 0, width: 1080, height: 1920 }, type: 'jpeg', quality: 62 }));
      console.log('shot', n, 't', t);
    }
  }
} else {
  console.log('usage: node tools/render.mjs stills <t,t,...> <outdir> [--subs] | frames [fps] [from] [to] | video <out.mp4> [fps] [from] [to]');
}
await browser.close();
server.close();
if (pageErrors.length) {
  console.log(`${pageErrors.length} page error(s)`);
  process.exit(1);
}
