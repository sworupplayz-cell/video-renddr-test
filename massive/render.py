#!/usr/bin/env python3
"""Render two clean 16:9 editorial chapters per parallel Actions job."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

FFMPEG = shutil.which('ffmpeg')
if not FFMPEG:
    try:
        import imageio_ffmpeg
        FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as error:
        raise RuntimeError('Install ffmpeg to render the documentary.') from error

ROOT = Path(__file__).resolve().parent
PROJECT = json.loads((ROOT / 'timeline.json').read_text())
FPS = 30


def clock(value: str) -> int:
    h, m, s = value.split(':')
    return round((int(h) * 3600 + int(m) * 60 + float(s.replace(',', '.'))) * 1000)


def timestamp(ms: int) -> str:
    ms = max(0, ms)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def subtitles_for_chunk(start_ms: int, stop_ms: int, destination: Path) -> None:
    data = (ROOT / 'captions.srt').read_text(encoding='utf-8').strip()
    out = []
    for block in re.split(r'\n\s*\n', data):
        lines = block.splitlines()
        if len(lines) < 3 or '-->' not in lines[1]:
            continue
        left, right = lines[1].split('-->')
        begin, end = clock(left.strip()), clock(right.strip())
        if end <= start_ms or begin >= stop_ms:
            continue
        begin, end = max(0, begin - start_ms), min(stop_ms - start_ms, end - start_ms)
        out.extend((str(1 + sum(1 for x in out if x and x.isdigit())), f'{timestamp(begin)} --> {timestamp(end)}', *lines[2:], ''))
    destination.write_text('\n'.join(out), encoding='utf-8')
    if not out:
        raise RuntimeError('No natural-phrase captions overlap this render chunk')


def render_chunk(index: int, output: Path, crf: int, smoke: bool = False) -> None:
    first_chapter = index * 2
    chapters = PROJECT['chapters'][first_chapter:first_chapter + 2]
    durations = PROJECT['chapter_durations'][first_chapter:first_chapter + 2]
    start_s = sum(PROJECT['chapter_durations'][:first_chapter])
    total_s = sum(durations)
    start_ms = round(start_s * 1000)
    stop_ms = round((start_s + total_s) * 1000)
    temp_dir = Path(tempfile.mkdtemp(prefix=f'chess-{index}-'))
    srt = temp_dir / 'captions.srt'
    subtitles_for_chunk(start_ms, stop_ms, srt)

    args = [FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y',
            '-filter_complex_threads', '2']
    width, height = (640, 360) if smoke else (1920, 1080)
    graphs = []
    segments = []
    chapter_num = first_chapter
    for ci, (chapter, chapter_duration) in enumerate(zip(chapters, durations)):
        expected_chapter_frames = round(chapter_duration * FPS)
        actual_chapter_frames = 0
        for scene in chapter['scenes']:
            kind = scene[0]
            seconds = float(scene[-1])
            frames = round(min(seconds, 1.2) * FPS) if smoke else round(seconds * FPS)
            if frames < 1:
                raise ValueError(f'Empty scene: {scene}')
            clip_path = None
            if kind == 'image':
                clip_path = ROOT / scene[1]
                if not clip_path.is_file():
                    raise FileNotFoundError(clip_path)
                args += ['-loop', '1', '-framerate', str(FPS), '-t', f'{frames/FPS:.6f}', '-i', str(clip_path)]
                still = True
            elif kind == 'video':
                label = scene[1]
                if label in ('hat', 'park'):
                    clip_path = ROOT / 'assets' / 'shots' / f'{label}.mp4'
                else:
                    clip_path = ROOT / 'work' / 'stock' / f'{label}.mp4'
                if not clip_path.is_file():
                    raise FileNotFoundError(f'Required B-roll {label}: {clip_path}')
                source_start = float(scene[2])
                args += ['-ss', f'{source_start:.6f}', '-t', f'{frames/FPS + .18:.6f}', '-i', str(clip_path)]
                still = False
            else:
                raise ValueError(f'Unknown scene kind: {kind!r}')

            stream_i = sum(1 for arg in args if arg == '-i') - 1
            label = f'v{len(segments)}'
            base = f'[{stream_i}:v]fps={FPS},scale={width+64}:{height+36}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height},setsar=1'
            if still:
                # Subtle optical push-ins keep photographic plates alive without UI-like motion.
                base += f",zoompan=z='min(zoom+0.00013,1.035)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={width}x{height}:fps={FPS}"
            base += f',tpad=stop_mode=clone:stop_duration=0.25,trim=end_frame={frames},setpts=PTS-STARTPTS,format=yuv420p[{label}]'
            graphs.append(base)
            segments.append(f'[{label}]')
            actual_chapter_frames += frames
        if not smoke and actual_chapter_frames != expected_chapter_frames:
            raise ValueError(f'Chapter {chapter_num + 1} scene frames={actual_chapter_frames}; planned={expected_chapter_frames}.')
        chapter_num += 1
    graphs.append(''.join(segments) + f'concat=n={len(segments)}:v=1:a=0[assembled]')
    caption = str(srt).replace('\\', '/')
    fontdir = str((ROOT / 'assets' / 'fonts').resolve()).replace('\\', '/')
    style = f'FontName=DM Sans,FontSize={20 if smoke else 43},Bold=1,PrimaryColour=&H00FAF7EF,OutlineColour=&HD0182026,BorderStyle=1,Outline=2.8,Shadow=1,MarginV={30 if smoke else 85},Alignment=2,WrapStyle=2'
    caption_filter = f"subtitles='{caption}':fontsdir='{fontdir}':force_style='{style}'"
    pre = []
    # Only the beginning and ending of the complete film fade; chunk joins remain invisible.
    if index == 0:
        pre.append('fade=t=in:st=0:d=0.60')
    if index == 3:
        pre.append(f'fade=t=out:st={total_s - .65:.3f}:d=0.65')
    chain = '[assembled]' + (','.join(pre) + ',' if pre else '') + caption_filter + '[final]'
    graphs.append(chain)
    output.parent.mkdir(parents=True, exist_ok=True)
    output_frames = (len(segments) * round(min(1.2, 99) * FPS)) if smoke else sum(round(x * FPS) for x in durations)
    args += ['-filter_complex', ';'.join(graphs), '-map', '[final]',
             '-an', '-frames:v', str(output_frames), '-r', str(FPS),
             '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-profile:v', 'high',
             '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-keyint_min', '60',
             '-sc_threshold', '0', '-movflags', '+faststart', '-threads', '2', str(output)]
    print(f'Chunk {index}: chapters {first_chapter+1}–{first_chapter+2}, {total_s:.1f} s, {sum(round(x*FPS) for x in durations)} frames', flush=True)
    subprocess.run(args, check=True)
    if shutil.which('ffprobe'):
        probe = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                         'stream=width,height,r_frame_rate,pix_fmt', '-of', 'json', str(output)], text=True)
        stream = json.loads(probe)['streams'][0]
        verified = (stream['width'], stream['height'], stream['r_frame_rate']) == (width, height, '30/1')
    else:
        import av  # local virtualenv test fallback; GitHub runners use ffprobe
        with av.open(str(output)) as container:
            stream = container.streams.video[0]
            verified = (stream.codec_context.width, stream.codec_context.height, str(stream.average_rate)) == (width, height, '30')
    assert verified, stream
    print(output, output.stat().st_size, 'bytes; verified', f'{width}x{height} CFR30', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--chunk', required=True, type=int, choices=range(4))
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--crf', type=int, default=22)
    parser.add_argument('--smoke', action='store_true', help='Short 640×360 local render for validating the editor filters')
    options = parser.parse_args()
    render_chunk(options.chunk, options.out, options.crf, options.smoke)
