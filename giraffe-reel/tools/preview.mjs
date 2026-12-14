import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// a tiny static server for a live look at the reel in the sandbox preview
//   node tools/preview.mjs [port]      -> http://0.0.0.0:<port>/index.html
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PORT = Number(process.argv[2] || 8099);
const types = {
  '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.woff2': 'font/woff2', '.png': 'image/png', '.jpg': 'image/jpeg', '.wav': 'audio/wav', '.m4a': 'audio/mp4',
};
http.createServer((req, res) => {
  let p;
  try { p = path.resolve(ROOT, '.' + path.posix.normalize('/' + decodeURIComponent(req.url.split('?')[0]))); }
  catch { res.writeHead(400); res.end(); return; }
  if (p !== ROOT && !p.startsWith(ROOT + path.sep)) { res.writeHead(403); res.end(); return; }
  // the page asks for ./vendor and ./fonts and ./src; three.js also lives in node_modules
  const alts = [p, p.replace(path.join(ROOT, 'vendor', 'three'), path.join(ROOT, 'node_modules', 'three', 'build').replace(/build$/, ''))];
  const pick = alts.find((f) => fs.existsSync(f) && fs.statSync(f).isFile()) || alts[0];
  fs.readFile(pick, (e, d) => {
    if (e) { res.writeHead(404); res.end('not found: ' + req.url); return; }
    res.writeHead(200, { 'content-type': types[path.extname(pick)] || 'application/octet-stream' });
    res.end(d);
  });
}).listen(PORT, '0.0.0.0', () => console.log(`preview on http://0.0.0.0:${PORT}/index.html (click to play)`));
