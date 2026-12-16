#!/usr/bin/env python3
"""Extract short, caption-free B-roll from the user-supplied edit.

The original is deliberately not copied into Git. The crops remove the old
bottom subtitles and the top title/branding in the supplied edit. The clips
are only used as B-roll; their original narration is never used.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
DEFAULT_SOURCE = ROOT.parent / 'google_drive' / 'Will-Levy-Become-a-Grandmaster-QHD-60fps.mp4'
OUT = ROOT / 'assets' / 'private' / 'footage'
CLIPS = [
    ('levy_intro', 1.0, 5.0, '320:180'),
    ('levy_face', 44.0, 5.0, '320:180'),
    ('levy_side', 6.0, 5.0, '320:180'),
    ('levy_close', 153.5, 5.0, '560:180'),
    ('stream_board', 118.0, 5.0, '0:200:1280:720'),
    ('stream_face', 118.0, 5.0, '1500:300:800:450'),
    ('stream_alt', 190.0, 5.0, '320:180'),
    ('tournament', 27.0, 5.0, '320:180'),
    ('dark_knight', 64.0, 5.0, '320:180'),
    ('dark_pieces', 104.0, 5.0, '320:180'),
    ('warm_board', 136.0, 5.0, '320:180'),
    ('warm_pieces', 20.0, 5.0, '320:180'),
    ('dark_close', 180.0, 5.0, '320:180'),
    ('warm_close', 198.0, 5.0, '320:180'),
]


def ffmpeg() -> str:
    if os.environ.get('FFMPEG'):
        return os.environ['FFMPEG']
    if shutil.which('ffmpeg'):
        return shutil.which('ffmpeg')
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise SystemExit('Install ffmpeg or imageio-ffmpeg') from exc


def run(source: Path, out: Path, clip: tuple[str, float, float, str]) -> None:
    name, start, duration, xy = clip
    coords = [int(v) for v in xy.split(':')]
    if len(coords) == 2: x, y = coords; cw, ch = 1920, 1080
    else: x, y, cw, ch = coords
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f'{name}.mp4'
    # Crop first, then scale: the input is 2560x1440 and the clean 16:9 area is
    # 1920x1080. This removes the old subtitle band and top title safely.
    vf = f'crop={cw}:{ch}:{x}:{y},scale=1920:1080:flags=lanczos,fps=30,setsar=1,eq=contrast=1.035:saturation=0.92:brightness=-0.008'
    cmd = [ffmpeg(), '-y', '-hide_banner', '-loglevel', 'error', '-ss', str(start), '-i', str(source),
           '-t', str(duration), '-an', '-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast',
           '-crf', '21', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(dest)]
    subprocess.run(cmd, check=True)
    # Poster frames are used as backgrounds for quote/legacy cards.
    if name in {'levy_intro', 'levy_face', 'levy_close', 'levy_side', 'warm_board', 'dark_knight', 'dark_pieces', 'warm_pieces', 'dark_close', 'warm_close', 'stream_face', 'stream_board', 'stream_alt', 'tournament'}:
        poster_at = '1.5' if name == 'levy_face' else ('1.0' if name in {'levy_intro','levy_close'} else '0.4')
        subprocess.run([ffmpeg(), '-y', '-hide_banner', '-loglevel', 'error', '-ss', poster_at, '-i', str(dest),
                        '-frames:v', '1', '-q:v', '2', str(out / f'{name}.jpg')], check=True)
    print(f'{name}: {start:.1f}s + {duration:.1f}s -> {dest.stat().st_size/1024:.0f} KiB')


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=DEFAULT_SOURCE)
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if not args.source.exists():
        raise SystemExit(f'Missing source: {args.source}. Download the supplied Drive asset first.')
    for clip in CLIPS:
        run(args.source, args.out, clip)
    (args.out / 'manifest.json').write_text(json.dumps({'clips': [dict(name=n, start=s, duration=d, crop=c) for n,s,d,c in CLIPS]}, indent=2))


if __name__ == '__main__':
    main()
