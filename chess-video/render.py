#!/usr/bin/env python3
"""Render a scene-aligned chunk, or stitch all chunks and master audio."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from graphics import graphic, overlay_label, ROOT, STOCK, FOOTAGE, SPLIT, DYNAMIC, PHOTO_W, PAPER_W, media_for
from timeline import plan, load_timings, chunks, FOOTAGE as FOOTAGE_MODES, STOCK as STOCK_MODES
from captions import write_ass, caption_sprite, CAPTION_WIDTH, CAPTION_HEIGHT, CAPTION_TOP

COLOR_FLAGS=['-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709']


def ffmpeg():
    if os.environ.get('FFMPEG'): return os.environ['FFMPEG']
    return shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()


def run(cmd):
    print(' '.join(map(str,cmd)),flush=True); subprocess.run(list(map(str,cmd)),check=True)


def shot_media(shot: dict, cache: Path) -> tuple[Path,str]:
    mode=shot['mode']; cache.mkdir(parents=True,exist_ok=True)
    if mode in FOOTAGE_MODES:
        p=FOOTAGE/(mode+'.mp4')
        if not p.exists(): raise FileNotFoundError(f'Missing footage {p}; restore the asset manifest first.')
        return p,'video'
    if mode in STOCK_MODES:
        p=STOCK/STOCK_MODES[mode]
        if not p.exists(): raise FileNotFoundError(p)
        return p,'stock'
    if mode in SPLIT or mode in DYNAMIC:
        name=media_for(mode,shot['variant'])[1] if mode in SPLIT else media_for(mode,shot['variant'])
        p=FOOTAGE/(name+'.mp4')
        if not p.exists(): raise FileNotFoundError(f'Missing footage {p}; restore the asset manifest first.')
        return p,'split' if mode in SPLIT else 'dynamic'
    p=cache/f'{mode}-{shot["variant"]}.png'
    if not p.exists() or p.stat().st_mtime < (ROOT/'graphics.py').stat().st_mtime: graphic(mode,shot['variant']).save(p)
    return p,'image'


def overlay_path(shot: dict, cache: Path) -> Path:
    p=cache/f'{shot["mode"]}-{shot["variant"]}-overlay.png'
    if not p.exists() or p.stat().st_mtime < (ROOT/'graphics.py').stat().st_mtime:
        graphic(shot['mode'],shot['variant'],transparent=True).save(p)
    return p


def zoom_filter(frames: int, index: int, kind: str, width=1920, height=1080) -> str:
    if kind=='image': amount=0.012 if index%3==0 else 0.0
    elif kind=='split': amount=0.012 if index%2==0 else 0.0
    else: amount=0.018 if index%2==0 else 0.008
    return f"zoompan=z='1+{amount}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={width}x{height}:fps=30"


def render_shot(shot: dict, out: Path, cache: Path, fps=30, crf=18):
    media,kind=shot_media(shot,cache); frames=shot.get('frames',max(1,round(shot['duration']*fps))); duration=frames/fps
    vf=[]; filters=[]; extra=[]; mode=shot['mode']; idx=shot['index']
    if kind=='image':
        vf += ['scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv',zoom_filter(frames,idx,kind)]
    elif kind=='stock':
        focus=0.82 if mode=='stock_board' and shot.get('variant')==1 else 0.68
        vf += [f'scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos:out_color_matrix=bt709:out_range=tv,crop=1920:1080:(iw-1920)/2:(ih-1080)*{focus}',zoom_filter(frames,idx,'image')]
    elif kind=='split':
        side,name=media_for(mode,shot['variant']); focus=.60 if name in {'levy_face','levy_close','levy_side'} else .52
        vf += ['scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv',f'crop={PHOTO_W}:1080:(iw-{PHOTO_W})*{focus}:0',zoom_filter(frames,idx,kind,PHOTO_W,1080),'setsar=1']
        x=PAPER_W if side=='left' else 0
        filters.append(f'[0:v]{",".join(vf)},pad=1920:1080:{x}:0:color=black[base]')
        ov=overlay_path(shot,cache); extra=['-loop','1','-framerate',str(fps),'-i',str(ov)]
        filters.append('[1:v]format=rgba[paper]'); filters.append('[base][paper]overlay=0:0:format=auto[out]')
    else:
        vf += ['scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv',zoom_filter(frames,idx,kind),'setsar=1']
        if kind=='dynamic':
            filters.append(f'[0:v]{",".join(vf)}[base]'); ov=overlay_path(shot,cache); extra=['-loop','1','-framerate',str(fps),'-i',str(ov)]
            filters.append('[1:v]format=rgba[paper]'); filters.append('[base][paper]overlay=0:0:format=auto[out]')
    if not filters:
        vf += ['setsar=1']
        if shot['transition']=='fade_out': vf += [f'fade=t=out:st={max(0,duration-0.30):.3f}:d=0.30']
    else:
        if shot['transition']=='fade_out': filters[-1]=filters[-1].replace('[out]',f'[beforefade];[beforefade]fade=t=out:st={max(0,duration-0.30):.3f}:d=0.30[out]')
    cmd=[ffmpeg(),'-y','-hide_banner','-loglevel','error','-filter_complex_threads','2']
    if kind in {'image','stock'}: cmd += ['-loop','1','-framerate',str(fps),'-i',str(media)]
    else: cmd += ['-stream_loop','-1','-i',str(media)]
    cmd += extra
    if shot.get('label'):
        overlay=cache/f'label-{shot["index"]}.png'; overlay_label(shot['label']).save(overlay)
        cmd += ['-loop','1','-framerate',str(fps),'-i',str(overlay)]
        if filters:
            filters[-1]=filters[-1].replace('[out]','[prelabel]'); filters.append('[prelabel][2:v]overlay=0:0[out]')
        else:
            filters=[f'[0:v]{",".join(vf)}[base]','[base][1:v]overlay=0:0[out]']
    if filters: cmd += ['-filter_complex',';'.join(filters),'-map','[out]']
    else: cmd += ['-vf',','.join(vf)]
    cmd += ['-frames:v',str(frames),'-an','-r',str(fps),'-c:v','libx264','-preset','veryfast','-crf',str(crf),'-threads','2','-pix_fmt','yuv420p',*COLOR_FLAGS,'-video_track_timescale','15360','-g','60','-keyint_min','60','-sc_threshold','0','-movflags','+faststart',str(out)]
    run(cmd)


def concat(files: list[Path], out: Path):
    out.parent.mkdir(parents=True,exist_ok=True); lst=out.parent/(out.stem+'-concat.txt'); lst.write_text('\n'.join(f"file '{p.resolve()}'" for p in files)+'\n'); run([ffmpeg(),'-y','-hide_banner','-loglevel','error','-f','concat','-safe','0','-i',str(lst),'-c','copy',str(out)])


def render_chunk(index: int, plan_data: dict, out: Path, cache: Path, fps=30, crf=18):
    group=plan_data['chunks'][index]; shot_files=[]
    for sid in group['shots']:
        shot=plan_data['shots'][sid]; path=cache/f'shot-{sid:04d}-{shot["mode"]}-{shot["variant"]}-{shot.get("frames",round(shot["duration"]*fps))}f.mp4'
        media,_=shot_media(shot,cache)
        latest=max(Path(__file__).stat().st_mtime,media.stat().st_mtime,(ROOT/'graphics.py').stat().st_mtime)
        if not path.exists() or path.stat().st_mtime < latest: render_shot(shot,path,cache,fps,crf)
        shot_files.append(path)
    raw=cache/f'chunk-{index:02d}-raw.mp4'; concat(shot_files,raw)
    cues_path=ROOT/'cues.json' if (ROOT/'cues.json').exists() else ROOT/'assets'/'private'/'cues.json'
    cues=json.loads(cues_path.read_text())
    ass=cache/f'captions-{index:02d}.ass'; write_ass(ass,cues,group['start'],group['end'])
    sprite=cache/f'captions-{index:02d}.png'; rows,expr=caption_sprite(sprite,cues,group['start'],group['end'],fps)
    out.parent.mkdir(parents=True,exist_ok=True)
    frames=group.get('frame_end',round(group['end']*fps))-group.get('frame_start',round(group['start']*fps))
    if rows:
        filt=f"[0:v]setpts=PTS-STARTPTS,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[base];[1:v]crop={CAPTION_WIDTH}:{CAPTION_HEIGHT}:0:'{expr}':exact=1[cap];[base][cap]overlay=0:{CAPTION_TOP}:shortest=1:format=auto[out]"
        cmd=[ffmpeg(),'-y','-hide_banner','-loglevel','error','-filter_complex_threads','2','-reinit_filter','0','-i',str(raw),'-loop','1','-framerate',str(fps),'-i',str(sprite),'-filter_complex',filt,'-map','[out]']
    else: cmd=[ffmpeg(),'-y','-hide_banner','-loglevel','error','-i',str(raw)]
    cmd += ['-frames:v',str(frames),'-an','-r',str(fps),'-c:v','libx264','-preset','veryfast','-crf',str(crf),'-threads','2','-pix_fmt','yuv420p',*COLOR_FLAGS,'-video_track_timescale','15360','-g','60','-keyint_min','60','-sc_threshold','0','-movflags','+faststart',str(out)]
    run(cmd)


def stitch(plan_data: dict, chunk_dir: Path, audio: Path, out: Path):
    files=[chunk_dir/f'chunk-{i:02d}.mp4' for i in range(len(plan_data['chunks']))]
    if not all(p.exists() for p in files): raise FileNotFoundError([str(p) for p in files if not p.exists()])
    video=chunk_dir/'video-only.mp4'; concat(files,video); out.parent.mkdir(parents=True,exist_ok=True)
    run([ffmpeg(),'-y','-hide_banner','-loglevel','error','-i',str(video),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart','-t',f'{plan_data["duration"]:.6f}',str(out)])
    run([ffmpeg(),'-v','error','-i',str(out),'-f','null','-'])


def main():
    p=argparse.ArgumentParser(); p.add_argument('--plan',type=Path,default=ROOT/'.cache'/'plan.json'); p.add_argument('--chunk',type=int); p.add_argument('--out',type=Path,default=ROOT/'out'/'chunk.mp4'); p.add_argument('--cache',type=Path,default=ROOT/'.cache'); p.add_argument('--stitch',action='store_true'); p.add_argument('--chunks-dir',type=Path,default=ROOT/'out'); p.add_argument('--audio',type=Path,default=ROOT/'.cache'/'master.wav'); p.add_argument('--crf',type=int,default=18); args=p.parse_args(); data=json.loads(args.plan.read_text())
    if args.stitch: stitch(data,args.chunks_dir,args.audio,args.out)
    elif args.chunk is not None: render_chunk(args.chunk,data,args.out,args.cache,30,args.crf)
    else: raise SystemExit('Use --chunk N or --stitch')

if __name__=='__main__': main()
