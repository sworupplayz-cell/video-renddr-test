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
    p=cache/f'{mode}-{shot["variant"]}-background.png'
    if not p.exists() or p.stat().st_mtime < (ROOT/'graphics.py').stat().st_mtime: graphic(mode,shot['variant'],layer='background').save(p)
    return p,'image'


def graphic_layer_path(shot: dict, cache: Path, layer: str) -> Path:
    p=cache/f'{shot["mode"]}-{shot["variant"]}-{layer}.png'
    if not p.exists() or p.stat().st_mtime < (ROOT/'graphics.py').stat().st_mtime:
        graphic(shot['mode'],shot['variant'],transparent=True,layer=layer).save(p)
    return p


def zoom_filter(frames: int, index: int, kind: str, width=1920, height=1080) -> str:
    if kind=='image': start,amount=1.018,0.012
    elif kind=='stock': start,amount=1.025,0.025
    elif kind=='split': start,amount=1.018,0.025
    else: start,amount=1.025,0.035
    xpan=width*.004*(1 if index%2==0 else -1)
    ypan=height*.003*(1 if index%3==0 else -1)
    return f"zoompan=z='{start}+{amount}*on/{frames}':x='iw/2-(iw/zoom/2)+{xpan:.3f}*sin(PI*on/{frames})':y='ih/2-(ih/zoom/2)+{ypan:.3f}*sin(PI*on/{frames})':d=1:s={width}x{height}:fps=30"


def footage_grade(mode: str, index: int) -> str:
    warm={'dark_knight','dark_pieces','dark_close','warm_board','warm_pieces','warm_close'}
    if mode in warm: return 'eq=contrast=1.12:saturation=1.19:gamma=1.02'
    archival={2,6,17,23,26,35,46,57,61,67}
    if index in archival and (mode.startswith('levy') or mode.startswith('stream') or mode=='tournament'):
        return 'hue=s=0,eq=contrast=1.13:brightness=0.015'
    if mode.startswith('levy') or mode.startswith('stream') or mode=='tournament':
        return 'eq=contrast=1.09:saturation=1.10:gamma=1.01'
    return 'eq=contrast=1.06:saturation=1.08'


def text_y_expression() -> str:
    return "if(lt(t,0.36),46*pow(1-t/0.36,2),0)"


def render_shot(shot: dict, out: Path, cache: Path, fps=30, crf=18):
    media,kind=shot_media(shot,cache); nominal=shot.get('frames',max(1,round(shot['duration']*fps)))
    handle=int(shot.get('pre_roll_frames',0)); frames=nominal+handle; duration=frames/fps
    mode=shot['mode']; idx=shot['index']; filters=[]; cmd=[ffmpeg(),'-y','-hide_banner','-loglevel','error','-filter_complex_threads','2']
    vf=[]; input_index=1
    # During an overlap the incoming typography must stay crisp, rather than
    # letting the outgoing card ghost through a second alpha fade.
    text_fade='format=rgba[main]' if handle else 'format=rgba,fade=t=in:st=0:d=0.20:alpha=1[main]'
    panel_fade='format=rgba[panel]' if handle else 'format=rgba,fade=t=in:st=0:d=0.24:alpha=1[panel]'
    if kind in {'image','stock'}:
        cmd += ['-loop','1','-framerate',str(fps),'-i',str(media)]
        if kind=='stock':
            focus=0.82 if mode=='stock_board' and shot.get('variant')==1 else 0.68
            vf += [footage_grade(mode,idx),f'scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos:out_color_matrix=bt709:out_range=tv,crop=1920:1080:(iw-1920)/2:(ih-1080)*{focus}',zoom_filter(frames,idx,'stock')]
        else:
            vf += ['scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv',zoom_filter(frames,idx,'image')]
        filters.append(f'[0:v]{",".join(vf)},format=yuv420p,setsar=1[base]')
        if kind=='image':
            main=graphic_layer_path(shot,cache,'main'); accent=graphic_layer_path(shot,cache,'accent')
            cmd += ['-loop','1','-framerate',str(fps),'-i',str(main),'-loop','1','-framerate',str(fps),'-i',str(accent)]
            filters += [
                f'[1:v]{text_fade}',
                f"[base][main]overlay=x=0:y='{text_y_expression()}':eval=frame:shortest=1:format=auto[typed]",
                '[2:v]format=rgba,fade=t=in:st=0.08:d=0.22:alpha=1[accent]',
                '[typed][accent]overlay=x=0:y=0:eval=frame:shortest=1:format=auto[composed]'
            ]
            current='composed'; input_index=3
        else:
            current='base'
    else:
        cmd += ['-stream_loop','-1','-i',str(media)]
        if kind=='split':
            side,name=media_for(mode,shot['variant']); focus=.60 if name in {'levy_face','levy_close','levy_side'} else .52
            vf += [footage_grade(name,idx),'scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv',f'crop={PHOTO_W}:1080:(iw-{PHOTO_W})*{focus}:0',zoom_filter(frames,idx,'split',PHOTO_W,1080),'setsar=1']
            x=PAPER_W if side=='left' else 0
            filters.append(f'[0:v]{",".join(vf)},pad=1920:1080:{x}:0:color=0xEAE5D0,format=yuv420p[base]')
            panel=graphic_layer_path(shot,cache,'background'); main=graphic_layer_path(shot,cache,'main'); accent=graphic_layer_path(shot,cache,'accent')
            cmd += ['-loop','1','-framerate',str(fps),'-i',str(panel),'-loop','1','-framerate',str(fps),'-i',str(main),'-loop','1','-framerate',str(fps),'-i',str(accent)]
            filters += [
                f'[1:v]{panel_fade}',
                '[base][panel]overlay=x=0:y=0:shortest=1:format=auto[card]',
                f'[2:v]{text_fade}',
                f"[card][main]overlay=x=0:y='{text_y_expression()}':eval=frame:shortest=1:format=auto[typed]",
                '[3:v]format=rgba,fade=t=in:st=0.08:d=0.22:alpha=1[accent]',
                '[typed][accent]overlay=x=0:y=0:eval=frame:shortest=1:format=auto[composed]'
            ]
            current='composed'; input_index=4
        elif kind=='dynamic':
            vf += [footage_grade(media_for(mode,shot['variant']),idx),'scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv',zoom_filter(frames,idx,'dynamic'),'setsar=1','format=yuv420p']
            filters.append(f'[0:v]{",".join(vf)}[base]')
            shade=graphic_layer_path(shot,cache,'background'); main=graphic_layer_path(shot,cache,'main'); accent=graphic_layer_path(shot,cache,'accent')
            cmd += ['-loop','1','-framerate',str(fps),'-i',str(shade),'-loop','1','-framerate',str(fps),'-i',str(main),'-loop','1','-framerate',str(fps),'-i',str(accent)]
            filters += [
                '[1:v]format=rgba[shade]',
                '[base][shade]overlay=x=0:y=0:format=auto[darkened]',
                f'[2:v]{text_fade}',
                f"[darkened][main]overlay=x=0:y='{text_y_expression()}':eval=frame:shortest=1:format=auto[typed]",
                '[3:v]format=rgba,fade=t=in:st=0.08:d=0.22:alpha=1[accent]',
                '[typed][accent]overlay=x=0:y=0:eval=frame:shortest=1:format=auto[composed]'
            ]
            current='composed'; input_index=4
        else:
            vf += [footage_grade(mode,idx),'scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv',zoom_filter(frames,idx,'video'),'setsar=1','format=yuv420p']
            filters.append(f'[0:v]{",".join(vf)}[base]'); current='base'
    if shot.get('label'):
        overlay=cache/f'label-{shot["index"]}.png'; overlay_label(shot['label']).save(overlay)
        cmd += ['-loop','1','-framerate',str(fps),'-i',str(overlay)]
        filters.append(f'[{current}][{input_index}:v]overlay=0:0:format=auto[labeled]'); current='labeled'
    if shot['transition']=='fade_out':
        filters.append(f'[{current}]fade=t=out:st={max(0,duration-0.30):.3f}:d=0.30[out]'); current='out'
    else:
        filters.append(f'[{current}]null[out]'); current='out'
    cmd += ['-filter_complex',';'.join(filters),'-map','[out]','-frames:v',str(frames),'-an','-r',str(fps),'-c:v','libx264','-preset','veryfast','-crf',str(crf),'-threads','2','-pix_fmt','yuv420p',*COLOR_FLAGS,'-video_track_timescale','15360','-g','60','-keyint_min','60','-sc_threshold','0','-movflags','+faststart',str(out)]
    run(cmd)


def concat(files: list[Path], out: Path):
    out.parent.mkdir(parents=True,exist_ok=True); lst=out.parent/(out.stem+'-concat.txt'); lst.write_text('\n'.join(f"file '{p.resolve()}'" for p in files)+'\n'); run([ffmpeg(),'-y','-hide_banner','-loglevel','error','-f','concat','-safe','0','-i',str(lst),'-c','copy',str(out)])


def concat_with_transitions(files: list[Path], shots: list[dict], out: Path, fps=30, crf=18):
    """Composite pre-rolled shot handles with short editor-style transitions.

    Transition handles are additive on the inputs, then consumed by each
    overlap. The resulting stream therefore retains the original frame count.
    """
    if not any(s.get('pre_roll_frames',0) for s in shots[1:]):
        return concat(files,out)
    cmd=[ffmpeg(),'-y','-hide_banner','-loglevel','error','-filter_complex_threads','2']
    for path in files: cmd += ['-i',str(path)]
    graph=[]
    for i in range(len(files)):
        graph.append(f'[{i}:v]fps={fps},settb=AVTB,setpts=PTS-STARTPTS,format=yuv420p[v{i}]')
    current='v0'; elapsed=shots[0]['frames']
    for i,shot in enumerate(shots[1:],1):
        handle=int(shot.get('pre_roll_frames',0))
        if handle:
            style=(shot.get('transition_in') or {}).get('type','smoothleft')
            duration=handle/fps; offset=(elapsed-handle)/fps
            label=f'xf{i}'
            graph.append(f'[{current}][v{i}]xfade=transition={style}:duration={duration:.6f}:offset={offset:.6f}[{label}]')
        else:
            joined=f'join{i}'; label=f'xf{i}'
            graph.append(f'[{current}][v{i}]concat=n=2:v=1:a=0[{joined}]')
            graph.append(f'[{joined}]fps={fps},settb=AVTB,setpts=PTS-STARTPTS[{label}]')
        current=label; elapsed+=shot['frames']
    total=sum(s['frames'] for s in shots); out.parent.mkdir(parents=True,exist_ok=True)
    cmd += ['-filter_complex',';'.join(graph),'-map',f'[{current}]','-frames:v',str(total),'-r',str(fps),'-an','-c:v','libx264','-preset','veryfast','-crf',str(crf),'-threads','2','-pix_fmt','yuv420p',*COLOR_FLAGS,'-video_track_timescale','15360','-g','60','-keyint_min','60','-sc_threshold','0','-movflags','+faststart',str(out)]
    run(cmd)


def render_chunk(index: int, plan_data: dict, out: Path, cache: Path, fps=30, crf=18):
    group=plan_data['chunks'][index]; shot_files=[]; render_shots=[]
    for local,sid in enumerate(group['shots']):
        original=plan_data['shots'][sid]; shot=dict(original)
        # A chunk begins on a hard cut; transitions are applied only when both
        # sides of a boundary are in this worker's frame range.
        incoming=shot.get('transition_in') if local>0 else None
        shot['transition_in']=incoming; shot['pre_roll_frames']=incoming['frames'] if incoming else 0
        trans_name=incoming['type'] if incoming else 'cut'
        path=cache/f'shot-{sid:04d}-{shot["mode"]}-{shot["variant"]}-{shot["frames"]}f-pre{shot["pre_roll_frames"]}-{trans_name}.mp4'
        media,kind=shot_media(shot,cache); dependencies=[media]
        if kind in {'image','split','dynamic'}:
            dependencies += [graphic_layer_path(shot,cache,'main'),graphic_layer_path(shot,cache,'accent')]
            if kind in {'split','dynamic'}: dependencies.append(graphic_layer_path(shot,cache,'background'))
        latest=max(Path(__file__).stat().st_mtime,(ROOT/'graphics.py').stat().st_mtime,*[p.stat().st_mtime for p in dependencies])
        if not path.exists() or path.stat().st_mtime < latest: render_shot(shot,path,cache,fps,crf)
        shot_files.append(path); render_shots.append(shot)
    raw=cache/f'chunk-{index:02d}-raw.mp4'; concat_with_transitions(shot_files,render_shots,raw,fps,crf)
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
