#!/usr/bin/env python3
"""Create the original upgrade and checkmate effects for the chess video."""
from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

RATE = 48_000
OUT = Path(__file__).parents[1] / "kit/public/audio"
OUT.mkdir(parents=True, exist_ok=True)


def tone(t: float, frequency: float, decay: float) -> float:
    return math.sin(2 * math.pi * frequency * t) * math.exp(-t * decay)


def pulse(t: float, start: float, low: float, high: float, decay: float = 32) -> float:
    age = t - start
    if age < 0:
        return 0.0
    # Wooden body + a short, bright contact click.
    return tone(age, low, decay) * 0.8 + tone(age, high, decay * 2.7) * 0.24


def write_wav(name: str, duration: float, create) -> None:
    samples = [create(i / RATE) for i in range(int(duration * RATE))]
    peak = max(max(samples), -min(samples), 0.001)
    # Normalize every effect so it stays audible beneath narration.
    samples = [max(-1.0, min(1.0, value / peak * 0.94)) for value in samples]
    with wave.open(str(OUT / name), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(b"".join(struct.pack("<h", int(value * 32767)) for value in samples))


def upgrade(t: float) -> float:
    result = 0.0
    for start, frequency in ((0.0, 470), (0.095, 660), (0.19, 940), (0.29, 1320)):
        age = t - start
        if age >= 0:
            result += tone(age, frequency + age * 90, 7) * 0.22
    return result


def checkmate(t: float) -> float:
    impact = pulse(t, 0.0, 68, 950, 9) * 0.8
    chord = tone(t, 110, 2.5) * 0.34 + tone(t, 164.8, 2.9) * 0.24 + tone(t, 220, 3.2) * 0.18
    return impact + chord


write_wav("upgrade.wav", 0.78, upgrade)
write_wav("checkmate.wav", 1.9, checkmate)
print(f"Wrote original upgrade and checkmate effects to {OUT}")
