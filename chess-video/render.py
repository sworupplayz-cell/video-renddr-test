#!/usr/bin/env python3
"""Render a scene-aligned chunk, or stitch all chunks and master audio."""
from __future__ import annotations
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from PIL import Image
from graphics import graphic, overlay_label, ROOT, STOCK, FOOTAGE
from timeline import plan, load_timings, chunks, FOOTAGE as FOOTAGE_MODES, STOCK as STOCK_MODES
from captions import write_ass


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
        return p,'image'
    p=cache/f'{mode}-{shot["variant"]}.png'
    if not p.exists() or p.stat().st_mtime < (ROOT/'graphics.py').stat().st_mtime: graphic(mode,shot['variant']).save(p)
    return p,'image'


def render_shot(shot: dict, out: Path, cache: Path, fps=30, crf=18):
    media,kind=shot_media(shot,cache); frames=shot.get('frames',max(1,round(shot['duration']*fps))); duration=frames/fps
    vf=[]
    if kind=='image':
        if shot['mode'] in STOCK_MODES:
            # Stock photos are portrait; focus on the board/pieces, not empty space.
            focus=0.82 if shot['mode']=='stock_board' and shot.get('variant')==1 else 0.68
            vf += [f"scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080:(iw-1920)/2:(ih-1080)*{focus}"]
        else: vf += ['scale=1920:1080:flags=lanczos']
        vf += [f"zoompan=z='1+0.035*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps={fps}"]
    else:
        vf += ["scale=1920:1080:flags=lanczos",f"zoompan=z='1+0.018*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps={fps}"]
    vf += ['setsar=1']
    if shot['transition']=='fade_in': vf += ['fade=t=in:st=0:d=0.16']
    if shot['transition']=='fade_out': vf += [f'fade=t=out:st={max(0,duration-0.35):.3f}:d=0.35']
    if shot.get('label'):
        overlay=cache/f'label-{shot["index"]}.png'; overlay_label(shot['label']).save(overlay)
    cmd=[ffmpeg(),'-y','-hide_banner','-loglevel','error']
    if kind=='image': cmd += ['-loop','1','-framerate',str(fps),'-i',str(media)]
    else: cmd += ['-stream_loop','-1','-i',str(media)]
    if shot.get('label'):
        cmd += ['-i',str(cache/f'label-{shot["index"]}.png')]
        base_filters=','.join(vf); filt=f'[0:v]{base_filters}[base];[base][1:v]overlay=0:0[out]'
        cmd += ['-filter_complex',filt,'-map','[out]']
    else:
        cmd += ['-vf',','.join(vf)]
    cmd += ['-frames:v',str(frames),'-an','-r',str(fps),'-c:v','libx264','-preset','veryfast','-crf',str(crf),'-pix_fmt','yuv420p','-video_track_timescale','15360','-g','60','-keyint_min','60','-sc_threshold','0','-movflags','+faststart',str(out)]
    run(cmd)


def concat(files: list[Path], out: Path):
    out.parent.mkdir(parents=True,exist_ok=True); lst=out.parent/(out.stem+'-concat.txt'); lst.write_text('\n'.join(f"file '{p.resolve()}'" for p in files)+'\n'); run([ffmpeg(),'-y','-hide_banner','-loglevel','error','-f','concat','-safe','0','-i',str(lst),'-c','copy',str(out)])


def render_chunk(index: int, plan_data: dict, out: Path, cache: Path, fps=30, crf=18):
    group=plan_data['chunks'][index]; shot_files=[]
    for sid in group['shots']:
        shot=plan_data['shots'][sid]; path=cache/f'shot-{sid:04d}-{shot["mode"]}-{shot["variant"]}-{shot.get("frames",round(shot["duration"]*fps))}f.mp4'
        media,_=shot_media(shot,cache)
        if not path.exists() or path.stat().st_mtime < max(Path(__file__).stat().st_mtime,media.stat().st_mtime): render_shot(shot,path,cache,fps,crf)
        shot_files.append(path)
    raw=cache/f'chunk-{index:02d}-raw.mp4'; concat(shot_files,raw)
    cues_path=ROOT/'cues.json' if (ROOT/'cues.json').exists() else ROOT/'assets'/'private'/'cues.json'
    cues=json.loads(cues_path.read_text())
    ass=cache/f'captions-{index:02d}.ass'; write_ass(ass,cues,group['start'],group['end'])
    out.parent.mkdir(parents=True,exist_ok=True)
    fonts=ROOT/'assets'/'fonts'
    ass_path=str(ass).replace(':','\\:'); font_path=str(fonts).replace(':','\\:')
    filt=f'subtitles={ass_path}:fontsdir={font_path}'
    run([ffmpeg(),'-y','-hide_banner','-loglevel','error','-i',str(raw),'-vf',filt,'-frames:v',str(group.get('frame_end',round(group['end']*fps))-group.get('frame_start',round(group['start']*fps))),'-an','-r',str(fps),'-c:v','libx264','-preset','veryfast','-crf',str(crf),'-pix_fmt','yuv420p','-video_track_timescale','15360','-g','60','-keyint_min','60','-sc_threshold','0','-movflags','+faststart',str(out)])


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
