#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { spawn, execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

// Use the bundled Amazon Linux compatibility libraries so the packaged Chromium
// also runs on Debian/Ubuntu runners, not just in AWS Lambda.
process.env.AWS_EXECUTION_ENV ??= 'AWS_Lambda_nodejs22.x';
const staleChromium=path.join(os.tmpdir(),'chromium');
const bundledLib=path.join(os.tmpdir(),'al2023','lib','libnspr4.so');
if(fs.existsSync(staleChromium)&&!fs.existsSync(bundledLib)) fs.rmSync(staleChromium,{force:true});
const chromium=(await import('@sparticuz/chromium')).default;

const HERE=path.dirname(fileURLToPath(import.meta.url));
const ROOT=path.resolve(HERE,'../..');
const FPS=30, DURATION=38.92, TOTAL=Math.ceil(FPS*DURATION), W=1080, H=1920;
const argv=process.argv.slice(2);
function arg(name, fallback) { const i=argv.indexOf(name); return i<0?fallback:argv[i+1]; }
const start=Number(arg('--start-frame','0'));
const end=Number(arg('--end-frame',String(TOTAL)));
const out=path.resolve(arg('--out',path.join(HERE,'rendered/chunk.mp4')));
const crf=arg('--crf','18'), preset=arg('--preset','veryfast');
if(!Number.isInteger(start)||!Number.isInteger(end)||start<0||end<=start||end>TOTAL) {
  console.error(`Frame range must be 0 <= start < end <= ${TOTAL}`); process.exit(2);
}

const bundle=path.join(os.tmpdir(),`tailbone-scene-${process.pid}.js`);
const esbuild=path.join(HERE,'node_modules/.bin/esbuild');
execFileSync(esbuild,[path.join(HERE,'scene.js'),'--bundle','--format=iife','--global-name=TailboneScene',`--outfile=${bundle}`],{stdio:'inherit'});
const html=fs.readFileSync(path.join(HERE,'index.html'));
const subtitles=fs.readFileSync(path.join(HERE,'subtitles.srt'));
const server=http.createServer((req,res)=>{
  const pathname=new URL(req.url,'http://127.0.0.1').pathname;
  if(pathname==='/') { res.writeHead(200,{'content-type':'text/html; charset=utf-8'});res.end(html);return; }
  if(pathname==='/bundle.js') { res.writeHead(200,{'content-type':'text/javascript'});fs.createReadStream(bundle).pipe(res);return; }
  if(pathname==='/subtitles.srt') { res.writeHead(200,{'content-type':'text/plain; charset=utf-8'});res.end(subtitles);return; }
  res.writeHead(404);res.end('not found');
});

let browser, ff;
const cleanup=async()=>{
  if(browser) await browser.close().catch(()=>{});
  if(server.listening) await new Promise(resolve=>server.close(resolve));
  try { fs.unlinkSync(bundle); } catch {}
};
process.on('SIGINT',async()=>{await cleanup();process.exit(130);});
process.on('SIGTERM',async()=>{await cleanup();process.exit(143);});
try {
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const port=server.address().port;
  chromium.setGraphicsMode=true;
  const executablePath=await chromium.executablePath();
  browser=await puppeteer.launch({executablePath,args:[...chromium.args,'--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader'],headless:true,defaultViewport:{width:W,height:H,deviceScaleFactor:1}});
  const page=await browser.newPage({viewport:{width:W,height:H},deviceScaleFactor:1});
  page.on('console',msg=>{if(msg.type()==='error') console.error('browser:',msg.text());});
  page.on('pageerror',err=>console.error('page error:',err.message));
  await page.goto(`http://127.0.0.1:${port}/`,{waitUntil:'load'});
  await page.waitForFunction(()=>window.__tailboneReady===true,{timeout:60000});
  const webgl=await page.evaluate(()=>Boolean(document.querySelector('canvas')?.getContext('webgl2')));
  if(!webgl) throw new Error('Chromium did not create a WebGL2 context; SwiftShader is required for 3D rendering.');
  fs.mkdirSync(path.dirname(out),{recursive:true});
  // Reuse the portable FFmpeg binary bundled by imageio-ffmpeg, including on Actions runners.
  const python=process.env.PYTHON||'python3';
  const ffmpegBin=execFileSync(python,['-c','import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())'],{encoding:'utf8'}).trim();
  execFileSync(ffmpegBin,['-version'],{stdio:'ignore'});
  ff=spawn(ffmpegBin,['-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','mjpeg','-framerate',String(FPS),'-i','pipe:0','-frames:v',String(end-start),'-an','-c:v','libx264','-preset',preset,'-crf',String(crf),'-pix_fmt','yuv420p','-movflags','+faststart',out],{stdio:['pipe','ignore','inherit']});
  const ffExit=new Promise((resolve,reject)=>{ff.on('error',reject);ff.on('close',code=>code===0?resolve():reject(new Error(`ffmpeg exited with status ${code}`)));});
  for(let f=start;f<end;f++) {
    await page.evaluate(t=>window.__tailboneFrame(t),f/FPS);
    const frame=await page.screenshot({type:'jpeg',quality:96,captureBeyondViewport:false});
    if(!ff.stdin.write(frame)) await new Promise(resolve=>ff.stdin.once('drain',resolve));
    if((f-start)%30===0) console.log(`frame ${f}/${end}`);
  }
  ff.stdin.end();
  await ffExit;
  console.log(`Wrote ${out} (${end-start} frames, 1080x1920 @ 30fps)`);
} catch(err) {
  console.error(err?.stack||String(err));
  if(ff&&!ff.killed) ff.kill('SIGTERM');
  process.exitCode=1;
} finally { await cleanup(); }
