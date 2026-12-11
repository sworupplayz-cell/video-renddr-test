#!/usr/bin/env python3
"""Assemble the narration bed: one delayed segment per line, padded to the timeline.

Reads engine/film/lines-en.json (written by timeline.py) and the vo-*.mp3 clips, and writes
film/reply-all-vo.m4a — a single AAC track with the same length as the picture.
Optional: pass a picture file to also mux the finished MP4.

  python3 build_audio.py                    # audio only
  python3 build_audio.py --mux picture.mp4  # picture.mp4 + voice -> reply-all.mp4
"""
import argparse, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FF = 'ffmpeg'

def run(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--mux', help='silent picture MP4 to pair with the voice')
    ap.add_argument('--out', default=str(HERE / 'reply-all.mp4'))
    ap.add_argument('--lines', default=None, help='timing sheet (default engine/film/lines-en.json)')
    ap.add_argument('--bed', default=None, help='output narration track (default film/reply-all-vo.m4a)')
    a = ap.parse_args(argv)
    sheet = Path(a.lines) if a.lines else (HERE.parent / 'engine' / 'film' / 'lines-en.json')
    lines = json.loads(sheet.read_text())
    total = lines[-1]['end'] + 0.4
    missing = [ln['vo'] for ln in lines if not (HERE / ln['vo']).exists()]
    if missing:
        print('WARNING: no voice yet for ' + ', '.join(missing) + ' — those lines will be silent')
        lines = [ln for ln in lines if (HERE / ln['vo']).exists()]
    if not lines:
        sys.exit('no voice clips found: nothing to mux')

    cmd = [FF, '-y', '-v', 'error']
    for ln in lines:
        cmd += ['-i', str(HERE / ln['vo'])]
    parts, labels = [], []
    for i, ln in enumerate(lines):
        ms = round(ln['start'] * 1000)
        parts.append(f'[{i}:a]aresample=48000,adelay={ms}|{ms}[a{i}]')
        labels.append(f'[a{i}]')
    flt = ';'.join(parts) + ';' + ''.join(labels) + f'amix=inputs={len(lines)}:normalize=0:duration=longest,alimiter=limit=0.95,apad=whole_dur={total:.2f}[out]'
    tmp = HERE / 'reply-all-vo.wav'
    subprocess.run(cmd + ['-filter_complex', flt, '-map', '[out]', '-t', f'{total:.2f}', '-ar', '48000', str(tmp)], check=True)
    vo = Path(a.bed) if a.bed else HERE / 'reply-all-vo.m4a'
    subprocess.run([FF, '-y', '-v', 'error', '-i', str(tmp), '-c:a', 'aac', '-b:a', '160k', str(vo)], check=True)
    print(f'voice bed {total:.2f}s -> {vo.name}')

    if a.mux:
        out = Path(a.out)
        subprocess.run([FF, '-y', '-v', 'error', '-i', a.mux, '-i', str(vo),
                        '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k',
                        '-movflags', '+faststart', '-shortest', str(out)], check=True)
        print(f'muxed -> {out}')

def main(argv=None):
    return run(argv)


if __name__ == '__main__':
    sys.exit(run())
