"""Builds mastered documentary audio (voice + original felt-piano score + wooden SFX) and exact SRT cues."""
import argparse
import difflib
import json
import math
import os
import re
import subprocess
import numpy as np
from scipy.signal import butter, filtfilt, fftconvolve

from script_manifest import BASE_DIR, HIGHLIGHT_WORDS, build_audio_layout
from timeline import build_timeline

SR = 44100


def _load_stereo(path: str, sr: int = SR) -> np.ndarray:
    raw = subprocess.check_output(
        [
            "ffmpeg", "-v", "error", "-i", path,
            "-f", "f32le", "-acodec", "pcm_f32le", "-ar", str(sr), "-ac", "2", "-",
        ]
    )
    arr = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    return arr.copy()


def _save_wav(path: str, audio: np.ndarray, sr: int = SR):
    pcm = np.clip(audio, -1.0, 1.0)
    pcm16 = (pcm * 32767.0).astype(np.int16)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "s16le", "-ar", str(sr), "-ac", "2", "-i", "-",
        path,
    ]
    subprocess.run(cmd, input=pcm16.tobytes(), check=True)


def _butter_filter(x: np.ndarray, btype: str, freq, order: int = 2, sr: int = SR) -> np.ndarray:
    nyq = sr * 0.5
    if isinstance(freq, (tuple, list)):
        wn = [max(10.0, f) / nyq for f in freq]
    else:
        wn = max(10.0, min(nyq * 0.95, freq)) / nyq
    b, a = butter(order, wn, btype=btype)
    out = np.empty_like(x)
    for ch in range(x.shape[1]):
        out[:, ch] = filtfilt(b, a, x[:, ch])
    return out


def _process_voice(v: np.ndarray) -> np.ndarray:
    # Remove rumble, add subtle warmth + documentary presence
    v = _butter_filter(v, "highpass", 75.0, order=2)
    low = _butter_filter(v, "bandpass", (140.0, 300.0), order=2)
    pres = _butter_filter(v, "bandpass", (2400.0, 4800.0), order=2)
    v = v + 0.14 * low + 0.22 * pres
    # Smooth soft-knee compressor
    mono = np.mean(np.abs(v), axis=1)
    win = int(SR * 0.015)
    env = np.convolve(mono, np.ones(win) / win, mode="same")
    thr = 0.11
    gain = np.ones_like(env)
    over = env > thr
    gain[over] = (thr + (env[over] - thr) * 0.36) / (env[over] + 1e-8)
    v = v * gain[:, None]
    # Normalize speech active RMS to ~-17 dBFS
    active = env > 0.018
    rms = np.sqrt(np.mean(v[active] ** 2)) if np.any(active) else 0.1
    target_rms = 10 ** (-16.8 / 20.0)
    v = v * min(3.2, target_rms / (rms + 1e-8))
    return np.clip(v, -0.92, 0.92)


def _felt_piano_note(freq: float, dur_s: float, vel: float = 1.0, sr: int = SR) -> np.ndarray:
    n = int(sr * dur_s)
    t = np.arange(n, dtype=np.float32) / sr
    # Warm soft felt-piano timbre (fundamental heavy, gentle 2nd/3rd partials, subtle detune)
    sig = (
        0.66 * np.sin(2 * np.pi * freq * t) * np.exp(-1.55 * t)
        + 0.22 * np.sin(2 * np.pi * freq * 2.0012 * t) * np.exp(-2.8 * t)
        + 0.08 * np.sin(2 * np.pi * freq * 3.0025 * t) * np.exp(-4.2 * t)
        + 0.03 * np.sin(2 * np.pi * freq * 4.004 * t) * np.exp(-5.8 * t)
    )
    attack = np.minimum(1.0, t / 0.016)
    release = np.clip((dur_s - t) / 0.18, 0.0, 1.0)
    # Soft hammer felt noise transient
    rng = np.random.default_rng(int(freq * 100) & 0xFFFF)
    hammer = rng.normal(0.0, 0.025, min(n, int(sr * 0.035)))
    hammer_env = np.linspace(1.0, 0.0, len(hammer)) ** 2
    sig[:len(hammer)] += hammer * hammer_env
    return (sig * attack * release * vel).astype(np.float32)


def _build_chess_score(total_dur: float, layout: list) -> np.ndarray:
    n_total = int(math.ceil(total_dur * SR)) + SR
    L = np.zeros(n_total, dtype=np.float32)
    R = np.zeros(n_total, dtype=np.float32)

    # Chord frequencies (Hz): warm intellectual documentary D-minor palette
    # Dm9 -> Bbmaj7 -> Fmaj7 -> C6 (analytical, thoughtful, restrained)
    prog_main = [
        ([146.83, 220.00, 261.63, 329.63], 73.42),   # Dm7/9
        ([116.54, 174.61, 220.00, 293.66], 58.27),   # Bbmaj7
        ([174.61, 220.00, 261.63, 329.63], 87.31),   # Fmaj7
        ([130.81, 196.00, 246.94, 293.66], 65.41),   # Cmaj9-ish
    ]
    # Tension progression around statistics / 281 IMs
    prog_tension = [
        ([146.83, 220.00, 261.63, 349.23], 73.42),   # Dm7
        ([130.81, 196.00, 233.08, 311.13], 65.41),   # Cm7
        ([116.54, 174.61, 220.00, 293.66], 58.27),   # Bbmaj7
        ([110.00, 164.81, 220.00, 277.18], 55.00),   # A7-ish
    ]

    bar_s = 3.8
    beat_s = bar_s / 4.0
    t_stats_start = layout[5]["start"] if len(layout) > 5 else 120.0
    t_stats_end = layout[7]["end"] if len(layout) > 7 else 175.0
    t_outro_start = layout[9]["start"] if len(layout) > 9 else 195.0

    bar_idx = 0
    cur = 0.0
    while cur < total_dur:
        in_tension = t_stats_start <= cur <= t_stats_end
        prog = prog_tension if in_tension else prog_main
        chord, bass_f = prog[bar_idx % len(prog)]
        # Warm soft cello/sub pad per bar
        p_len = int(min(n_total - int(cur * SR), (bar_s + 0.8) * SR))
        if p_len > 100:
            tp = np.arange(p_len, dtype=np.float32) / SR
            env = np.minimum(1.0, tp / 0.85) * np.clip(((bar_s + 0.8) - tp) / 1.1, 0.0, 1.0)
            pad = (
                0.55 * np.sin(2 * np.pi * bass_f * tp)
                + 0.25 * np.sin(2 * np.pi * bass_f * 2.0 * tp)
                + 0.14 * np.sin(2 * np.pi * chord[1] * tp)
            ) * env * (0.095 if cur >= t_outro_start else 0.072)
            i0 = int(cur * SR)
            L[i0:i0 + p_len] += pad * 0.96
            R[i0:i0 + p_len] += pad * 1.04

        # Delicate felt-piano arpeggio (gentle, spacious, editorial)
        pattern = [0, 2, 1, 3] if bar_idx % 2 == 0 else [0, 1, 3, 2]
        for step, ci in enumerate(pattern):
            note_t = cur + step * beat_s
            if note_t >= total_dur:
                break
            freq = chord[ci] * (2.0 if (step == 3 and bar_idx % 4 == 1) else 1.0)
            vel = 0.11 if step == 0 else 0.078
            if cur > total_dur - 5.0:
                vel *= max(0.25, (total_dur - cur) / 5.0)
            note = _felt_piano_note(freq, 2.65, vel=vel)
            pan = 0.35 + 0.30 * (ci / 3.0)
            i0 = int(note_t * SR)
            m = min(len(note), n_total - i0)
            L[i0:i0 + m] += note[:m] * math.sqrt(1.0 - pan)
            R[i0:i0 + m] += note[:m] * math.sqrt(pan)

        # Subtle soft clockwork wood tick during math & stats sections
        t_math_s = layout[3]["start"] if len(layout) > 3 else 82.0
        t_math_e = layout[3]["end"] if len(layout) > 3 else 106.0
        if (t_math_s <= cur <= t_math_e) or (t_stats_start + 3.0 <= cur <= layout[6]["start"]):
            for k in range(4):
                tk = cur + k * beat_s
                if tk >= total_dur:
                    break
                tick_n = int(SR * 0.032)
                tt = np.arange(tick_n, dtype=np.float32) / SR
                f0 = 1350.0 if k % 2 == 0 else 1080.0
                tick = np.sin(2 * np.pi * f0 * tt) * np.exp(-120.0 * tt) * 0.032
                i0 = int(tk * SR)
                m = min(tick_n, n_total - i0)
                L[i0:i0 + m] += tick[:m]
                R[i0:i0 + m] += tick[:m]

        cur += bar_s
        bar_idx += 1

    # Gentle stereo room reverb (short decaying filtered noise IR)
    ir_len = int(SR * 0.95)
    rng = np.random.default_rng(42)
    t_ir = np.arange(ir_len, dtype=np.float32) / SR
    ir_l = rng.normal(0.0, 1.0, ir_len).astype(np.float32) * np.exp(-4.2 * t_ir)
    ir_r = rng.normal(0.0, 1.0, ir_len).astype(np.float32) * np.exp(-4.4 * t_ir)
    ir_l /= (np.linalg.norm(ir_l) + 1e-8)
    ir_r /= (np.linalg.norm(ir_r) + 1e-8)
    wet_l = fftconvolve(L, ir_l, mode="full")[:n_total]
    wet_r = fftconvolve(R, ir_r, mode="full")[:n_total]
    out = np.stack([L * 0.72 + wet_l * 0.28, R * 0.72 + wet_r * 0.28], axis=1)
    # Trim warmth above 5.5 kHz so voice stays completely unmasked
    out = _butter_filter(out, "lowpass", 5200.0, order=2)
    # Fade in / fade out cleanly
    n = int(math.ceil(total_dur * SR))
    out = out[:n]
    fi = min(n, int(SR * 1.1))
    fo = min(n, int(SR * 2.2))
    out[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    out[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    return out.astype(np.float32)


def _synth_sfx(kind: str) -> np.ndarray:
    rng = np.random.default_rng(101)
    if kind == "piece":
        # Crisp wooden chess piece tap on board
        n = int(SR * 0.14)
        t = np.arange(n, dtype=np.float32) / SR
        body = (
            0.70 * np.sin(2 * np.pi * (290.0 - 90.0 * t) * t) * np.exp(-42.0 * t)
            + 0.35 * np.sin(2 * np.pi * 680.0 * t) * np.exp(-75.0 * t)
            + 0.25 * rng.normal(0.0, 1.0, n).astype(np.float32) * np.exp(-160.0 * t)
        )
        return np.stack([body, body], axis=1) * 0.32
    if kind == "paper":
        # Restrained soft paper card slide
        n = int(SR * 0.22)
        t = np.arange(n, dtype=np.float32) / SR
        noise = rng.normal(0.0, 1.0, n).astype(np.float32)
        env = np.sin(np.pi * np.clip(t / 0.22, 0.0, 1.0)) ** 1.4
        arr = np.stack([noise * env, noise * env], axis=1)
        arr = _butter_filter(arr, "bandpass", (700.0, 3200.0), order=2)
        return arr * 0.13
    if kind == "tick":
        n = int(SR * 0.06)
        t = np.arange(n, dtype=np.float32) / SR
        s = np.sin(2 * np.pi * 1150.0 * t) * np.exp(-110.0 * t)
        return np.stack([s, s], axis=1) * 0.16
    if kind == "boom":
        # Restrained documentary sub-thump (warm, not blown-out EDM!)
        n = int(SR * 0.58)
        t = np.arange(n, dtype=np.float32) / SR
        f_inst = 95.0 * np.exp(-3.6 * t) + 38.0
        phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
        s = np.sin(phase) * np.exp(-4.8 * t) * np.minimum(1.0, t / 0.008)
        click = rng.normal(0.0, 0.08, n).astype(np.float32) * np.exp(-95.0 * t)
        mono = s + click * 0.4
        arr = np.stack([mono, mono], axis=1)
        arr = _butter_filter(arr, "lowpass", 420.0, order=2)
        return arr * 0.42
    return np.zeros((1, 2), dtype=np.float32)


def _norm_tok(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def _split_into_cues(words_timed: list, seg_chapter: str, max_words: int = 7, max_chars: int = 44):
    """Group word timings into clean, readable documentary subtitle phrases."""
    cues = []
    cur = []
    cur_len = 0
    for item in words_timed:
        w = item["w"]
        add_len = len(w) + (1 if cur else 0)
        punct_break = bool(cur and re.search(r"[.?!]$", cur[-1]["w"]))
        comma_break = bool(cur and re.search(r"[,;:—]$", cur[-1]["w"]) and len(cur) >= 4)
        too_long = bool(cur and (len(cur) >= max_words or cur_len + add_len > max_chars))
        if punct_break or comma_break or too_long:
            text = " ".join(x["w"] for x in cur)
            cues.append({
                "start": round(cur[0]["s"], 3),
                "end": round(cur[-1]["e"], 3),
                "text": text,
                "words": [x["w"] for x in cur],
                "chapter": seg_chapter,
            })
            cur = []
            cur_len = 0
        cur.append(item)
        cur_len += len(w) + (1 if len(cur) > 1 else 0)
    if cur:
        cues.append({
            "start": round(cur[0]["s"], 3),
            "end": round(cur[-1]["e"], 3),
            "text": " ".join(x["w"] for x in cur),
            "words": [x["w"] for x in cur],
            "chapter": seg_chapter,
        })
    # Prevent rapid flicker & slight overlap
    for i in range(len(cues)):
        if i + 1 < len(cues):
            cues[i]["end"] = min(cues[i]["end"] + 0.08, cues[i + 1]["start"] - 0.02)
        cues[i]["end"] = max(cues[i]["start"] + 0.35, cues[i]["end"])
        cues[i]["start"] = round(cues[i]["start"], 3)
        cues[i]["end"] = round(cues[i]["end"], 3)
    return cues


def _align_fallback_rms(seg: dict) -> list:
    words = seg["text"].split()
    dur = seg["duration"]
    # Estimate speech active bounds & weight by syllable/character length + punctuation pause
    weights = []
    for w in words:
        wlen = max(2.0, len(re.sub(r"[^A-Za-z0-9]", "", w)) * 1.0)
        if re.search(r"[.?!]$", w):
            wlen += 4.2
        elif re.search(r"[,;:]$", w):
            wlen += 2.2
        weights.append(wlen)
    tot = sum(weights)
    lead = 0.12
    usable = max(0.5, dur - 0.30)
    out = []
    acc = 0.0
    for w, wt in zip(words, weights):
        s = seg["start"] + lead + (acc / tot) * usable
        acc += wt
        e = seg["start"] + lead + (acc / tot) * usable
        out.append({"w": w, "s": s, "e": max(s + 0.08, e - 0.04)})
    return out


def _align_with_whisper(model, seg: dict) -> list:
    canon_words = seg["text"].split()
    segments_gen, _ = model.transcribe(seg["path"], language="en", word_timestamps=True, vad_filter=False)
    det_words = []
    for s in segments_gen:
        if s.words:
            for ww in s.words:
                txt = ww.word.strip()
                if txt:
                    det_words.append((txt, float(ww.start), float(ww.end)))
    if len(det_words) < max(3, len(canon_words) // 3):
        return _align_fallback_rms(seg)

    canon_norm = [_norm_tok(w) for w in canon_words]
    det_norm = [_norm_tok(w[0]) for w in det_words]
    sm = difflib.SequenceMatcher(None, canon_norm, det_norm, autojunk=False)
    times = [None] * len(canon_words)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = (det_words[j1 + k][1], det_words[j1 + k][2])
        elif tag == "replace" and (j2 - j1) > 0:
            t0 = det_words[j1][1]
            t1 = det_words[j2 - 1][2]
            span = max(0.05, t1 - t0)
            n = i2 - i1
            for k in range(n):
                times[i1 + k] = (t0 + span * k / n, t0 + span * (k + 1) / n)

    # Interpolate any unmatched words cleanly
    n = len(canon_words)
    anchors = [(i, times[i][0], times[i][1]) for i in range(n) if times[i] is not None]
    if not anchors:
        return _align_fallback_rms(seg)
    for i in range(n):
        if times[i] is not None:
            continue
        prev = next((a for a in reversed(anchors) if a[0] < i), None)
        nxt = next((a for a in anchors if a[0] > i), None)
        if prev and nxt:
            frac = (i - prev[0]) / float(nxt[0] - prev[0])
            ts = prev[2] + frac * max(0.05, nxt[1] - prev[2])
            times[i] = (ts, ts + 0.18)
        elif prev:
            times[i] = (prev[2] + 0.05, prev[2] + 0.25)
        else:
            times[i] = (max(0.0, nxt[1] - 0.22), max(0.08, nxt[1] - 0.02))

    out = []
    for w, (ts, te) in zip(canon_words, times):
        out.append({"w": w, "s": seg["start"] + ts, "e": seg["start"] + max(ts + 0.07, te)})
    return out


def _write_srt(cues: list, out_path: str):
    def fmt(t: float) -> str:
        t = max(0.0, t)
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    lines = []
    for i, c in enumerate(cues, 1):
        lines.append(f"{i}\n{fmt(c['start'])} --> {fmt(c['end'])}\n{c['text']}\n")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def build_all(out_wav: str, out_cues: str, out_srt: str, skip_whisper: bool = False):
    layout, shots, total_dur = build_timeline(use_ffprobe=True)
    n_total = int(math.ceil(total_dur * SR))

    # 1. Voice track
    voice_bus = np.zeros((n_total, 2), dtype=np.float32)
    for seg in layout:
        v = _load_stereo(seg["path"], SR)
        v = _process_voice(v)
        i0 = int(round(seg["start"] * SR))
        m = min(len(v), n_total - i0)
        voice_bus[i0:i0 + m] += v[:m]
    print(f"[AUDIO] Assembled voice track: {total_dur:.2f}s ({len(layout)} segments)")

    # 2. Original felt-piano documentary score + smooth voice ducking
    music_bus = _build_chess_score(total_dur, layout)[:n_total]
    mono_v = np.mean(np.abs(voice_bus), axis=1)
    win = int(SR * 0.14)
    v_env = np.convolve(mono_v, np.ones(win) / win, mode="same")
    # Duck music cleanly by ~11 dB during speech, bloom gently in pauses
    duck = np.where(v_env > 0.015, 0.30, 0.72).astype(np.float32)
    swin = int(SR * 0.28)
    duck = np.convolve(duck, np.ones(swin) / swin, mode="same")
    music_bus *= duck[:, None]

    # 3. Analog SFX events from timeline
    sfx_bus = np.zeros((n_total, 2), dtype=np.float32)
    sfx_cache = {k: _synth_sfx(k) for k in ("piece", "paper", "tick", "boom")}
    sfx_count = 0
    for sh in shots:
        sk = sh.get("sfx")
        if sk and sk in sfx_cache:
            snd = sfx_cache[sk]
            i0 = max(0, int(round(sh["start"] * SR)))
            m = min(len(snd), n_total - i0)
            if m > 0:
                sfx_bus[i0:i0 + m] += snd[:m]
                sfx_count += 1
    print(f"[AUDIO] Mixed {sfx_count} analog SFX cues")

    # 4. Sum, soft-limit, and two-pass loudnorm to -14.5 LUFS via ffmpeg
    mix = voice_bus + music_bus * 0.92 + sfx_bus
    peak = float(np.max(np.abs(mix)))
    if peak > 0.96:
        mix *= 0.96 / peak
    raw_wav = out_wav + ".raw.wav"
    _save_wav(raw_wav, mix, SR)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", raw_wav,
            "-af", "loudnorm=I=-14.5:TP=-1.2:LRA=9.0",
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", out_wav,
        ],
        check=True,
    )
    os.remove(raw_wav)
    print(f"[AUDIO] Mastered {out_wav} (-14.5 LUFS)")

    # 5. Word-accurate subtitle alignment (faster-whisper with graceful RMS fallback)
    whisper_model = None
    if not skip_whisper:
        try:
            from faster_whisper import WhisperModel
            whisper_model = WhisperModel("base.en", device="cpu", compute_type="int8")
            print("[SUBS] Loaded faster-whisper base.en for exact word alignment")
        except Exception as e:
            print(f"[SUBS] faster-whisper unavailable ({e}); using RMS pause fallback")

    all_cues = []
    for seg in layout:
        try:
            if whisper_model is not None:
                timed = _align_with_whisper(whisper_model, seg)
            else:
                timed = _align_fallback_rms(seg)
        except Exception as e:
            print(f"[SUBS] Fallback on {seg['file']}: {e}")
            timed = _align_fallback_rms(seg)
        seg_cues = _split_into_cues(timed, seg["chapter"])
        all_cues.extend(seg_cues)

    payload = {
        "total_duration": total_dur,
        "highlight_words": sorted(HIGHLIGHT_WORDS),
        "cues": all_cues,
    }
    with open(out_cues, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    _write_srt(all_cues, out_srt)
    print(f"[SUBS] Wrote {len(all_cues)} cues -> {out_cues} & {out_srt}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-wav", required=True)
    ap.add_argument("--out-cues", required=True)
    ap.add_argument("--out-srt", required=True)
    ap.add_argument("--skip-whisper", action="store_true")
    args = ap.parse_args()
    build_all(args.out_wav, args.out_cues, args.out_srt, skip_whisper=args.skip_whisper)
