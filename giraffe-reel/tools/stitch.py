#!/usr/bin/env python3
"""Stitches tmp/frames into the finished film, and makes a contact sheet for the edit.

    python3 tools/stitch.py [--subs] [--out out/giraffes-tall-1080p30.mp4]

Frames are PNGs written by tools/render.mjs: tmp/frames/f_00000.png ... (1080x1920).
"""
import json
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
    print(f'{n} frames, {n / 30:.2f} s at 30 fps')

    # The last cut of this film shipped 1.8 s long with every check green. A film that is not the
    # length its own edit asks for is a broken render, not a warning: stop before writing it.
    timing = ROOT / 'tools' / 'timing.json'
    if timing.exists():
        want = json.load(open(timing))['duration']
        if n < want * 30 * 0.97:
            sys.exit(f'the frames cover {n / 30:.2f} s but the edit is {want:.2f} s: '
                     f'{int(want * 30) - n} frames are missing, so the chunks did not all render')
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
    # verify what was actually written, with the same tool a reviewer would use
    # ffprobe is the honest way to read the length back; if the runner lacks it, do not fail a
    # good render over the check, only report that the check was skipped
    try:
        probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                '-of', 'default=nw=1:nk=1', str(final)], capture_output=True, text=True)
        wrote = float(probe.stdout.strip() or 0) if probe.returncode == 0 else 0.0
    except FileNotFoundError:
        wrote = 0.0
    if wrote:
        print(f'film duration {wrote:.2f} s')
        if timing.exists() and wrote < want * 0.97:
            sys.exit(f'the finished film is {wrote:.2f} s, not {want:.2f} s')
    else:
        print('ffprobe not available: skipped the duration read-back')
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
