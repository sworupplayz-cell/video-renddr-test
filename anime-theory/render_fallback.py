"""Render the sourced-still fan edit locally (Pillow + imageio-ffmpeg).

Install: python -m pip install Pillow imageio-ffmpeg
Run:     python render_fallback.py
The edit uses real Attack on Titan stills found on public editorial/wallpaper pages,
with per-shot crops, pans, zooms, hard cuts, captions, narration, and a restrained bed.
"""
import argparse
import json
import subprocess
import time
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
STILLS = ROOT / "public" / "stills"
AUDIO = ROOT / "public" / "audio"
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)
W, H, FPS = 1920, 1080, 30
parser = argparse.ArgumentParser()
parser.add_argument("--preview-seconds", type=float, default=None, help="Render only the first N seconds for a quick check")
args = parser.parse_args()
DEST = OUT / ("preview-edit.mp4" if args.preview_seconds else "Eren-Theory-1080p-30fps.mp4")
plan = json.loads((ROOT / "edit-plan.json").read_text())
captions = json.loads((ROOT / "captions.json").read_text())
clips = plan["clips"]

FONT_DIR = ROOT / "public"
CAPTION_FONT = ImageFont.truetype(str(FONT_DIR / "Inter-Bold.ttf"), 44)
TITLE_FONT = ImageFont.truetype(str(FONT_DIR / "Inter-Black.ttf"), 27)

# Load frames once; each beat is then reframed as an editorial push/pan.
images = {}
for item in clips:
    name = item["image"]
    if name not in images:
        images[name] = Image.open(STILLS / name).convert("RGB")

# Subtitles sit over a soft, transparent lower-edge falloff; there is no text card.
shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shade)
for y in range(690, H):
    alpha = int(175 * ((y - 690) / (H - 690)) ** 1.55)
    sd.line((0, y, W, y), fill=(0, 0, 0, alpha), width=1)


def frame_for(clip, local):
    src = images[clip["image"]]
    sw, sh = src.size
    target_ratio = W / H
    if sw / sh > target_ratio:
        base_h = sh
        base_w = int(sh * target_ratio)
    else:
        base_w = sw
        base_h = int(sw / target_ratio)
    zoom = clip["zoomStart"] + (clip["zoomEnd"] - clip["zoomStart"]) * local
    crop_w = max(2, int(base_w / zoom))
    crop_h = max(2, int(base_h / zoom))
    # Slow, restrained handheld-style drift (keyframed per still, not a template pan).
    phase = local - .5
    fx = max(0, min(1, clip["focusX"] + phase * .065))
    fy = max(0, min(1, clip["focusY"] + phase * .035))
    cx = fx * sw
    cy = fy * sh
    left = max(0, min(sw - crop_w, int(cx - crop_w / 2)))
    top = max(0, min(sh - crop_h, int(cy - crop_h / 2)))
    crop = src.crop((left, top, left + crop_w, top + crop_h))
    return crop.resize((W, H), Image.Resampling.LANCZOS)


def caption_for(sec):
    for cue in captions:
        if cue["start"] <= sec < cue["end"]:
            return cue["text"]
    return ""


def draw_text(frame, sec, text):
    frame = Image.alpha_composite(frame.convert("RGBA"), shade)
    draw = ImageDraw.Draw(frame)
    if sec < 4.2:
        title = "THE CHOICE EREN COULDN'T CONTROL"
        draw.text((72, 62), title, font=TITLE_FONT, fill=(255, 255, 255, 245),
                  stroke_width=3, stroke_fill=(0, 0, 0, 205))
    if text:
        # Wrap only if needed; the phrase groups are deliberately short.
        words = text.split()
        lines, line = [], ""
        for word in words:
            trial = (line + " " + word).strip()
            if draw.textbbox((0, 0), trial, font=CAPTION_FONT)[2] > 1580 and line:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
        caption = "\n".join(lines)
        box = draw.multiline_textbbox((0, 0), caption, font=CAPTION_FONT, spacing=8,
                                      stroke_width=2, align="center")
        x = (W - (box[2] - box[0])) / 2
        y = H - 140 - (box[3] - box[1])
        draw.multiline_text((x, y), caption, font=CAPTION_FONT, fill=(255, 255, 255, 255),
                            spacing=8, align="center", stroke_width=3,
                            stroke_fill=(0, 0, 0, 245))
    return frame.convert("RGB").tobytes()


ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
cmd = [ffmpeg, "-hide_banner", "-loglevel", "warning", "-y",
       "-f", "rawvideo", "-pix_fmt", "rgb24", "-s:v", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0"]
voice_files = [AUDIO / f"audio-0{i}.wav" for i in range(1, 5)]
for source in voice_files + [AUDIO / "ambient.wav"]:
    cmd += ["-i", str(source)]
filtergraph = (
    "[1:a][2:a][3:a][4:a]concat=n=4:v=0:a=1[narr];"
    "[narr]pan=stereo|c0=c0|c1=c0[voice];"
    "[voice][5:a]amix=inputs=2:duration=first:weights='1 0.12':normalize=0[mix]"
)
cmd += ["-filter_complex", filtergraph, "-map", "0:v:0", "-map", "[mix]",
        "-frames:v", str(round(plan["duration"] * FPS)), "-c:v", "libx264",
        "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", "-shortest", str(DEST)]

print(f"Rendering {len(clips)} editorial still beats → {DEST}", flush=True)
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, bufsize=W * H * 3 * 2)
start_time = time.time()
clip_i = 0
frame_total = round(min(plan["duration"], args.preview_seconds or plan["duration"]) * FPS)
try:
    for frame_no in range(frame_total):
        sec = frame_no / FPS
        while clip_i + 1 < len(clips) and sec >= clips[clip_i]["start"] + clips[clip_i]["duration"]:
            clip_i += 1
        clip = clips[clip_i]
        local = min(1, max(0, (sec - clip["start"]) / clip["duration"]))
        image = frame_for(clip, local)
        proc.stdin.write(draw_text(image, sec, caption_for(sec)))
        if frame_no % 300 == 0:
            print(f"{frame_no}/{frame_total} frames ({sec:.0f}s), {time.time()-start_time:.0f}s elapsed", flush=True)
    proc.stdin.close()
    code = proc.wait()
except BrokenPipeError:
    proc.stdin.close()
    code = proc.wait()
if code:
    raise SystemExit(f"ffmpeg exited with code {code}")
print(f"Done: {DEST} ({DEST.stat().st_size / 1e6:.1f} MB) in {time.time()-start_time:.0f}s", flush=True)
