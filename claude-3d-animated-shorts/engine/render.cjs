// node render.cjs [out.mp4] [w] [h] [fps] [still-seconds...]
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const puppeteer = require('puppeteer-core');
const { once } = require('node:events');
const { pipeline } = require('node:stream/promises');
const ROOT = __dirname, [, , OUT = 'out/preview.mp4', w = '960', h = '540', fps = '24', ...stills] = process.argv;
// CHUNK=first:last renders only that range of frames (offsets inside the requested window,
// 0…DUR*fps). CI gives each job a window with &t0=&dur= and a CHUNK that covers it, so several
// machines can render one film and the parts concatenate.
const [CHUNK_START, CHUNK_END] = (process.env.CHUNK || '').split(':').map(n => (n === '' || n === undefined ? null : +n));
const CHUNKED = CHUNK_START !== null && CHUNK_END !== null && Number.isFinite(CHUNK_START) && Number.isFinite(CHUNK_END);
const FPSN = +process.env.OUT_FPS || +fps;
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const local = path.join(ROOT, '..', '.cache', 'chromium');
const bundledChrome = path.join(local, 'chromium');
const CHROME = process.env.CHROME || ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium', bundledChrome].find(fs.existsSync);
const localFFmpeg = path.join(ROOT, '..', '.venv', 'bin', 'ffmpeg');
const FFMPEG = process.env.FFMPEG || (fs.existsSync(localFFmpeg) ? localFFmpeg : 'ffmpeg');
const chromeOptions = CHROME === bundledChrome ? {
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  env: { ...process.env, FONTCONFIG_PATH: local, XDG_CACHE_HOME: local, LD_LIBRARY_PATH: path.join(local, 'lib') },
} : { args: process.platform === 'darwin' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : [] };
(async () => {
  if (!CHROME) throw new Error('Set CHROME or run npm run setup first.');
  const srv = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(ROOT + path.sep) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0);
  const port = srv.address().port;
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, ...chromeOptions });
  const page = await browser.newPage(); page.on('requestfailed', r => console.log('FAIL', r.url())); page.on('response', r => { if (r.status() >= 400) console.log('HTTP', r.status(), r.url()); }); page.on('pageerror', e => console.log('PAGE ERROR', e.message)); page.on('console', m => console.log('console:', m.text()));
  await page.goto(`http://127.0.0.1:${port}/${process.env.PAGE || "index.html"}?w=${w}&h=${h}&look=${process.env.LOOK || 'c'}&style=${process.env.STYLE || 'ph'}${process.env.XQ || ''}`); await page.waitForFunction('window.ready', { timeout: 180000 });
  fs.mkdirSync(path.join(ROOT, path.dirname(OUT)), { recursive: true });
  if (stills.length) {
    for (const s of stills) { const d = await page.evaluate(t => window.frame(t), +s); fs.writeFileSync(path.join(ROOT, path.dirname(OUT), `still-${s}.jpg`), Buffer.from(d.split(',')[1], 'base64')); }
  } else {
    const dur = await page.evaluate(() => window.DUR);
    const total = Math.round(dur * FPSN);
    console.log(`window ${total} frames` + (CHUNKED ? `, chunk ${CHUNK_START}-${CHUNK_END}` : ''));
    const first = CHUNKED ? Math.min(CHUNK_START, total) : 0, last = CHUNKED ? Math.min(CHUNK_END, total) : total;
    const n = Math.max(0, last - first), t0 = Date.now();
    const ff = spawn(FFMPEG, ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPSN), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(ROOT, OUT)], { stdio: ['pipe', 'ignore', 'inherit'] });
    async function* frames() {
      for (let f = first; f < last; f++) {
        const d = await page.evaluate(t => window.frame(t), f / FPSN);
        yield Buffer.from(d.split(',')[1], 'base64');
        if ((f - first) % 24 === 0) process.stdout.write(`\r${f - first}/${n}`);
        // one line per frame: CI keeps it, and a crash shows the exact frame it died on
        if (CHUNKED) console.log(`chunk ${first}-${last} of ${total} | frame ${f}`);
      }
    }
    const [[code]] = await Promise.all([once(ff, 'close'), pipeline(frames(), ff.stdin)]);
    if (code !== 0) throw new Error(`FFmpeg exited with code ${code}`);
    console.log(`\n${n} frames in ${((Date.now() - t0) / 1000).toFixed(0)}s -> ${OUT}`);
  }
  await browser.close(); srv.close();
})().catch(e => { console.error(e); process.exit(1); });
