"""
Generates all bundled, 100% copyright-free studio assets inside assets/:
- 9 synthesized stereo 44.1kHz SFX WAVs matched to viral anime-explainer editing
- 2 dark suspenseful anime-explainer BGM loops (122 BPM & 128 BPM)
- 1 high-res 1920x1080 crumpled manga paper texture
"""
import os
import math
import numpy as np
import cv2
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

from config import SFX_DIR, BGM_DIR, TEXTURES_DIR

SR = 44100


def _save_stereo(path: str, arr: np.ndarray):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    peak = float(np.max(np.abs(arr))) + 1e-9
    if peak > 0.96:
        arr = arr / peak * 0.95
    pcm = (np.clip(arr, -0.999, 0.999) * 32767.0).astype(np.int16)
    wavfile.write(path, SR, pcm)
    print(f"  [ASSET] {os.path.relpath(path)} ({len(arr)/SR:.2f}s)")


def _pink_noise(n: int, rng) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    # Voss-style 1/f spectral shaping in FFT domain
    X = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    scale = 1.0 / np.maximum(freqs, 25.0) ** 0.55
    scale[0] = 0.0
    pink = np.fft.irfft(X * scale, n=n).astype(np.float32)
    return pink / (np.max(np.abs(pink)) + 1e-6)


def _swept_bandpass(sig: np.ndarray, f_start: float, f_end: float, bw_ratio: float = 0.55) -> np.ndarray:
    """Chunked time-varying resonant bandpass sweep for juicy cinema whooshes!"""
    n = len(sig)
    out = np.zeros(n, dtype=np.float32)
    steps = 18
    hop = max(64, n // steps)
    win_len = hop * 2
    window = np.hanning(win_len).astype(np.float32)
    for k in range(steps + 1):
        i0 = k * hop - hop // 2
        i1 = i0 + win_len
        u = min(1.0, max(0.0, k / float(steps)))
        fc = f_start * ((f_end / f_start) ** u)
        lo = max(45.0, fc * (1.0 - bw_ratio * 0.5))
        hi = min(SR * 0.45, fc * (1.0 + bw_ratio * 0.7))
        if hi <= lo + 20:
            hi = min(SR * 0.46, lo + 80)
        b, a = butter(2, [lo / (SR * 0.5), hi / (SR * 0.5)], btype="band")
        seg = np.zeros(win_len, dtype=np.float32)
        s0 = max(0, i0)
        s1 = min(n, i1)
        if s1 > s0:
            seg[s0 - i0:s1 - i0] = sig[s0:s1]
            filt = filtfilt(b, a, seg).astype(np.float32) * window
            out[s0:s1] += filt[s0 - i0:s1 - i0]
    return out / (np.max(np.abs(out)) + 1e-6)


def build_sfx_library():
    print("Building procedural SFX library...")
    rng = np.random.default_rng(2026)

    # 1. whoosh_whip.wav — Heavy cinematic whip-pan stereo swoosh + low chest thump (0.34s)
    dur = 0.34
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    noise = _pink_noise(n, rng)
    sweep_up = _swept_bandpass(noise, 180.0, 2600.0, 0.7)
    sweep_dn = _swept_bandpass(noise, 2400.0, 240.0, 0.65)
    env = np.maximum(0.0, np.sin(np.pi * (t / dur))) ** 1.35
    body = (sweep_up * (1.0 - t / dur) + sweep_dn * (t / dur)) * env
    # Sub thump at center of whip
    sub_env = np.exp(-((t - dur * 0.45) ** 2) / (2 * 0.045 ** 2))
    sub = np.sin(2 * np.pi * (115.0 * np.exp(-t * 5.0)) * t) * sub_env * 0.55
    pan = np.linspace(-0.75, 0.75, n, dtype=np.float32)
    L = (body * (1.0 - pan * 0.45) + sub) * 0.85
    R = (body * (1.0 + pan * 0.45) + sub) * 0.85
    _save_stereo(os.path.join(SFX_DIR, "whoosh_whip.wav"), np.stack([L, R], axis=1))

    # 2. whoosh_fast.wav — Ultra-tight 0.20s airy swish for Vid 3 character whip swaps!
    dur = 0.20
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    noise = _pink_noise(n, rng)
    sw = _swept_bandpass(noise, 550.0, 4800.0, 0.8) * (np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.1)
    pan = np.linspace(0.6, -0.6, n, dtype=np.float32)
    _save_stereo(os.path.join(SFX_DIR, "whoosh_fast.wav"), np.stack([sw * (1 - pan * 0.35), sw * (1 + pan * 0.35)], axis=1) * 0.8)

    # 3. zoom_punch.wav — Reverse air swell into punchy bass zoom hit (0.38s)
    dur = 0.38
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    noise = _pink_noise(n, rng)
    swell = _swept_bandpass(noise, 260.0, 3200.0, 0.6) * np.where(t < 0.17, (t / 0.17) ** 2.2, np.exp(-(t - 0.17) * 18.0))
    hit_t = np.maximum(0.0, t - 0.15)
    boom = np.sin(2 * np.pi * (145.0 * np.exp(-hit_t * 14.0) + 46.0) * hit_t) * np.where(t >= 0.15, np.exp(-hit_t * 10.5), 0.0)
    sig = swell * 0.65 + boom * 0.9
    _save_stereo(os.path.join(SFX_DIR, "zoom_punch.wav"), np.stack([sig, sig * 0.96], axis=1))

    # 4. swirl_vortex.wav — Sci-fi swirling phaser vortex sweep (0.40s)
    dur = 0.40
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    noise = _pink_noise(n, rng)
    sw1 = _swept_bandpass(noise, 300.0, 2900.0, 0.4)
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * (16.0 + 22.0 * t / dur) * t)
    tone = np.sin(2 * np.pi * (240.0 + 520.0 * np.sin(np.pi * t / dur)) * t) * 0.25
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.1
    L = (sw1 * mod + tone) * env
    R = (sw1 * (1.0 - mod * 0.6) - tone * 0.7) * env
    _save_stereo(os.path.join(SFX_DIR, "swirl_vortex.wav"), np.stack([L, R], axis=1))

    # 5. impact_boom.wav — Deep cinematic sub-bass anime reveal boom + transient punch (0.75s)
    dur = 0.75
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    # Pitch drop from 160Hz -> 42Hz
    freq = 42.0 + 135.0 * np.exp(-t * 24.0)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sub = np.tanh(np.sin(phase) * 1.45) * np.exp(-t * 4.2)
    # Crisp transient crack in first 35ms
    crack = _pink_noise(n, rng) * np.exp(-t * 65.0) * 0.65
    sig = sub * 0.9 + crack
    _save_stereo(os.path.join(SFX_DIR, "impact_boom.wav"), np.stack([sig, sig], axis=1))

    # 6. pop_subtle.wav — Crisp rubbery card/panel/meme pop (0.14s)
    dur = 0.14
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    freq = 280.0 + 620.0 * np.exp(-t * 38.0) * (1.0 - np.exp(-t * 160.0))
    # Upward pitch blip for classic viral pop!
    freq_pop = 260.0 * (2.6 ** np.minimum(1.0, t / 0.055))
    phase = 2 * np.pi * np.cumsum(freq_pop) / SR
    pop = np.sin(phase) * np.exp(-t * 34.0) * np.minimum(1.0, t / 0.004)
    click = _pink_noise(n, rng) * np.exp(-t * 120.0) * 0.25
    sig = pop * 0.85 + click
    _save_stereo(os.path.join(SFX_DIR, "pop_subtle.wav"), np.stack([sig, sig], axis=1))

    # 7. hud_lock.wav — Vid 1 Darkshine sci-fi target reticle lock-on double beep (0.36s)
    dur = 0.36
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    b1 = np.sin(2 * np.pi * 1320.0 * t) * np.where((t >= 0.0) & (t < 0.075), np.exp(-t * 22.0), 0.0)
    b2 = np.sin(2 * np.pi * 1980.0 * t) * np.where((t >= 0.11) & (t < 0.32), np.exp(-(t - 0.11) * 14.0), 0.0)
    sig = (b1 * 0.6 + b2 * 0.8) * 0.85
    _save_stereo(os.path.join(SFX_DIR, "hud_lock.wav"), np.stack([sig, sig], axis=1))

    # 8. riser_tension.wav — 1.1s cinematic tension riser before climax reveal!
    dur = 1.10
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    noise = _pink_noise(n, rng)
    sw = _swept_bandpass(noise, 180.0, 5200.0, 0.5)
    f_rise = 95.0 * (5.5 ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f_rise) / SR
    synth = np.tanh(np.sin(ph) + 0.4 * np.sin(ph * 1.5)) * 0.35
    env = ((t / dur) ** 2.3) * np.where(t > dur - 0.03, (dur - t) / 0.03, 1.0)
    sig = (sw * 0.7 + synth) * env
    _save_stereo(os.path.join(SFX_DIR, "riser_tension.wav"), np.stack([sig, sig * 0.95], axis=1))

    # 9. flash_hit.wav — Crisp high-energy anime slash/flash impact (0.28s)
    dur = 0.28
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    noise = _pink_noise(n, rng)
    b, a = butter(2, 1800.0 / (SR * 0.5), btype="high")
    hi = filtfilt(b, a, noise).astype(np.float32) * np.exp(-t * 24.0)
    punch = np.sin(2 * np.pi * (180.0 * np.exp(-t * 22.0) + 55.0) * t) * np.exp(-t * 14.0)
    ring = np.sin(2 * np.pi * 2450.0 * t) * np.exp(-t * 28.0) * 0.25
    sig = hi * 0.7 + punch * 0.85 + ring
    _save_stereo(os.path.join(SFX_DIR, "flash_hit.wav"), np.stack([sig, sig], axis=1))


def _midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def build_bgm_loops():
    """
    Synthesizes 2 royalty-free dark anime-explainer instrumental loops (16-bar seamless loops):
    - dark_suspense_122bpm.wav: Dark minor synth-bass + moody piano/bell arpeggio + tight hats + deep kick
    - intense_trap_128bpm.wav: Punchier battle-explainer 808 bassline + tense ostinato + rapid hi-hat rolls
    """
    print("Building procedural anime-explainer BGM loops...")
    rng = np.random.default_rng(777)

    configs = [
        ("dark_suspense_122bpm.wav", 122.0, [40, 40, 43, 38], [64, 67, 71, 67, 66, 71, 64, 62]),  # E minor moody
        ("intense_trap_128bpm.wav", 128.0, [36, 36, 41, 39], [60, 63, 67, 72, 67, 63, 62, 67]),   # C minor intense
    ]

    for fname, bpm, bass_prog, arp_notes in configs:
        beat_s = 60.0 / bpm
        bars = 8
        total_beats = bars * 4
        dur = total_beats * beat_s
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / SR
        L = np.zeros(n, dtype=np.float32)
        R = np.zeros(n, dtype=np.float32)

        # 1. Atmospheric dark minor pad (warm filtered detuned saws)
        for bar in range(bars):
            root = bass_prog[bar % len(bass_prog)] + 12
            chord = [root, root + 3, root + 7]
            i0 = int(bar * 4 * beat_s * SR)
            i1 = min(n, int((bar + 1) * 4 * beat_s * SR))
            seg_t = np.arange(i1 - i0, dtype=np.float32) / SR
            pad = np.zeros_like(seg_t)
            for note in chord:
                f = _midi_to_hz(note)
                pad += np.sin(2 * np.pi * f * seg_t) * 0.4 + np.sin(2 * np.pi * (f * 1.004) * seg_t) * 0.25
            env = np.minimum(1.0, seg_t / 0.12) * np.minimum(1.0, (seg_t[-1] - seg_t + 0.001) / 0.15)
            pad = pad * env * 0.14
            L[i0:i1] += pad
            R[i0:i1] += pad * 0.94

        # 2. Sub-808 bass hits on downbeats + syncopated beat 2.5
        for bar in range(bars):
            root = bass_prog[bar % len(bass_prog)]
            f_bass = _midi_to_hz(root)
            for b_off in (0.0, 2.5):
                start_s = (bar * 4 + b_off) * beat_s
                i0 = int(start_s * SR)
                len_s = int(1.35 * beat_s * SR)
                i1 = min(n, i0 + len_s)
                if i1 <= i0:
                    continue
                bt = np.arange(i1 - i0, dtype=np.float32) / SR
                # Subtle pitch glide + warm saturation
                f_inst = f_bass * (1.0 + 0.35 * np.exp(-bt * 35.0))
                ph = 2 * np.pi * np.cumsum(f_inst) / SR
                sub = np.tanh(np.sin(ph) * 1.35) * np.exp(-bt * 2.8) * np.minimum(1.0, bt / 0.006) * 0.34
                L[i0:i1] += sub
                R[i0:i1] += sub

        # 3. Crisp dark bell / pluck arpeggio (classic Anime Anxiety suspense motif!)
        eighth = beat_s * 0.5
        n_eighths = total_beats * 2
        for step in range(n_eighths):
            note = arp_notes[step % len(arp_notes)]
            f = _midi_to_hz(note)
            i0 = int(step * eighth * SR)
            len_s = int(eighth * 1.4 * SR)
            i1 = min(n, i0 + len_s)
            if i1 <= i0:
                continue
            st = np.arange(i1 - i0, dtype=np.float32) / SR
            pluck = (np.sin(2 * np.pi * f * st) + 0.32 * np.sin(2 * np.pi * f * 2.0 * st)) * np.exp(-st * 7.5) * np.minimum(1.0, st / 0.004)
            pan = 0.28 * math.sin(step * 0.9)
            amp = 0.13 if (step % 2 == 0) else 0.085
            L[i0:i1] += pluck * amp * (1.0 - pan)
            R[i0:i1] += pluck * amp * (1.0 + pan)

        # 4. Tight muted trap kick + crisp hi-hats + dark snare on beat 2 & 4
        noise_pool = rng.standard_normal(int(SR * 0.2)).astype(np.float32)
        bh, ah = butter(2, 6500.0 / (SR * 0.5), btype="high")
        hi_noise = filtfilt(bh, ah, noise_pool).astype(np.float32)
        bs, as_ = butter(2, [900.0 / (SR * 0.5), 4200.0 / (SR * 0.5)], btype="band")
        sn_noise = filtfilt(bs, as_, noise_pool).astype(np.float32)

        for beat in range(total_beats):
            # Kick on beats 0, 2.5
            if beat % 4 == 0:
                i0 = int(beat * beat_s * SR)
                kl = min(n - i0, int(0.16 * SR))
                kt = np.arange(kl, dtype=np.float32) / SR
                k_sig = np.sin(2 * np.pi * (125.0 * np.exp(-kt * 28.0) + 46.0) * kt) * np.exp(-kt * 16.0) * 0.36
                L[i0:i0 + kl] += k_sig
                R[i0:i0 + kl] += k_sig
            # Snare/clap on beat 2 (every 4 beats, half-time trap feel)
            if beat % 4 == 2:
                i0 = int(beat * beat_s * SR)
                sl = min(n - i0, int(0.14 * SR))
                st = np.arange(sl, dtype=np.float32) / SR
                sn = sn_noise[:sl] * np.exp(-st * 22.0) * 0.24
                L[i0:i0 + sl] += sn
                R[i0:i0 + sl] += sn
            # Crisp 8th-note hi-hats
            for sub_i in (0.0, 0.5):
                i0 = int((beat + sub_i) * beat_s * SR)
                hl = min(n - i0, int(0.055 * SR))
                if hl <= 10:
                    continue
                ht = np.arange(hl, dtype=np.float32) / SR
                hat = hi_noise[:hl] * np.exp(-ht * 68.0) * (0.11 if sub_i == 0.0 else 0.065)
                L[i0:i0 + hl] += hat * 0.92
                R[i0:i0 + hl] += hat * 1.08

        # Gentle low-pass polish at 9.5kHz so voiceover always sits crystal-clear on top!
        bl, al = butter(2, 9500.0 / (SR * 0.5), btype="low")
        L = filtfilt(bl, al, L).astype(np.float32)
        R = filtfilt(bl, al, R).astype(np.float32)

        _save_stereo(os.path.join(BGM_DIR, fname), np.stack([L, R], axis=1))


def build_paper_texture():
    print("Building crumpled manga paper texture...")
    os.makedirs(TEXTURES_DIR, exist_ok=True)
    w, h = 2080, 1180
    rng = np.random.default_rng(19)
    # Multi-octave crease & fiber noise for authentic Vid 7 crumpled manga paper!
    base = np.full((h, w), 234.0, dtype=np.float32)
    for gh, gw, amp in [(16, 9, 13.0), (40, 22, 10.0), (96, 54, 7.0), (220, 124, 4.5)]:
        g = rng.normal(0, amp, (gh, gw)).astype(np.float32)
        # Sharp fold highlights via abs gradient
        up = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        base += up
    # Subtle sharp creases via Sobel relief
    gx = cv2.Sobel(base, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(base, cv2.CV_32F, 0, 1, ksize=3)
    relief = (gx * 0.35 + gy * 0.35)
    fine_grain = rng.normal(0, 2.5, (h, w)).astype(np.float32)
    paper = np.clip(base + relief + fine_grain, 188, 250).astype(np.uint8)
    # Warm off-white manga paper tint (BGR)
    bgr = cv2.merge([np.clip(paper.astype(np.int16) - 6, 0, 255).astype(np.uint8),
                     np.clip(paper.astype(np.int16) - 3, 0, 255).astype(np.uint8),
                     paper])
    out_path = os.path.join(TEXTURES_DIR, "crumpled_paper.jpg")
    cv2.imwrite(out_path, bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(f"  [ASSET] {os.path.relpath(out_path)} ({w}x{h})")


if __name__ == "__main__":
    build_sfx_library()
    build_bgm_loops()
    build_paper_texture()
    print("All toolkit assets built successfully!")
