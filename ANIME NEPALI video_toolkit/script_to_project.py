#!/usr/bin/env python3
"""
Custom Script + Assets Auto-Director (`script_to_project.py`).

Given:
  - A custom script text file (or inline string)
  - Optional voiceover audio (mp3/wav/m4a)
  - A folder or ordered list of visual assets (character PNGs, manga panels, video clips)

Automatically builds a strictly compliant Anime Anxiety `project.json` with:
  - Viral shot pacing (1.5s - 3.2s per shot, synced to total voiceover length!)
  - Automatic transition variety (never repeating the same transition twice in a row!)
  - Signature caption auto-chunking (1-3 words per cue, Montserrat Black #FCE303)
  - Built-in dark suspense BGM + auto-ducking + synced SFX!
"""
import os
import sys
import json
import glob
import math
import argparse
import subprocess

TOOLKIT_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLKIT_DIR not in sys.path:
    sys.path.insert(0, TOOLKIT_DIR)

from core.captions import auto_chunk_script, align_chunks_to_audio
from config import CAPTION_PRESETS, DEFAULT_CAPTION_PRESET

TRANSITION_CYCLE = [
    "whip_slide_left",
    "zoom_punch_blur",
    "lens_mirror_zoom",
    "whip_slide_right",
    "swirl_vortex_spin",
    "impact_flash_white",
    "defocus_cross",
]

PALETTE_CYCLE = [
    "crimson_fury",
    "electric_blue",
    "cursed_purple",
    "shizuku_pink",
    "golden_power",
    "cyber_cyan",
]


def probe_duration(path: str) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ]).decode().strip()
    return float(out)


def build_project_from_script(
    script_text: str,
    assets: list,
    voiceover: str = None,
    preset: str = DEFAULT_CAPTION_PRESET,
    bgm: str = "dark_suspense_122bpm",
    fps: int = 30,
    total_duration: float = None,
    add_cta_arrow: bool = False,
    shot_duration: float = 5.0,
    title: str = None,
    subtitle: str = None,
    outro: str = None,
) -> dict:
    if voiceover and os.path.exists(voiceover):
        dur = probe_duration(voiceover)
    elif total_duration:
        dur = float(total_duration)
    else:
        # Estimate at a natural long-form narration rate (~155 WPM).
        words = len(script_text.split())
        dur = max(8.0, round(words / 2.58, 2))

    if not assets:
        raise ValueError("Provide at least 1 image or video asset.")

    # Long-form pacing: ~5s average shot, clamped to a sane 2.5-20s range.
    shot_duration = max(2.5, min(20.0, float(shot_duration)))
    target_shots = max(len(assets), int(round(dur / shot_duration)))
    target_shots = min(target_shots, max(len(assets), int(math.ceil(dur / 2.5))))
    shot_dur = round(dur / float(target_shots), 3)

    scenes = []
    for i in range(target_shots):
        asset = assets[i % len(assets)]
        ext = os.path.splitext(asset)[1].lower()
        tr = "none" if i == 0 else TRANSITION_CYCLE[(i - 1) % len(TRANSITION_CYCLE)]
        pal = PALETTE_CYCLE[i % len(PALETTE_CYCLE)]

        if ext in (".mp4", ".mov", ".webm", ".mkv"):
            sc = {
                "type": "anime_clip_punch",
                "duration": shot_dur,
                "video": asset,
                "clip_start": 0.0,
                "zoom_start": 1.03,
                "zoom_end": 1.12,
                "grade": "anime_punch",
                "vfx": ["vignette"],
                "transition_in": tr,
                "transition_duration": 0.24,
            }
        elif ext == ".png" and ("cutout" in os.path.basename(asset).lower() or "char" in os.path.basename(asset).lower()):
            sc = {
                "type": "hero_cutout_burst",
                "duration": shot_dur,
                "image": asset,
                "height": 800,
                "sticker_border_px": 10 if i % 2 == 0 else 0,
                "aura_color": [255, 65, 45] if i % 2 == 1 else None,
                "background": {"type": "radial_speedlines" if i % 2 == 0 else "rotating_sunburst", "palette": pal},
                "enter_animation": "zoom_settle" if i % 2 == 0 else "pop_scale",
                "scale_start": 1.0,
                "scale_end": 1.10,
                "vfx": ["floating_embers"] if i == 0 else [],
                "transition_in": tr,
                "transition_duration": 0.24,
            }
        else:
            # Dynamic 2.5D Manga Camera Glide with alternating zoom-in / pan-right / zoom-out!
            mode = i % 3
            if mode == 0:
                cam = {"zoom_start": 1.04, "zoom_end": 1.24, "pan_x_start": 0.45, "pan_x_end": 0.55, "pan_y_start": 0.48, "pan_y_end": 0.50}
            elif mode == 1:
                cam = {"zoom_start": 1.22, "zoom_end": 1.08, "pan_x_start": 0.28, "pan_x_end": 0.72, "pan_y_start": 0.45, "pan_y_end": 0.52}
            else:
                cam = {"zoom_start": 1.08, "zoom_end": 1.28, "pan_x_start": 0.55, "pan_x_end": 0.45, "pan_y_start": 0.58, "pan_y_end": 0.38}
            sc = {
                "type": "manga_camera_glide",
                "duration": shot_dur,
                "image": asset,
                **cam,
                "easing": "ease_in_out_cubic",
                "grade": "crimson_fury" if i == 0 else "anime_punch",
                "vfx": ["vignette"],
                "transition_in": tr,
                "transition_duration": 0.24,
            }
        scenes.append(sc)

    if add_cta_arrow and scenes:
        scenes[-1].setdefault("overlays", []).append({
            "type": "cta_arrow",
            "start": max(0.0, scenes[-1]["duration"] - 1.8),
            "x": 0.14,
            "y": 0.78,
        })

    # Optional long-form intro / outro title cards
    if title:
        intro = {
            "type": "title_card",
            "duration": 4.0,
            "title": title,
            "subtitle": subtitle or "",
            "kicker": "A LONG-FORM VIDEO",
            "background": {"type": "starry_nebula", "palette": "cursed_purple"},
            "transition_in": "none",
        }
        if scenes:
            scenes[0]["transition_in"] = "hard_beat_cut"
        scenes.insert(0, intro)
    if outro:
        scenes.append({
            "type": "title_card",
            "duration": 5.0,
            "title": outro,
            "subtitle": "Thanks for watching",
            "align": "center",
            "background": {"type": "solid_dark", "palette": "dark_void"},
            "transition_in": "defocus_cross",
            "transition_duration": 0.5,
        })

    # Recompute exact duration and align captions
    total_actual = round(sum(s["duration"] for s in scenes), 3)
    preset_cfg = CAPTION_PRESETS.get(preset, {})
    chunks = auto_chunk_script(
        script_text,
        max_words=int(preset_cfg.get("max_words_per_cue", 6)),
        max_chars=int(preset_cfg.get("max_chars_per_cue", 42)),
    )
    cues = align_chunks_to_audio(chunks, total_actual, wav_path=voiceover)

    return {
        "meta": {
            "title": title or "Custom Long-Form Anime Video",
            "width": 1920,
            "height": 1080,
            "fps": fps,
            "crf": 18,
            "x264_preset": "veryfast",
            "fit_to_voiceover": bool(voiceover),
        },
        "audio": {
            "voiceover": voiceover,
            "trim_voice_silence": bool(voiceover),
            "max_pause_ms": 250,
            "keep_pause_ms": 120,
            "bgm": bgm,
            "bgm_base_db": -16.0,
            "bgm_ducked_db": -22.5,
            "target_lufs": -14.0,
        },
        "captions": {
            "enabled": True,
            "preset": preset,
            "script": script_text,
            "cues": cues,
        },
        "scenes": scenes,
    }


def main():
    p = argparse.ArgumentParser(description="Auto-generate a long-form 16:9 project.json from script + assets")
    p.add_argument("--script", required=True, help="Script text string OR path to .txt file")
    p.add_argument("--assets-dir", help="Directory of ordered image/video assets")
    p.add_argument("--assets", nargs="*", help="Explicit list of image/video asset paths")
    p.add_argument("--voiceover", default=None, help="Path to voiceover MP3/WAV")
    p.add_argument("--preset", default=DEFAULT_CAPTION_PRESET, help="Caption preset")
    p.add_argument("--bgm", default="dark_suspense_122bpm", help="BGM track name or path")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--shot-duration", type=float, default=5.0, help="Target average shot length in seconds")
    p.add_argument("--title", default=None, help="Optional intro title card text")
    p.add_argument("--subtitle", default=None, help="Optional intro subtitle")
    p.add_argument("--outro", default=None, help="Optional end-card title")
    p.add_argument("--cta-arrow", action="store_true")
    p.add_argument("--out", "-o", required=True, help="Output project.json path")
    args = p.parse_args()

    script_text = open(args.script).read() if os.path.exists(args.script) else args.script
    assets = list(args.assets or [])
    if args.assets_dir:
        exts = ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.mp4", "*.mov", "*.webm")
        found = []
        for ex in exts:
            found.extend(glob.glob(os.path.join(args.assets_dir, ex)))
        assets.extend(sorted(found))

    proj = build_project_from_script(
        script_text=script_text,
        assets=assets,
        voiceover=args.voiceover,
        preset=args.preset,
        bgm=args.bgm,
        fps=args.fps,
        add_cta_arrow=args.cta_arrow,
        shot_duration=args.shot_duration,
        title=args.title,
        subtitle=args.subtitle,
        outro=args.outro,
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fp:
        json.dump(proj, fp, indent=2)
    print(f"Generated strict project spec -> {args.out} ({len(proj['scenes'])} scenes, {len(proj['captions']['cues'])} caption cues)")


if __name__ == "__main__":
    main()
