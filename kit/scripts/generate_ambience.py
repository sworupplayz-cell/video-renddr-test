#!/usr/bin/env python3
"""Make an original, low-key instrumental bed (no source soundtrack or voices)."""
from __future__ import annotations

import argparse
import math
import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 22_050
# A restrained D-major / B-minor palette that shifts slowly enough to sit under a visual study.
CHORDS = [
    (73.42, 110.00, 146.83, 220.00),
    (55.00, 82.41, 110.00, 164.81),
    (61.74, 92.50, 123.47, 185.00),
    (49.00, 73.42, 98.00, 146.83),
    (65.41, 98.00, 130.81, 196.00),
    (55.00, 82.41, 110.00, 164.81),
    (73.42, 110.00, 146.83, 220.00),
    (61.74, 92.50, 123.47, 185.00),
]
PENTATONIC = [293.66, 329.63, 440.00, 493.88, 587.33, 659.25, 880.00]


def render(path: Path, duration: float) -> None:
    rng = np.random.default_rng(73)
    chunk_seconds = 2
    chunk_samples = SAMPLE_RATE * chunk_seconds
    total_samples = int(duration * SAMPLE_RATE)
    path.parent.mkdir(parents=True, exist_ok=True)

    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        for start in range(0, total_samples, chunk_samples):
            count = min(chunk_samples, total_samples - start)
            t = (np.arange(count, dtype=np.float64) + start) / SAMPLE_RATE
            left = np.zeros(count, dtype=np.float64)
            right = np.zeros(count, dtype=np.float64)

            chord_slot = (t // 16).astype(np.int64)
            for chord_index, chord in enumerate(CHORDS):
                active = chord_slot % len(CHORDS) == chord_index
                if not np.any(active):
                    continue
                local_t = t[active]
                # Soft, slightly detuned partials create a warm glassy pad rather than a hard synth tone.
                pad = np.zeros(len(local_t), dtype=np.float64)
                for partial, hz in enumerate(chord):
                    amp = (0.020, 0.013, 0.008, 0.004)[partial]
                    lfo = 0.82 + 0.18 * np.sin(2 * math.pi * (0.035 + partial * 0.006) * local_t + partial)
                    pad += amp * lfo * np.sin(2 * math.pi * hz * local_t + partial * 0.23)
                    pad += amp * 0.16 * np.sin(2 * math.pi * hz * 1.003 * local_t + partial)
                left[active] += pad * 0.94
                right[active] += pad * 0.86

            # A gentle low pulse every two seconds and one airy pentatonic bell every four.
            pulse_phase = np.mod(t, 2.0)
            pulse_env = np.exp(-pulse_phase * 3.0) * (pulse_phase < 0.65)
            pulse = 0.018 * pulse_env * np.sin(2 * math.pi * (55 + 3 * np.sin(2 * math.pi * 0.07 * t)) * t)
            left += pulse
            right += pulse * 0.8

            for onset in range((start // SAMPLE_RATE) // 4 - 1, int((start + count) / SAMPLE_RATE / 4) + 2):
                hit = onset * 4.0 + 0.4
                if hit < start / SAMPLE_RATE or hit >= (start + count) / SAMPLE_RATE:
                    continue
                hz = PENTATONIC[(onset * 3 + onset // 5) % len(PENTATONIC)]
                local = t - hit
                env = np.exp(-local * 1.7) * (local >= 0)
                bell = 0.014 * env * (np.sin(2 * math.pi * hz * local) + 0.28 * np.sin(2 * math.pi * hz * 2.01 * local))
                pan = 0.5 + 0.36 * math.sin(onset * 0.71)
                left += bell * (1 - pan)
                right += bell * pan

            # Very quiet deterministic air keeps the pad from feeling sterile.
            noise = rng.normal(0, 0.0007, count)
            left += noise
            right += noise[::-1] * 0.8
            fade_in = np.clip(t / 4.0, 0, 1)
            fade_out = np.clip((duration - t) / 5.0, 0, 1)
            envelope = np.minimum(fade_in, fade_out)
            stereo = np.stack((left * envelope, right * envelope), axis=1)
            pcm = np.clip(stereo * 2.0 * 32767, -32768, 32767).astype("<i2")
            wav.writeframes(pcm.tobytes())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--duration", type=float, default=934.0)
    args = parser.parse_args()
    render(args.output, args.duration)
    print(f"Wrote original ambient bed: {args.output} ({args.duration:.1f}s)")


if __name__ == "__main__":
    main()
