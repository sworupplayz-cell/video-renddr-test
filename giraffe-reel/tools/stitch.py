#!/usr/bin/env python3
"""Stitches tmp/frames into the finished film, and makes a contact sheet for the edit.

    python3 tools/stitch.py [--subs] [--out out/giraffes-tall-1080p30.mp4]

Frames are PNGs written by tools/render.mjs: tmp/frames/f_00000.png ... (1080x1920).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / 'tmp' / 'frames'
OUT = ROOT / 'out'


def main():
    out = 'out/giraffes-tall-1080p30.mp4'
    subs = False
    args = sys.argv[1:]
    if '--subs' in args:
        subs = True
    if '--out' in args:
        out = args[args.index('--out') + 1]
    OUT.mkdir(exist_ok=True)
    n = len(list(FRAMES.glob('f_*.png')))
    if n == 0:
        sys.exit('no frames in tmp/frames: run node tools/render.mjs frames first')
    print(f'{n} frames')
    silent = OUT / 'silent.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', str(FRAMES / 'f_%05d.png'),
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', str(silent)], check=True)
    vo = ROOT / 'audio' / 'soundtrack.wav'
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', str(silent)]
    if vo.exists():
        cmd += ['-i', str(vo), '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-c:a', 'aac', '-b:a', '192k', '-shortest', str(OUT / Path(out).name)]
    else:
        print('no audio/soundtrack.wav: writing a silent cut')
        cmd += ['-c:v', 'copy', str(OUT / Path(out).name)]
    subprocess.run(cmd, check=True)
    final = OUT / Path(out).name
    print('wrote', final, f'{final.stat().st_size / 1e6:.1f} MB')
    # contact sheet: 8 stills across the film, for a quick look at the edit
    times = [round(i * 0.5 + 3.0, 1) for i in range(6)]
    sheet = OUT / 'contact.jpg'
    filters = ';'.join(
        f'[0:v]trim=start={t},setpts=PTS-STARTPTS,scale=270:480[s{i}]' for i, t in enumerate(times))
    labels = ''.join(f'[s{i}]' for i in range(len(times)))
    graph = f'{filters};{labels}hstack=inputs={len(times)}[out]'
    r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(final), '-filter_complex', graph,
                        '-map', '[out]', '-frames:v', '1', str(sheet)], capture_output=True)
    if r.returncode == 0:
        print('contact sheet', sheet)


if __name__ == '__main__':
    main()
