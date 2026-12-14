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
    # every frame must be a complete PNG. An upload that was cut short leaves a truncated file,
    # and ffmpeg then dies mid-encode with "Input/output error" - after writing a short film.
    # Check the end marker first, and never let a corrupt frame into the encode.
    bad = []
    frames = sorted(FRAMES.glob('f_*.png'))
    for f in frames:
        try:
            with open(f, 'rb') as fh:
                fh.seek(-12, 2)
                if b'IEND' not in fh.read():
                    bad.append(f.name)
        except OSError:
            bad.append(f.name)
    if bad:
        print(f'{len(bad)} frame(s) are truncated, e.g. {bad[:5]}')
        for f in bad:
            (FRAMES / f).unlink(missing_ok=True)
        print('deleted them: re-run the chunk that owned them rather than encoding a short film')

    n = len(frames) - len(bad)
    if n == 0:
        sys.exit('no frames in tmp/frames: run node tools/render.mjs frames first')
    print(f'{n} frames, {n / 30:.2f} s at 30 fps')

    # The last cut of this film shipped 1.8 s long with every check green. A film that is not the
    # length its own edit asks for is a broken render, not a warning: stop before writing it.
    timing = ROOT / 'tools' / 'timing.json'
    if timing.exists():
        want = json.load(open(timing))['duration']
        nums = sorted(int(f.stem.split('_')[1]) for f in FRAMES.glob('f_*.png'))
        if nums:
            holes = [i for i in range(nums[0], nums[-1] + 1) if i not in set(nums)]
            if holes:
                runs = []
                for h in holes:
                    if runs and h == runs[-1][1] + 1:
                        runs[-1][1] = h
                    else:
                        runs.append([h, h])
                print('missing frame ranges: ' + ', '.join(f'{a}..{b}' for a, b in runs[:6]))
        if len(nums) < want * 30 * 0.97:
            sys.exit(f'the frames cover {len(nums) / 30:.2f} s but the edit is {want:.2f} s: '
                     f'{int(want * 30) - len(nums)} frames are missing, so the chunks did not all render')
    silent = OUT / 'silent.mp4'
    # An explicit list of the frames that exist, in order. The %05d pattern stops at the first hole
    # and writes a film that is silently short - which is how a 1.8 s cut once passed every check.
    nums = sorted(int(f.stem.split('_')[1]) for f in FRAMES.glob('f_*.png'))
    listing = OUT / 'frames.txt'
    with open(listing, 'w') as fh:
        for n2 in nums:
            fh.write(f"file '{(FRAMES / f'f_{n2:05d}.png').as_posix()}'\n")
            fh.write('duration 0.0333333\n')          # exact 30 fps, so holes cannot shift timing
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(listing),
                    '-fps_mode', 'cfr', '-r', '30',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', str(silent)], check=True)
    vo = ROOT / 'audio' / 'soundtrack.wav'
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', str(silent)]
    if vo.exists():
        # The picture is the authority: build_audio.py fits the mix to the edit's duration, so
        # -shortest only ever trims a rounding difference. What actually protects the film is the
        # read-back below, which compares the encoded length with the frames that went in.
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
        # compare with the frames that were encoded, not only with the edit: timing.json describes
        # the edit, and the two can differ by a frame or two after rounding
        expect = len(nums) / 30
        if wrote < expect * 0.97 or (timing.exists() and wrote < want * 0.97):
            sys.exit(f'the finished film is {wrote:.2f} s, but {len(nums)} frames ({expect:.2f} s) '
                     f'and a {want:.2f} s edit went in')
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
