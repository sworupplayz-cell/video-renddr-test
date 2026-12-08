"""
Studio-Grade Audio Mastering Engine for Anime Anxiety Shorts:
- Voiceover normalization, optional dead-air jump-cut silence tightening, vocal EQ + compression
- Seamless BGM looping with smooth sidechain ducking (-12 to -14 dB below active voice!)
- Sample-accurate SFX layering synced to every transition, character swap, panel slam, and impact hit
- Final EBU R128 loudness mastering (-14.0 LUFS / -1.0 dBTP) for YouTube Shorts
"""
import os
import math
import subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

from config import AUDIO_CONFIG, SFX_DIR, BGM_DIR


def _db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def load_audio_stereo(path: str, sr: int = 44100) -> np.ndarray:
    """Loads any audio file (mp3, wav, m4a, ogg, mp4) as float32 stereo numpy array [-1, 1]."""
    cmd = [
        "ffmpeg", "-v", "error", "-i", path,
        "-ac", "2", "-ar", str(sr),
        "-f", "f32le", "-"
    ]
    raw = subprocess.check_output(cmd)
    arr = np.frombuffer(raw, dtype=np.float32)
    if len(arr) == 0:
        return np.zeros((1, 2), dtype=np.float32)
    n = (len(arr) // 2) * 2
    return arr[:n].reshape(-1, 2).copy()


def save_wav_stereo(path: str, audio: np.ndarray, sr: int = 44100):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    clipped = np.clip(audio, -0.999, 0.999)
    pcm = (clipped * 32767.0).astype(np.int16)
    wavfile.write(path, sr, pcm)


def _loop_audio_seamless(bgm: np.ndarray, n_samples: int, sr: int, crossfade_s: float = 0.5) -> np.ndarray:
    """
    Overlap-add looping with an equal-power crossfade at every seam.

    Long-form videos loop the bundled BGM dozens/hundreds of times; a hard
    tile would click at every boundary. The crossfade window fades the tail of
    each pass into the head of the next while preserving total duration.
    """
    length = len(bgm)
    if length < sr * 2 or n_samples <= length:
        reps = int(math.ceil(n_samples / float(max(1, length)))) + 1
        return np.tile(bgm, (reps, 1))[:n_samples]

    xf = min(int(crossfade_s * sr), length // 3)
    if xf < 16:
        reps = int(math.ceil(n_samples / float(length))) + 1
        return np.tile(bgm, (reps, 1))[:n_samples]

    hop = length - xf
    fade_in = np.sin(np.linspace(0.0, math.pi * 0.5, xf, dtype=np.float32))[:, None]
    fade_out = np.cos(np.linspace(0.0, math.pi * 0.5, xf, dtype=np.float32))[:, None]
    window = np.ones((length, 1), dtype=np.float32)
    window[:xf] = fade_in
    window[-xf:] = fade_out

    reps = int(math.ceil(n_samples / float(hop))) + 1
    out = np.zeros((reps * hop + xf, bgm.shape[1]), dtype=np.float32)
    weighted = (bgm * window).astype(np.float32)
    for k in range(reps):
        out[k * hop:k * hop + length] += weighted
    return out[:n_samples]


def trim_dead_air(audio: np.ndarray, sr: int = 44100, thresh_db: float = -34.0, max_pause_ms: int = 140, keep_pause_ms: int = 75) -> np.ndarray:
    """
    Removes long pauses (> max_pause_ms) in voiceover down to crisp keep_pause_ms breaths
    with 8ms crossfades so there are zero clicks and <2% dead air (exact Anime Anxiety pace!).
    """
    mono = np.mean(np.abs(audio), axis=1)
    win = int(sr * 0.015)  # 15ms RMS window
    if len(mono) < win * 4:
        return audio
    kernel = np.ones(win, dtype=np.float32) / win
    env = np.convolve(mono, kernel, mode="same")
    thresh = _db_to_lin(thresh_db) * max(0.05, float(np.percentile(env, 95)))
    silent = env < thresh

    max_pause_samp = int(sr * max_pause_ms / 1000.0)
    keep_samp = int(sr * keep_pause_ms / 1000.0)
    fade_samp = int(sr * 0.008)

    # Run-length encode silent regions
    out_chunks = []
    n = len(audio)
    i = 0
    while i < n:
        if not silent[i]:
            j = i
            while j < n and not silent[j]:
                j += 1
            out_chunks.append(audio[i:j])
            i = j
        else:
            j = i
            while j < n and silent[j]:
                j += 1
            seg_len = j - i
            # Trim leading/trailing silence tightly, shorten middle pauses > max_pause_samp
            if i == 0:
                keep = min(seg_len, int(sr * 0.04))
                if keep > 0:
                    out_chunks.append(audio[j - keep:j])
            elif j == n:
                keep = min(seg_len, int(sr * 0.08))
                if keep > 0:
                    out_chunks.append(audio[i:i + keep])
            elif seg_len > max_pause_samp:
                half = keep_samp // 2
                left_seg = audio[i:i + half].copy()
                right_seg = audio[j - (keep_samp - half):j].copy()
                # Micro fade at seam
                f = min(fade_samp, len(left_seg), len(right_seg))
                if f > 2:
                    ramp = np.linspace(1.0, 0.0, f, dtype=np.float32)[:, None]
                    left_seg[-f:] *= ramp
                    right_seg[:f] *= (1.0 - ramp)
                out_chunks.append(left_seg)
                out_chunks.append(right_seg)
            else:
                out_chunks.append(audio[i:j])
            i = j

    if not out_chunks:
        return audio
    return np.concatenate(out_chunks, axis=0)


def process_voice_chain(voice: np.ndarray, sr: int = 44100) -> np.ndarray:
    """Broadcast narrator chain: 85Hz high-pass -> presence clarity -> tight soft-knee compression."""
    # 1. Clean high-pass at 85Hz to remove rumble
    b, a = butter(2, 85.0 / (sr * 0.5), btype="high")
    v = filtfilt(b, a, voice, axis=0).astype(np.float32)

    # 2. Gentle vocal presence shelf boost around 3kHz
    b_bp, a_bp = butter(2, [2200.0 / (sr * 0.5), 5500.0 / (sr * 0.5)], btype="band")
    presence = filtfilt(b_bp, a_bp, v, axis=0).astype(np.float32)
    v = v + presence * 0.22

    # 3. Tight dynamic compression (targets Anime Anxiety LRA ~2.5-3.2 LU!)
    peak = max(1e-5, float(np.max(np.abs(v))))
    v = v / peak * 0.85
    # Fast RMS envelope follower for smooth compression
    abs_m = np.max(np.abs(v), axis=1)
    win = int(sr * 0.03)
    env = np.convolve(abs_m, np.ones(win, dtype=np.float32) / win, mode="same")
    thresh = 0.18
    ratio = 3.8
    gain = np.where(env > thresh, (thresh + (env - thresh) / ratio) / np.maximum(env, 1e-6), 1.0)
    # Smooth gain curve to prevent pumping
    sm = int(sr * 0.025)
    gain = np.convolve(gain, np.ones(sm, dtype=np.float32) / sm, mode="same")
    v = v * gain[:, None]

    # Normalize active voice RMS cleanly to -16 dBFS (headroom for SFX & final loudnorm)
    rms = float(np.sqrt(np.mean(v ** 2))) + 1e-6
    target_rms = _db_to_lin(-16.0)
    v = np.tanh(v * (target_rms / rms) * 1.05) * 0.92
    return v.astype(np.float32)


def build_master_audio(
    total_duration: float,
    output_wav_path: str,
    voiceover_path: str = None,
    bgm_spec: str = "dark_suspense_122bpm",
    sfx_events: list = None,
    audio_opts: dict = None,
    base_dir: str = ".",
) -> str:
    """
    Renders full stereo 44.1kHz mixed & EBU R128 mastered audio WAV for the video.
    `sfx_events`: list of (timestamp_s, sfx_name_or_path, gain_db)
    """
    opts = dict(AUDIO_CONFIG)
    if audio_opts:
        opts.update(audio_opts)
    sr = int(opts["sample_rate"])
    n_samples = int(math.ceil(total_duration * sr))
    mix = np.zeros((n_samples, 2), dtype=np.float32)
    voice_env = np.zeros(n_samples, dtype=np.float32)

    # 1. Load & process voiceover (if provided)
    if voiceover_path:
        vp = voiceover_path if os.path.isabs(voiceover_path) else os.path.join(base_dir, voiceover_path)
        if not os.path.exists(vp):
            vp = voiceover_path
        if os.path.exists(vp):
            voice = load_audio_stereo(vp, sr)
            voice = process_voice_chain(voice, sr)
            # Fit into mix timeline
            vn = min(n_samples, len(voice))
            mix[:vn] += voice[:vn]
            # Build smooth sidechain envelope (1.0 where voice active, 0.0 where silent)
            abs_v = np.max(np.abs(voice[:vn]), axis=1)
            win = int(sr * 0.16)
            sm = np.convolve(abs_v, np.ones(win, dtype=np.float32) / win, mode="same")
            voice_env[:vn] = np.clip(sm / 0.06, 0.0, 1.0)

    # 2. Layer BGM with smooth auto-ducking (-12 to -14 dB below voice!)
    if bgm_spec and bgm_spec != "none":
        builtin_bgm = os.path.join(BGM_DIR, f"{bgm_spec}.wav")
        if os.path.exists(builtin_bgm):
            bgm_path = builtin_bgm
        else:
            bgm_path = bgm_spec if os.path.isabs(bgm_spec) else os.path.join(base_dir, bgm_spec)
        if os.path.exists(bgm_path):
            bgm_raw = load_audio_stereo(bgm_path, sr)
            # Normalize BGM raw RMS to -16 dBFS first so gain controls are predictable
            b_rms = float(np.sqrt(np.mean(bgm_raw ** 2))) + 1e-6
            bgm_raw = bgm_raw * (_db_to_lin(-16.0) / b_rms)
            # Tile seamlessly to cover full duration (crossfaded seams for long videos)
            bgm_loop = _loop_audio_seamless(bgm_raw, n_samples, sr)

            # Sidechain ducking curve
            base_g = _db_to_lin(float(opts.get("bgm_base_db", -16.0)) + 16.0)
            duck_g = _db_to_lin(float(opts.get("bgm_ducked_db", -22.5)) + 16.0)
            # If no voiceover, play BGM at energetic showcase level (-4 dB below full)
            if not voiceover_path:
                env_gain = np.full(n_samples, _db_to_lin(-3.5), dtype=np.float32)
            else:
                env_gain = base_g * (1.0 - voice_env) + duck_g * voice_env

            # Smooth 0.35s fade-out at very end (unless looping)
            fade_n = min(int(sr * 0.35), n_samples // 4)
            if fade_n > 10 and not opts.get("seamless_loop", False):
                env_gain[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)

            mix += bgm_loop * env_gain[:, None]

    # 3. Layer sample-accurate SFX hits on every transition / swap / pop / impact
    sfx_cache = {}
    for ev in (sfx_events or []):
        ts, sfx_id, gain_db = ev
        if not sfx_id:
            continue
        if sfx_id not in sfx_cache:
            cand_builtin = os.path.join(SFX_DIR, f"{sfx_id}.wav")
            if os.path.exists(cand_builtin):
                sp = cand_builtin
            else:
                sp = sfx_id if os.path.isabs(sfx_id) else os.path.join(base_dir, sfx_id)
            if os.path.exists(sp):
                sfx_cache[sfx_id] = load_audio_stereo(sp, sr)
            else:
                sfx_cache[sfx_id] = None
        sfx_arr = sfx_cache[sfx_id]
        if sfx_arr is None:
            continue
        start_i = int(round(max(0.0, float(ts)) * sr))
        if start_i >= n_samples:
            continue
        end_i = min(n_samples, start_i + len(sfx_arr))
        seg = sfx_arr[:end_i - start_i] * _db_to_lin(float(gain_db))
        mix[start_i:end_i] += seg

    # Soft limiter before writing raw pre-master
    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix = np.tanh(mix / peak * 1.15) * 0.92

    pre_path = output_wav_path + ".pre.wav"
    save_wav_stereo(pre_path, mix, sr)

    # 4. EBU R128 broadcast loudness mastering (-14.0 LUFS / -1.0 dBTP) via ffmpeg loudnorm
    target_i = float(opts.get("target_lufs", -14.0))
    target_tp = float(opts.get("true_peak_db", -1.0))
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", pre_path,
        "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA=4:linear=true",
        "-ar", str(sr), "-ac", "2", output_wav_path
    ], check=True)
    if os.path.exists(pre_path):
        os.remove(pre_path)
    return output_wav_path
