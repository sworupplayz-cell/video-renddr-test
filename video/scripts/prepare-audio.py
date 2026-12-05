#!/usr/bin/env python3
"""Create a subtle, original ambient bed for the narration (no external music asset)."""
from __future__ import annotations
import math
import random
import struct
import wave
from pathlib import Path

RATE = 24000
DURATION = 276.0
OUT = Path(__file__).resolve().parents[1] / 'public' / 'music.wav'

# Slow, minor-key harmonic movement with restrained plucked accents. Frequencies are
# intentionally soft under dialogue; the final mix controls the bed level separately.
CHORDS = [
    (55.0, 65.41, 82.41, 110.0),       # A minor
    (43.65, 55.0, 65.41, 87.31),       # F major, low voicing
    (51.91, 65.41, 77.78, 103.83),     # G major
    (49.0, 58.27, 73.42, 98.0),        # D minor
]


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def sample(t: float) -> float:
    chord_length = 16.0
    chord_index = int(t // chord_length) % len(CHORDS)
    chord_pos = (t % chord_length) / chord_length
    notes = CHORDS[chord_index]
    # Crossfade to the next chord over the final two seconds of each bar.
    next_notes = CHORDS[(chord_index + 1) % len(CHORDS)]
    xfade = smoothstep(max(0.0, (chord_pos - 0.86) / 0.14))

    fade_in = smoothstep(min(1.0, t / 3.0))
    fade_out = smoothstep(min(1.0, max(0.0, (DURATION - t) / 6.0)))
    global_env = fade_in * fade_out

    tone = 0.0
    for i, freq in enumerate(notes):
        f2 = next_notes[i]
        f = freq * (1.0 - xfade) + f2 * xfade
        # Four soft harmonics keep the bed warm rather than buzzy or synthetic-sounding.
        phase = 2.0 * math.pi * f * t
        phase2 = 2.0 * math.pi * (f * 1.003) * t
        tone += (math.sin(phase) + 0.22 * math.sin(phase * 2) + 0.08 * math.sin(phase * 3) + 0.06 * math.sin(phase2)) / (1 + i * 0.18)

    # A very low, soft pulse every four seconds; no hard drum transient under speech.
    pulse_phase = t % 4.0
    pulse = math.sin(2.0 * math.pi * 54.0 * pulse_phase) * math.exp(-pulse_phase * 2.1)
    pulse *= 0.11

    # A faint high airy layer moves slowly in stereo.
    airy = math.sin(2.0 * math.pi * 176.0 * t + 0.2 * math.sin(2.0 * math.pi * 0.07 * t)) * 0.07
    return (tone * 0.065 + pulse + airy) * global_env


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261205)
    frames = int(RATE * DURATION)
    with wave.open(str(OUT), 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        block = bytearray()
        for i in range(frames):
            t = i / RATE
            mono = sample(t)
            # Tiny deterministic stereo drift, far below the voice.
            pan = math.sin(2 * math.pi * 0.035 * t) * 0.08
            left = max(-1.0, min(1.0, mono * (1.0 - pan)))
            right = max(-1.0, min(1.0, mono * (1.0 + pan)))
            block.extend(struct.pack('<hh', int(left * 32767), int(right * 32767)))
            if len(block) >= 48000:
                wf.writeframesraw(block)
                block.clear()
        if block:
            wf.writeframesraw(block)
    print(f'Wrote {OUT} ({DURATION:.1f}s, {RATE}Hz stereo)')


if __name__ == '__main__':
    main()
