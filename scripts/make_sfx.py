#!/usr/bin/env python3
"""Generate original, tiny chess-video sound effects without external media."""
from __future__ import annotations
import math
import random
import struct
import wave
from pathlib import Path

RATE = 48000
OUT = Path(__file__).parents[1] / "kit/public/audio"
OUT.mkdir(parents=True, exist_ok=True)


def envelope(t: float, duration: float, attack: float = 0.004, release: float = 0.1) -> float:
    if t < attack:
        return t / attack
    if t > duration - release:
        return max(0.0, (duration - t) / release)
    return 1.0


def write_wav(name: str, duration: float, fun) -> None:
    frames = []
    for i in range(int(RATE * duration)):
        t = i / RATE
        sample = max(-1.0, min(1.0, fun(t)))
        frames.append(struct.pack('<h', int(sample * 32767)))
    with wave.open(str(OUT / name), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b''.join(frames))


# Soft wooden piece landing.
def move(t: float) -> float:
    thump = math.sin(2 * math.pi * 105 * t) * math.exp(-t * 28)
    click = math.sin(2 * math.pi * 1680 * t) * math.exp(-t * 70)
    return (thump * 0.34 + click * 0.10) * envelope(t, 0.28, 0.002, 0.16)

# Two-layer contact impact for a capture.
def capture(t: float) -> float:
    low = math.sin(2 * math.pi * (92 - 40 * t) * t) * math.exp(-t * 14)
    snap = math.sin(2 * math.pi * 1100 * t) * math.exp(-t * 55)
    return (low * 0.42 + snap * 0.12) * envelope(t, 0.44, 0.002, 0.25)

# A fast rising digital shimmer, original synthesis.
def upgrade(t: float) -> float:
    tones = 0.0
    for start, freq in ((0.00, 440), (0.075, 660), (0.15, 880), (0.23, 1320)):
        local = t - start
        if local >= 0:
            tones += math.sin(2 * math.pi * (freq + local * 220) * local) * math.exp(-local * 6)
    sparkle = math.sin(2 * math.pi * 2400 * t) * math.exp(-t * 12)
    return (tones * 0.10 + sparkle * 0.035) * envelope(t, 0.72, 0.006, 0.28)

# Weighty resolution impact, used only on mate.
def checkmate(t: float) -> float:
    bass = math.sin(2 * math.pi * 62 * t) * math.exp(-t * 3.2)
    fifth = math.sin(2 * math.pi * 93 * t) * math.exp(-t * 4.0)
    bell = math.sin(2 * math.pi * 740 * t) * math.exp(-t * 3.5)
    strike = math.sin(2 * math.pi * 1800 * t) * math.exp(-t * 50)
    return (bass * 0.30 + fifth * 0.17 + bell * 0.08 + strike * 0.07) * envelope(t, 1.8, 0.003, 0.55)


write_wav('move.wav', 0.28, move)
write_wav('capture.wav', 0.44, capture)
write_wav('upgrade.wav', 0.72, upgrade)
write_wav('checkmate.wav', 1.8, checkmate)
print(f'Wrote original WAV SFX to {OUT}')
