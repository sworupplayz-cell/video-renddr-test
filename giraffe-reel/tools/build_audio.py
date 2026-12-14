#!/usr/bin/env python3
"""Voiceover + word timings + music + sound effects for the giraffe reel.

    python3 tools/build_audio.py            # from the project root

1. Voice: the repo's free Kokoro engine (kit/models). Writes audio/vo.wav, one file per line,
   and audio/lines.json with each line's start and length.
2. Word timings: audio/words.json with {"w": word, "s": start, "e": end} for every word. When the
   repo's Parakeet model (kit/models, ~1 GB, downloaded by kit/setup.sh --voice) is there it is
   used; otherwise the timings are estimated from how long the line takes to say. Either way the
   words are the script's own, so the captions always read exactly like the script.
3. Music: a dusk pad + strings + shaker, changed up per shot, ducked under the voice.
4. Sound effects from a small synth kit: wind, rumble, whoosh, crack, heartbeat, thump, sparkle.
5. Mixes audio/soundtrack.wav (music + voice + effects) and audio/vo.wav.
"""
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / 'audio'
SR = 44100
def find_kit():
    for c in (ROOT / '_kit' / 'kit', ROOT.parent / 'claude-animation-skills' / 'kit', ROOT / 'kit'):
        if c.is_dir() and ((c / 'node_modules' / 'three').exists() or (c / 'models').exists() or (c / 'package.json').exists()):
            return c
    return ROOT / '_kit' / 'kit'


KIT = find_kit()


def wav_write(path, x, sr=SR):
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 1:
        x = x[:, None]
    x = np.clip(x, -1.0, 1.0)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype('<i2').tobytes())


def wav_read(path, sr=None):
    with wave.open(str(path), 'rb') as w:
        n = w.getnframes()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        r = w.getframerate()
        raw = w.readframes(n)
    dt = {1: np.int8, 2: '<i2', 4: '<i4'}[sw]
    x = np.frombuffer(raw, dtype=dt).astype(np.float32) / (2 ** (8 * sw - 1))
    x = x.reshape(-1, ch).mean(axis=1)
    if sr and sr != r:
        idx = np.linspace(0, len(x) - 1, int(len(x) * sr / r))
        x = np.interp(idx, np.arange(len(x)), x).astype(np.float32)
    return x


def load_lines():
    return json.loads((ROOT / 'script.json').read_text())


# ---------------------------------------------------------------- 1. voice
def kokoro_engine():
    if not (KIT / 'models' / 'kokoro-v1.0.onnx').exists():
        print('kokoro models not found under', KIT / 'models')
        return None
    try:
        from kokoro_onnx import Kokoro, EspeakConfig  # noqa: F401
        import espeakng_loader  # noqa: F401
    except Exception as e:                       # noqa: BLE001
        print('kokoro-onnx is not importable:', e)
        return None
    return Kokoro, EspeakConfig, espeakng_loader


def speak(k, line, voice, speed):
    try:
        samples, sr = k.create(line, voice=voice, speed=speed, lang='en-us')
    except Exception as e:                        # noqa: BLE001  name the line and keep the cause
        raise RuntimeError(f'kokoro refused the line at speed {speed}: {line!r}: {e}') from e
    samples = np.asarray(samples, dtype=np.float32)
    a = np.abs(samples)
    idx = np.where(a > 0.012)[0]
    if len(idx):
        samples = samples[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.12 * sr)]
    return samples, sr


def target_seconds(lines, wps):
    return sum(len(l.split()) for l in lines) / wps + 3.4


def kokoro_voice(lines):
    mod = kokoro_engine()
    if mod is None:
        return None
    Kokoro, EspeakConfig, espeakng_loader = mod
    data = espeakng_loader.get_data_path()
    espeak = EspeakConfig(lib_path=espeakng_loader.get_library_path(), data_path=data)
    # a deeper, slower read: this is a nature-short narrator, not a news reader
    voice = os.environ.get('VOICE', 'am_michael')
    speed = float(os.environ.get('VOICE_SPEED', '0.97'))
    k = Kokoro(str(KIT / 'models/kokoro-v1.0.onnx'), str(KIT / 'models/voices-v1.0.bin'), espeak_config=espeak)
    AUDIO.mkdir(exist_ok=True)
    meta, out, t = [], [], 0.0
    gap_before = [0.0] + [0.22] * (len(lines) - 1)
    gap_before[3] = 0.30 if len(lines) > 3 else 0.22
    gap_after = [0.42] + [0.16] * (len(lines) - 2) + [0.60]      # 0.42 s after the question, a beat at the end
    # 30 seconds is the brief: fit the read to it. Kokoro's speed is a soft control (it rounds
    # towards the tempo the sentence wants), so measure a dry run and scale to land on target.
    target = float(os.environ.get('TARGET', '30'))
    # Speech has to fill target minus the gaps between and after the lines.
    gaps = sum(gap_before) + sum(gap_after) - gap_after[-1]
    want_speech = max(4.0, target - gaps)
    wps = sum(len(l.split()) for l in lines) / want_speech

    # Kokoro's speed is a soft control: it rounds towards the tempo a sentence wants, so one
    # scaling from one dry run can land well short (a 14.7 s read for a 30 s target is what that
    # produced). Measure, adjust, measure again - three passes is cheap and converges.
    def read_len(at):
        return sum(speak(k, l, voice, at)[0].shape[0] / SR for l in lines)

    best, best_err = speed, 1e9
    for attempt in range(3):
        got = read_len(speed)
        err = abs(got - want_speech)
        print(f'pass {attempt}: speed {speed:.3f} reads {got:.2f} s of speech '
              f'(want {want_speech:.2f} s)')
        if err < best_err:
            best, best_err = speed, err
        if err <= 0.6:
            break
        # speech time is close to 1/speed; aim from this measurement, not from the first
        speed = round(min(1.55, max(0.72, speed * got / want_speech)), 3)
    speed = best
    print(f'read at {wps:.2f} words/s -> voice speed {speed} ({best_err:.2f} s from the target)')
    # Final time-fit. Kokoro will not always reach the target by speed alone (it clamps near the
    # tempo a sentence wants, and speed is capped), so the leftover is spread across the gaps
    # between lines. A read that comes in short gets longer pauses; a read that overruns gets
    # tighter ones. Either way the film is exactly TARGET long, which is what the edit expects.
    spoken = [speak(k, l, voice, speed)[0].shape[0] / SR for l in lines]
    # the opening and the closing beat stay as written; the between-line pauses absorb the rest
    fixed = sum(gap_before) + gap_after[-1]
    flexible = sum(gap_after[:-1])
    left = target - sum(spoken) - fixed
    if flexible > 1e-6 and left > 0:
        k_scale = min(2.6, left / flexible)      # past ~2.6x the pauses sound like dead air
        gap_after = [g * k_scale for g in gap_after[:-1]] + [gap_after[-1]]
        total_now = sum(spoken) + fixed + sum(gap_after[:-1])
        print(f'time-fit: {sum(spoken):.2f} s of speech, between-line pauses x{k_scale:.2f} '
              f'-> {total_now:.2f} s')
        if total_now < target - 0.75:
            print(f'WARNING: the read is too short to fill {target:.0f} s at a natural pace '
                  f'({total_now:.2f} s); the film will be {total_now:.2f} s')
    elif left <= 0:
        print(f'time-fit: the read overruns by {-left:.2f} s; the mix trims to {target:.2f} s')

    # vo.wav is laid out at the very start times the edit will use, silence and all. It used to be
    # the bare samples concatenated, which meant the gaps recorded in lines.json were missing from
    # the audio: every line after the first played early by the accumulated pause.
    vo = np.zeros(int(round(target * SR)) + SR, dtype=np.float32)
    for i, line in enumerate(lines):
        samples, sr = speak(k, line, voice, speed)
        wav_write(AUDIO / f'line_{i:02d}.wav', samples, sr)
        if sr != SR:
            samples = np.interp(np.linspace(0, len(samples) - 1, int(len(samples) * SR / sr)),
                                np.arange(len(samples)), samples).astype(np.float32)
        t += gap_before[i]
        meta.append({'i': i, 'text': line, 'start': round(t, 3), 'dur': round(len(samples) / SR, 3)})
        at = int(round(t * SR))
        end = min(len(vo), at + len(samples))
        vo[at:end] += samples[: end - at]
        t += len(samples) / SR + gap_after[i]
        print(f'line {i}: {len(samples) / SR:5.2f} s at {meta[-1]["start"]:.2f}  {line}')
    vo = vo[: int(round(target * SR))]
    wav_write(AUDIO / 'vo.wav', vo)
    json.dump(meta, open(AUDIO / 'lines.json', 'w'), indent=1)
    speech = sum(m['dur'] for m in meta)
    print(f'voice {len(vo) / SR:.2f} s laid out, {speech:.2f} s of speech, target {target:.2f} s')
    if speech < (target - 3.4) * 0.62:
        # speech this sparse leaves the film padded with silence, and every shot stops matching
        # its line: fail loudly instead of shipping a film nobody would call finished
        raise RuntimeError(f'only {speech:.2f} s of speech for a {target:.2f} s film')
    return meta


# ---------------------------------------------------------------- 2. word timings
def parakeet_words():
    try:
        import sherpa_onnx  # noqa: F401
    except Exception:                            # noqa: BLE001
        return None
    import glob
    d = glob.glob(str(KIT / 'models' / 'sherpa-onnx-nemo-parakeet*'))
    if not d:
        return None
    import sherpa_onnx
    rec = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=f'{d[0]}/encoder.int8.onnx', decoder=f'{d[0]}/decoder.int8.onnx',
        joiner=f'{d[0]}/joiner.int8.onnx', tokens=f'{d[0]}/tokens.txt', model_type='nemo_transducer')
    st = rec.create_stream()
    st.accept_waveform(16000, wav_read(AUDIO / 'vo.wav', 16000).astype(np.float32))
    rec.decode_stream(st)
    r = st.result
    toks, times = list(r.tokens), list(r.timestamps)
    raw = []
    for w, ts in zip(toks, times):
        if w.startswith('▁') or not raw:
            raw.append([w.replace('▁', ''), ts, ts])
        else:
            raw[-1][0] += w
            raw[-1][2] = ts
    # {"w", "s", "e"}, the same shape the estimator writes, so every reader sees one format
    out = [{'w': w, 's': round(float(a), 3), 'e': round(float(b), 3)} for w, a, b in raw if w.strip()]
    return out or None


def estimate_words(meta, lines):
    """Spread the words of a line over the time the line takes, weighted by syllable count."""
    words = []
    for m, script_line in zip(meta, lines):
        toks = script_line.split()          # the script's spelling, never the recognizer's
        weights = []
        for w in toks:
            vowels = sum(c in 'aeiouyAEIOUY' for c in w)
            weights.append(max(1, vowels) + (0.8 if w.endswith(('.', ',', '?', '!')) else 0))
        weights = np.array(weights, dtype=np.float64)
        durs = weights / weights.sum() * m['dur']
        t = m['start']
        for w, d in zip(toks, durs):
            words.append({'w': w, 's': round(t, 3), 'e': round(t + d, 3)})
            t += d
    return words


# ---------------------------------------------------------------- 3/4. music and effects
def note(n):                                     # midi -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)


def env_adsr(n, sr, a=0.02, d=0.2, s=0.6, r=0.4):
    a_n, d_n, r_n = int(a * sr), int(d * sr), int(r * sr)
    s_n = max(0, n - a_n - d_n - r_n)
    e = np.concatenate([np.linspace(0, 1, a_n), np.linspace(1, s, d_n),
                        np.full(s_n, s), np.linspace(s, 0, r_n)])
    return e[:n] if len(e) >= n else np.pad(e, (0, n - len(e)))


def add(buf, sig, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    seg = sig[: j - i] * gain
    if seg.ndim == 1:
        seg = np.stack([seg, seg], 1)
    if pan:
        l, r = math.sqrt(0.5 * (1 - pan)), math.sqrt(0.5 * (1 + pan))
        seg = seg * np.array([l * 1.4, r * 1.4], dtype=np.float32)
    buf[i:j] += seg


def music_track(total, chords):
    """A slow pad + light strings + a dry shaker, one chord per section."""
    out = np.zeros((int(total * SR) + SR, 2), dtype=np.float32)
    rngm = np.random.default_rng(1)
    # pad: 3 detuned sines per chord tone, crossfaded between sections
    for ci, (start, end, root, mode) in enumerate(chords):
        n = int((end - start) * SR)
        t = np.arange(n) / SR
        semis = [0, 3, 7, 10] if mode == 'm' else [0, 4, 7, 11]
        sig = np.zeros(n, dtype=np.float32)
        for k, sm in enumerate(semis):
            f = note(root + sm)
            for det in (-0.08, 0.0, 0.08):
                ph = rngm.random() * 6.28
                sig += (0.12 / (k + 1)) * np.sin(2 * math.pi * (f + det) * t + ph)
        breath = 0.9 + 0.1 * np.sin(2 * math.pi * 0.12 * t + ci)
        e = env_adsr(n, SR, a=1.2, d=1.0, s=1.0, r=1.2)
        pad = sig * breath * e
        # stereo width: the pad drifts between the speakers
        w = 0.5 + 0.35 * np.sin(2 * math.pi * 0.03 * t + ci)
        add(out, np.stack([pad * (1 - w * 0.4), pad * (0.6 + w * 0.4)], 1) * 0.55, start)
        # strings: a soft pulsing high note
        st = np.sin(2 * math.pi * note(root + 24) * t) * (0.5 + 0.5 * np.sin(2 * math.pi * 2 * t))
        st *= env_adsr(n, SR, a=2.0, d=0.6, s=0.35, r=2.0) * 0.035
        add(out, st, start, pan=0.3)
    # shaker / hand percussion: 1/8 notes, gentle swing, accent on the 1
    rnd = np.random.default_rng(4)
    step = 0.25
    tpos = 0.0
    while tpos < total - 0.2:
        sec = next((c for c in chords if c[0] <= tpos < c[1]), None)
        accent = 1.0 if abs((tpos % 1.0)) < 0.02 else 0.55
        dens = 1.0 if (sec and sec[3] == 'M') else 0.7
        nn = int(0.09 * SR)
        noise = rnd.standard_normal(nn).astype(np.float32)
        noise = np.diff(np.concatenate([[0], noise]))          # cheap high-pass
        sh = noise * np.exp(-np.linspace(0, 9, nn)) * 0.055 * accent * dens
        add(out, sh, tpos, pan=0.25 * math.sin(tpos * 0.7))
        tpos += step
    return out[: int(total * SR)]


def fx(samples, kind):
    n = len(samples)
    t = np.arange(n) / SR
    rnd = np.random.default_rng(7)
    if kind == 'wind':
        noise = rnd.standard_normal(n).astype(np.float32)
        dec = np.convolve(noise, np.ones(64) / 64, mode='same')      # low-pass a bit
        lfo = 0.6 + 0.4 * np.sin(2 * math.pi * 0.09 * t + 1.1)
        return dec * lfo * env_adsr(n, SR, a=1.5, d=1.0, s=1.0, r=1.5)
    if kind == 'rumble':
        f = 42 + 3 * np.sin(2 * math.pi * 0.4 * t)
        return np.sin(2 * math.pi * np.cumsum(f) / SR) * env_adsr(n, SR, a=0.6, d=0.5, s=0.5, r=1.2)
    if kind == 'crack':
        boom = np.sin(2 * math.pi * np.cumsum(55 + 90 * np.exp(-t * 18)) / SR) * np.exp(-t * 4.5)
        nz = rnd.standard_normal(n).astype(np.float32) * np.exp(-t * 22) * 0.7
        return boom + nz
    if kind == 'thump':
        return np.sin(2 * math.pi * np.cumsum(70 + 40 * np.exp(-t * 25)) / SR) * np.exp(-t * 9)
    if kind == 'whoosh':
        noise = rnd.standard_normal(n).astype(np.float32)
        k = int(0.02 * SR)
        noise = np.convolve(noise, np.ones(k) / k, mode='same')
        e = np.exp(-((t - n / SR * 0.55) ** 2) / (2 * (0.05) ** 2))
        return noise * e
    if kind == 'heart':
        b = np.sin(2 * math.pi * 48 * t) * np.exp(-t * 14)
        b2 = np.sin(2 * math.pi * 42 * (t - 0.16)) * np.exp(-(t - 0.16) * 16) * (t > 0.16)
        return b + b2 * 0.8
    if kind == 'sparkle':
        notes = [88, 91, 95, 100]
        s = np.zeros(n, dtype=np.float32)
        for i, m in enumerate(notes):
            at = int(i * 0.07 * SR)
            nn = min(n - at, int(0.6 * SR))
            tt = np.arange(nn) / SR
            s[at:at + nn] += np.sin(2 * math.pi * note(m) * tt) * np.exp(-tt * 5) * 0.4
        return s
    if kind == 'chirp':
        s = np.zeros(n, dtype=np.float32)
        for i in range(3):
            at = int(i * 0.13 * SR)
            nn = min(n - at, int(0.1 * SR))
            tt = np.arange(nn) / SR
            f = 2300 + 900 * np.sin(math.pi * tt / 0.1)
            s[at:at + nn] += np.sin(2 * math.pi * np.cumsum(f) / SR) * env_adsr(nn, SR, 0.01, 0.02, 0.7, 0.04) * 0.18
        return s
    raise ValueError(kind)


def fit_len(x, n):
    """Make `x` exactly n samples: pad with silence, or trim. Never a negative pad width."""
    m = len(x)
    if m == n:
        return x
    if m > n:
        return x[:n]
    # pad along the sample axis only; every other axis keeps its width
    pad = [(0, n - m)] + [(0, 0)] * (x.ndim - 1)
    return np.pad(x, pad)


def reverb(x, decay=0.55, mix=0.25):
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    ir = np.random.default_rng(3).standard_normal(n).astype(np.float32) * np.exp(-t * 3.2)
    ir[0] *= 0.2
    wet = np.convolve(x, ir)[: len(x)]
    wet /= max(1e-6, np.max(np.abs(wet)))
    return (1 - mix) * x + mix * wet * np.max(np.abs(x))


def main():
    lines = load_lines()
    meta = None
    mix_only = os.environ.get('MIX_ONLY') == '1'
    if not mix_only and (not (AUDIO / 'vo.wav').exists() or os.environ.get('VOICE_FORCE')):
        meta = kokoro_voice(lines)
    if meta is None:
        meta = json.load(open(AUDIO / 'lines.json'))
    if meta is None:
        sys.exit('no voice: install the kit models or put audio/vo.wav in place')
    total = meta[-1]['start'] + meta[-1]['dur'] + 0.55
    # never shorter than the film the edit describes, or -shortest cuts the picture to fit
    tj0 = ROOT / 'tools' / 'timing.json'
    if tj0.exists() and not os.environ.get('TIMING_AFTER'):
        try:
            total = max(total, float(json.load(open(tj0))['duration']))
        except Exception:                              # noqa: BLE001
            pass

    words = parakeet_words() if os.environ.get('USE_PARAKEET', '1') == '1' else None
    if words is not None:
        script_words = sum(len(l.split()) for l in lines)
        if abs(len(words) - script_words) > max(3, script_words * 0.12):
            print(f'the recognizer returned {len(words)} words for a {script_words}-word script: '
                  'using estimated timings instead')
            words = None
    if words is None:
        words = estimate_words(meta, lines)
        print(f'word timings estimated from the line lengths ({len(words)} words)')
    else:
        print(f'word timings from the recognizer ({len(words)} words)')
    json.dump(words, open(AUDIO / 'words.json', 'w'), indent=0)

    # sections: one chord per shot, matching the beats in build_timing.py.
    # I-V-vi-iii-IV-I-ii-V over the eight shots, so each act has its own colour.
    s = [m['start'] for m in meta]
    d = [m['dur'] for m in meta]
    chords = [(50, 'M'), (55, 'M'), (57, 'm'), (52, 'm'), (45, 'M'), (50, 'M'), (47, 'm'), (43, 'M')]
    bounds = [0.0] + [s[i] + d[i] + 0.11 for i in range(len(meta) - 1)] + [total]
    sec = []
    for i in range(len(meta)):
        a, b = bounds[i], bounds[i + 1]
        root, mode = chords[i % len(chords)]
        sec.append([a, b, root, mode])
    sec = [tuple(x) for x in sec]

    vo = wav_read(AUDIO / 'vo.wav')
    vo = fit_len(vo, int(total * SR))
    # clean the voice: gentle high-pass, a little compression, a touch of air
    b = [0.98, -0.98]
    vo_hp = np.copy(vo)
    vo_hp[1:] = b[0] * vo[1:] + b[1] * vo[:-1]
    rms = np.sqrt(np.mean(vo_hp ** 2) + 1e-9)
    vo_n = np.tanh(vo_hp / (rms * 2.2)) * 0.5
    vo_d = reverb(vo_n.astype(np.float32), mix=0.06)

    mus = music_track(total, [tuple(x) for x in sec]) * 0.75
    # duck the music under the voice with a slow envelope
    envv = np.abs(vo_d)
    k = int(0.25 * SR)
    duck = np.convolve(envv, np.ones(k) / k, mode='same')
    duck = 1.0 - 0.62 * np.clip(duck / (np.max(duck) + 1e-9) * 2.0, 0, 1)
    mus *= duck[:, None]

    bed = np.zeros((len(mus), 2), dtype=np.float32)
    wind = fx(np.zeros(int(total * SR)), 'wind') * 0.028
    add(bed, wind, 0)
    add(bed, fx(np.zeros(int(total * SR)), 'rumble') * 0.03, 0)
    # per-line effects, keyed to the beats in the script (only for the lines that exist)
    for i, m in enumerate(meta):
        at = m['start']
        if i == 0:
            add(bed, fx(np.zeros(int(1.2 * SR)), 'whoosh') * 0.10, at + 0.05)
        elif i == 1:
            add(bed, fx(np.zeros(int(0.9 * SR)), 'chirp') * 0.6, at + 0.2)
        elif i == 2:
            add(bed, fx(np.zeros(int(1.4 * SR)), 'wind') * 0.06, at)
        elif i == 3:
            add(bed, fx(np.zeros(int(1.0 * SR)), 'thump') * 0.16, at + m['dur'] * 0.6)
        elif i == 4:
            for b_ in np.arange(at, at + m['dur'] + 0.1, 0.62):
                add(bed, fx(np.zeros(int(0.45 * SR)), 'heart') * 0.22, b_)
        elif i == 5:
            add(bed, fx(np.zeros(int(1.6 * SR)), 'crack') * 0.42, at + m['dur'] * 0.56)
        elif i == 6:
            add(bed, fx(np.zeros(int(1.0 * SR)), 'thump') * 0.12, at + 0.25)
            add(bed, fx(np.zeros(int(1.0 * SR)), 'thump') * 0.08, at + 1.1)
        elif i == 7:
            add(bed, fx(np.zeros(int(1.6 * SR)), 'sparkle') * 0.16, at + 0.2)
    sfx = [{'t': round(m['start'], 3), 'kind': k} for m, k in zip(meta, ['hook', 'up there', 'neck', 'price', 'heart', 'hammers', 'calf', 'payoff'])]

    master = vo_d[:, None] * 1.1 + mus * 0.30 + bed * 1.2

    # The film is a fixed 30 s: the soundtrack must be too. A read that came out short used to
    # leave a 14 s master, and because the stitch muxes with -shortest, the *video* was cut to
    # match the audio - the film silently lost half its shots. Trust the target over the read,
    # and say loudly when the read did not land on it.
    # The film's length is whatever the edit says: the timing is written after the mix (or, on a
    # re-run, already present), and an audio track shorter than the picture is what -shortest
    # turns into a short film. Prefer the edit's own duration over the target.
    film_len = float(os.environ.get('TARGET', '30'))
    tj = ROOT / 'tools' / 'timing.json'
    if tj.exists() and not os.environ.get('TIMING_AFTER'):
        try:
            declared = float(json.load(open(tj))['duration'])
            if 0.5 * film_len <= declared <= 2.0 * film_len:
                film_len = declared
                print(f'mixing to the edit: {film_len:.2f} s (target was {os.environ.get("TARGET", "30")})')
        except Exception as exc:                      # noqa: BLE001  a bad file must not stop a mix
            print(f'could not read tools/timing.json ({exc}): mixing to the target')
    want = int(round(film_len * SR))
    got = len(master)
    if got < want:
        if want - got > 0.25 * SR:            # a real shortfall, not rounding
            print(f'WARNING: the mix is {got / SR:.2f} s, {want / SR:.2f} s was asked for: padding '
                  f'with the music bed so the film keeps every shot it was timed for')
        pad = want - got
        tail = fit_len(mus[-pad:].copy(), pad) if len(mus) >= pad else fit_len(mus, pad)
        master = np.concatenate([master, tail * 0.55])
    elif got > want:
        master = master[:want]
    print(f'mix {got / SR:.2f} s -> {len(master) / SR:.2f} s')

    # a simple limiter, then -16 LUFS-ish normalisation by RMS
    master = np.tanh(master * 1.15)
    rms = np.sqrt(np.mean(master ** 2))
    master *= 0.17 / (rms + 1e-9)                     # about -16 dBFS RMS: a social-video level
    master = np.tanh(master * 1.35) * 0.94            # and a limiter that is only there when it peaks
    wav_write(AUDIO / 'soundtrack.wav', master)
    wav_write(AUDIO / 'vo_clean.wav', vo_d, SR)       # a clean narration copy
    wav_write(ROOT / 'audio_preview.wav', master, SR)  # what index.html plays in the live preview
    json.dump({'sfx': sfx, 'duration': round(total, 3)}, open(AUDIO / 'mix.json', 'w'), indent=1)
    print(f'soundtrack {len(master) / SR:.2f} s -> audio/soundtrack.wav')


def run():
    AUDIO.mkdir(exist_ok=True)
    log = open(AUDIO / 'audio.log', 'w')
    ok = True
    try:
        with _Tee(sys.stdout, log):
            main()
    except SystemExit:
        raise
    except Exception:                             # noqa: BLE001
        import traceback
        ok = False
        traceback.print_exc()
        tb = traceback.format_exc().splitlines()
        print(f'::error title=build_audio failed::{(" | ".join(tb[-8:]))[:850]}')
        Path(AUDIO / 'failed.md').write_text('```\n' + traceback.format_exc() + '\n```\n')
        raise
    finally:
        log.close()
        # a short report next to the log, for the workflow summary
        try:
            import json as _json
            meta = _json.load(open(AUDIO / 'lines.json'))
            report = [f'{len(meta)} lines, film {meta[-1]["start"] + meta[-1]["dur"] + 0.45:.2f} s']
            report += [f'  {m["start"]:6.2f}  {m["dur"]:4.2f}  {m["text"]}' for m in meta]
            if not (AUDIO / 'report.md').exists():
                Path(AUDIO / 'report.md').write_text('\n'.join(report))
        except Exception:                          # noqa: BLE001
            pass


class _Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for x in self.streams:
            try:
                x.write(s); x.flush()
            except Exception:                     # noqa: BLE001
                pass
        return len(s)

    def flush(self):
        for x in self.streams:
            x.flush()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.flush()


if __name__ == '__main__':
    AUDIO.mkdir(exist_ok=True)
    run()
