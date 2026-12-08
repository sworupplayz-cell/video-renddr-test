#!/usr/bin/env python3
"""
Long-Form 16:9 Video Production Engine (CLI).

Usage:
  # Full render (video + mastered audio):
  python3 render_video.py <project.json> --out output.mp4 [--fps 30] [--draft]

  # Parallel / GitHub Actions building blocks:
  python3 render_video.py <project.json> --print-plan --out unused
  python3 render_video.py <project.json> --audio-only --out master.wav
  python3 render_video.py <project.json> --video-only --start-frame 0 --end-frame 1800 --out chunk.mp4

Pipeline:
  1. Strict schema & pacing validation (long-form 16:9 rules)
  2. Optional voiceover dead-air tightening (natural long-form breaths)
  3. Automatic caption chunking & audio alignment (if script text provided without cues)
  4. Timeline compilation & automatic transition + sub-beat SFX scheduling
  5. Studio audio mastering (voice EQ/compression, crossfaded BGM ducking, SFX mix, -14 LUFS)
  6. Frame-exact 1920x1080 rendering (scenes + transitions + captions) streamed to H.264 MP4
"""
import os
import sys
import json
import math
import time
import shutil
import argparse
import tempfile
import subprocess
import numpy as np

TOOLKIT_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLKIT_DIR not in sys.path:
    sys.path.insert(0, TOOLKIT_DIR)

from config import (
    DEFAULT_WIDTH,
    DEFAULT_HEIGHT,
    DEFAULT_FPS,
    DEFAULT_CAPTION_PRESET,
    TRANSITION_SFX_MAP,
    CAPTION_PRESETS,
)
from schema import validate_project, resolve_path
from core.scenes import SceneRenderer
from core.transitions import render_transition
from core.captions import CaptionRenderer, auto_chunk_script, align_chunks_to_audio
from core.audio_engine import build_master_audio, load_audio_stereo, trim_dead_air, save_wav_stereo


def ensure_ffmpeg():
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return
    print("[INFO] ffmpeg not found in PATH — attempting quick apt install...")
    subprocess.run("sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg", shell=True, check=True)


def compile_timeline(scenes: list):
    """
    Computes exact [start, end) intervals for every scene.
    Transitions occur seamlessly across the final `t_dur/2` of scene i-1 and initial `t_dur/2` of scene i
    (without shrinking total video duration or drifting audio sync!).
    """
    entries = []
    cur = 0.0
    for idx, sc in enumerate(scenes):
        dur = float(sc["duration"])
        tr = sc.get("transition_in", "hard_beat_cut" if idx > 0 else "none")
        if isinstance(tr, dict):
            tr_type = tr.get("type", "hard_beat_cut")
            tr_dur = float(tr.get("duration", 0.24))
            tr_sfx = tr.get("sfx", None)
        else:
            tr_type = tr
            tr_dur = float(sc.get("transition_duration", 0.24))
            tr_sfx = sc.get("transition_sfx", None)

        if idx == 0 or tr_type == "none":
            tr_type = "none"
            tr_dur = 0.0
        elif tr_type == "hard_beat_cut":
            tr_dur = min(0.16, dur * 0.4)
        else:
            prev_dur = float(scenes[idx - 1]["duration"])
            tr_dur = min(tr_dur, prev_dur * 0.45, dur * 0.45)

        entries.append({
            "idx": idx,
            "scene": sc,
            "start": cur,
            "end": cur + dur,
            "duration": dur,
            "tr_type": tr_type,
            "tr_dur": tr_dur,
            "tr_sfx": tr_sfx,
        })
        cur += dur
    return entries, cur


def prepare_project(project_path: str, fps_override: int = None, draft: bool = False,
                    strict: bool = True, tmp_dir: str = None) -> dict:
    """
    Loads, validates, and prepares the timeline. Shared by full, audio-only,
    plan-only, and chunked video-only renders so every mode agrees on timing.
    """
    with open(project_path, "r", encoding="utf-8") as fp:
        project = json.load(fp)
    base_dir = os.path.dirname(os.path.abspath(project_path))

    errors, warnings = validate_project(project, base_dir=base_dir, strict=strict)
    print(f"=== STRICT VALIDATION: {len(errors)} error(s), {len(warnings)} warning(s) ===")
    for w in warnings:
        print(f"  [WARN] {w}")

    meta = project.get("meta", {})
    width = int(meta.get("width", DEFAULT_WIDTH))
    height = int(meta.get("height", DEFAULT_HEIGHT))
    fps = int(fps_override or meta.get("fps", DEFAULT_FPS))
    if draft:
        width, height = width // 2, height // 2
        fps = min(fps, 24)
        print(f"[DRAFT MODE] Rendering preview at {width}x{height} @ {fps}fps")

    scenes = project["scenes"]
    timeline, total_dur = compile_timeline(scenes)

    audio_cfg = project.get("audio", {})
    voice_path = audio_cfg.get("voiceover")
    tmp_dir = tmp_dir or tempfile.mkdtemp(prefix="vtoolkit_")
    processed_voice_wav = None

    if voice_path:
        vp = resolve_path(voice_path, base_dir)
        if os.path.exists(vp):
            if audio_cfg.get("trim_voice_silence", False):
                sr = 44100
                v_raw = load_audio_stereo(vp, sr)
                v_trim = trim_dead_air(
                    v_raw,
                    sr,
                    max_pause_ms=int(audio_cfg.get("max_pause_ms", 250)),
                    keep_pause_ms=int(audio_cfg.get("keep_pause_ms", 120)),
                )
                processed_voice_wav = os.path.join(tmp_dir, "voice_trimmed.wav")
                save_wav_stereo(processed_voice_wav, v_trim, sr)
                print(f"[AUDIO] Trimmed voiceover dead air: {len(v_raw)/sr:.2f}s -> {len(v_trim)/sr:.2f}s")
            else:
                processed_voice_wav = vp

    # Optionally stretch/scale scene durations proportionally to match voiceover length
    if processed_voice_wav and meta.get("fit_to_voiceover", False):
        sr = 44100
        v_dur = len(load_audio_stereo(processed_voice_wav, sr)) / float(sr)
        if v_dur > 1.0 and abs(v_dur - total_dur) > 0.25:
            ratio = (v_dur + 0.15) / total_dur
            for sc in scenes:
                sc["duration"] = round(float(sc["duration"]) * ratio, 3)
            timeline, total_dur = compile_timeline(scenes)
            print(f"[TIMELINE] Fitted scenes to voiceover duration: {total_dur:.2f}s")

    return {
        "project": project,
        "base_dir": base_dir,
        "meta": meta,
        "width": width,
        "height": height,
        "fps": fps,
        "scenes": scenes,
        "timeline": timeline,
        "total_dur": total_dur,
        "audio_cfg": audio_cfg,
        "processed_voice_wav": processed_voice_wav,
        "tmp_dir": tmp_dir,
    }


def prepare_captions(project: dict, total_dur: float, processed_voice_wav: str = None) -> list:
    """Explicit cues OR auto-chunked + audio-aligned from script text."""
    cap_cfg = project.get("captions", {})
    cap_enabled = cap_cfg.get("enabled", True)
    cap_preset = cap_cfg.get("preset", DEFAULT_CAPTION_PRESET)
    cues = cap_cfg.get("cues", [])

    if cap_enabled and not cues and cap_cfg.get("script"):
        preset_cfg = CAPTION_PRESETS.get(cap_preset, {})
        max_w = int(cap_cfg.get("max_words_per_cue", preset_cfg.get("max_words_per_cue", 6)))
        max_c = int(cap_cfg.get("max_chars_per_cue", preset_cfg.get("max_chars_per_cue", 42)))
        chunks = auto_chunk_script(cap_cfg["script"], max_words=max_w, max_chars=max_c)
        cues = align_chunks_to_audio(chunks, total_dur, wav_path=processed_voice_wav)
        print(f"[CAPTIONS] Auto-chunked script into {len(cues)} cues ({cap_preset})")
    return cues


def collect_sfx_events(timeline: list, scene_renderer: SceneRenderer, audio_cfg: dict) -> list:
    sfx_events = []
    for ent in timeline:
        if ent["idx"] > 0 and ent["tr_type"] not in ("none",):
            sfx_name = ent["tr_sfx"] if ent["tr_sfx"] is not None else TRANSITION_SFX_MAP.get(ent["tr_type"])
            if sfx_name and sfx_name != "none":
                sfx_t = max(0.0, ent["start"] - ent["tr_dur"] * 0.55)
                sfx_events.append((sfx_t, sfx_name, float(audio_cfg.get("transition_sfx_db", -5.5))))
        sfx_events.extend(scene_renderer.collect_scene_sfx(ent["scene"], ent["start"]))

    for cs in audio_cfg.get("sfx", []):
        sfx_events.append((float(cs["at"]), cs["sound"], float(cs.get("gain_db", -5.0))))
    return sfx_events


def render_project(
    project_path: str,
    out_mp4: str,
    fps_override: int = None,
    draft: bool = False,
    strict: bool = True,
    video_only: bool = False,
    audio_only: bool = False,
    print_plan: bool = False,
    start_frame: int = 0,
    end_frame: int = None,
    crf_override: int = None,
    preset_override: str = None,
):
    ensure_ffmpeg()
    t0_wall = time.time()
    tmp_dir = tempfile.mkdtemp(prefix="vtoolkit_")

    try:
        ctx = prepare_project(project_path, fps_override, draft, strict, tmp_dir=tmp_dir)
        project = ctx["project"]
        meta = ctx["meta"]
        width, height, fps = ctx["width"], ctx["height"], ctx["fps"]
        scenes, timeline, total_dur = ctx["scenes"], ctx["timeline"], ctx["total_dur"]
        audio_cfg = ctx["audio_cfg"]
        base_dir = ctx["base_dir"]
        processed_voice_wav = ctx["processed_voice_wav"]
        total_frames = int(round(total_dur * fps))

        if print_plan:
            plan = {
                "width": width,
                "height": height,
                "fps": fps,
                "total_frames": total_frames,
                "total_duration": round(total_dur, 6),
                "scenes": len(scenes),
            }
            print("RENDER_PLAN=" + json.dumps(plan))
            return plan

        if audio_only:
            os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
            scene_renderer = SceneRenderer(width=width, height=height, fps=fps, base_dir=base_dir)
            sfx_events = collect_sfx_events(timeline, scene_renderer, audio_cfg)
            print(f"[AUDIO] Mastering {total_dur:.2f}s audio with {len(sfx_events)} synced SFX events...")
            build_master_audio(
                total_duration=total_dur,
                output_wav_path=out_mp4,
                voiceover_path=processed_voice_wav,
                bgm_spec=audio_cfg.get("bgm", "dark_suspense_122bpm"),
                sfx_events=sfx_events,
                audio_opts=audio_cfg,
                base_dir=base_dir,
            )
            print(f"[SUCCESS] Wrote mastered audio {out_mp4}")
            return out_mp4

        # 3. Captions preparation (explicit cues OR auto-chunked + audio-aligned from script!)
        cap_cfg = project.get("captions", {})
        cap_enabled = cap_cfg.get("enabled", True)
        cap_preset = cap_cfg.get("preset", DEFAULT_CAPTION_PRESET)
        cap_overrides = cap_cfg.get("overrides", {})
        cues = prepare_captions(project, total_dur, processed_voice_wav)

        # 4. Collect ALL synchronized SFX events (transitions + scene beats + custom cues)
        scene_renderer = SceneRenderer(width=width, height=height, fps=fps, base_dir=base_dir)
        sfx_events = collect_sfx_events(timeline, scene_renderer, audio_cfg)

        # 5. Master broadcast audio track (skipped for video-only chunks)
        master_wav = None
        if not video_only:
            master_wav = os.path.join(tmp_dir, "master_audio.wav")
            print(f"[AUDIO] Mastering {total_dur:.2f}s audio with {len(sfx_events)} synced SFX events...")
            build_master_audio(
                total_duration=total_dur,
                output_wav_path=master_wav,
                voiceover_path=processed_voice_wav,
                bgm_spec=audio_cfg.get("bgm", "dark_suspense_122bpm"),
                sfx_events=sfx_events,
                audio_opts=audio_cfg,
                base_dir=base_dir,
            )

        # 6. Stream rendered frames directly into FFmpeg H.264 encoder
        caption_renderer = CaptionRenderer(cap_preset, width=width, height=height, overrides=cap_overrides) if cap_enabled else None
        os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
        crf = str(crf_override if crf_override is not None else meta.get("crf", 18))
        preset_enc = preset_override or ("ultrafast" if draft else str(meta.get("x264_preset", "veryfast")))
        if draft:
            crf = "23"

        start_frame = max(0, int(start_frame))
        end_frame = total_frames if end_frame is None else min(total_frames, int(end_frame))
        if end_frame <= start_frame:
            raise ValueError(f"Invalid frame range [{start_frame}, {end_frame}) of {total_frames} frames")
        n_out_frames = end_frame - start_frame

        ff_cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "bgr24",
            "-s", f"{width}x{height}",
            "-r", str(fps),
            "-i", "pipe:0",
        ]
        if master_wav is not None:
            ff_cmd += ["-i", master_wav]
        ff_cmd += [
            "-c:v", "libx264", "-preset", preset_enc, "-crf", crf,
            "-pix_fmt", "yuv420p",
        ]
        if master_wav is not None:
            ff_cmd += [
                "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
                "-movflags", "+faststart",
                "-shortest",
            ]
        else:
            ff_cmd += ["-movflags", "+faststart"]
        ff_cmd += [out_mp4]
        proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

        print(
            f"[VIDEO] Rendering frames {start_frame}-{end_frame - 1}/{total_frames} "
            f"({n_out_frames} frames, {width}x{height} @ {fps}fps, {len(scenes)} scenes)..."
        )

        # Pre-index transition windows around cut boundaries
        tr_windows = []
        for i in range(1, len(timeline)):
            ent = timeline[i]
            if ent["tr_type"] == "none" or ent["tr_dur"] <= 0:
                continue
            cut_t = ent["start"]
            if ent["tr_type"] == "hard_beat_cut":
                tr_windows.append((cut_t, cut_t + ent["tr_dur"], i - 1, i, ent["tr_type"]))
            else:
                half = ent["tr_dur"] * 0.5
                tr_windows.append((cut_t - half, cut_t + half, i - 1, i, ent["tr_type"]))
        tr_windows.sort(key=lambda w: w[0])

        try:
            for fidx in range(start_frame, end_frame):
                t = fidx / float(fps)

                active_tr = None
                for w0, w1, idx_a, idx_b, tr_type in tr_windows:
                    if w0 > t:
                        break
                    if w0 <= t < w1:
                        active_tr = (w0, w1, idx_a, idx_b, tr_type)
                        break

                if active_tr is not None:
                    w0, w1, idx_a, idx_b, tr_type = active_tr
                    prog = (t - w0) / max(1e-5, (w1 - w0))
                    ent_a = timeline[idx_a]
                    ent_b = timeline[idx_b]
                    la = min(ent_a["duration"] - 0.001, max(0.0, t - ent_a["start"]))
                    lb = min(ent_b["duration"] - 0.001, max(0.0, t - ent_b["start"]))
                    fa = scene_renderer.render_frame(ent_a["scene"], la, t)
                    fb = scene_renderer.render_frame(ent_b["scene"], lb, t)
                    frame = render_transition(fa, fb, prog, tr_type)
                else:
                    ent = timeline[-1]
                    for cand in timeline:
                        if cand["start"] > t:
                            break
                        if cand["start"] <= t < cand["end"]:
                            ent = cand
                            break
                    local_t = max(0.0, t - ent["start"])
                    frame = scene_renderer.render_frame(ent["scene"], local_t, t)

                if caption_renderer is not None and cues:
                    frame = caption_renderer.render_on_frame(frame, cues, t)

                proc.stdin.write(frame.tobytes())

                done = fidx - start_frame + 1
                if done % max(1, fps * 3) == 0 or fidx == end_frame - 1:
                    pct = 100.0 * done / n_out_frames
                    elapsed = time.time() - t0_wall
                    rfps = done / max(0.01, elapsed)
                    print(f"  Progress: {done}/{n_out_frames} ({pct:5.1f}%) | {rfps:.1f} render-fps | {elapsed:.1f}s elapsed")
        finally:
            proc.stdin.close()
            ret = proc.wait()
            if ret != 0:
                raise RuntimeError(f"FFmpeg encoding failed with exit code {ret}")

        elapsed = time.time() - t0_wall
        size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
        print(f"\n[SUCCESS] Rendered {out_mp4} ({size_mb:.2f} MB) in {elapsed:.1f}s!")

        if not video_only:
            ebur = subprocess.run(["ffmpeg", "-i", out_mp4, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
            lufs = [l.strip() for l in ebur.splitlines() if l.strip().startswith(("I:", "LRA:", "Peak:"))]
            print("[AUDIO AUDIT]", " | ".join(lufs[-3:]))
        return out_mp4
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Long-form 16:9 Video Renderer")
    parser.add_argument("project", help="Path to project.json")
    parser.add_argument("--out", "-o", required=False, default=None,
                        help="Output MP4/WAV path (required unless --print-plan is used)")
    parser.add_argument("--fps", type=int, default=None, help="Override FPS (24, 30, or 60)")
    parser.add_argument("--draft", action="store_true", help="Fast half-res preview render")
    parser.add_argument("--no-strict", action="store_true", help="Allow warnings/non-fatal errors")
    parser.add_argument("--video-only", action="store_true", help="Render video without audio (for chunks)")
    parser.add_argument("--audio-only", action="store_true", help="Render mastered WAV audio only")
    parser.add_argument("--print-plan", action="store_true", help="Print RENDER_PLAN=<json> and exit")
    parser.add_argument("--start-frame", type=int, default=0, help="First frame to render (inclusive)")
    parser.add_argument("--end-frame", type=int, default=None, help="Last frame to render (exclusive)")
    parser.add_argument("--crf", type=int, default=None, help="Override x264 CRF")
    parser.add_argument("--x264-preset", default=None, help="Override x264 preset (e.g. veryfast)")
    args = parser.parse_args()
    if not args.print_plan and not args.out:
        parser.error("--out/-o is required for rendering (omit only with --print-plan)")
    render_project(
        args.project,
        args.out,
        fps_override=args.fps,
        draft=args.draft,
        strict=not args.no_strict,
        video_only=args.video_only,
        audio_only=args.audio_only,
        print_plan=args.print_plan,
        start_frame=args.start_frame,
        end_frame=args.end_frame,
        crf_override=args.crf,
        preset_override=args.x264_preset,
    )


if __name__ == "__main__":
    main()
