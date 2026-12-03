"""Build CastleTraps' mouth track from the actual narration waveform.

Run from the kit directory: python3 scripts/castle_mouth.py

The old renderer chose a random viseme every two frames for the whole of every
word. This instead measures short-window RMS energy in voice.wav, uses the word
alignment only as a noise gate, and holds shapes long enough to avoid chatter.
The output is one entry per video frame: 0 = natural closed expression,
2 = small opening, 4 = wide opening. Only Python's standard library is needed.
"""
from array import array
import json
import math
from pathlib import Path
import sys
import wave

KIT = Path(__file__).resolve().parents[1]
VOICE = KIT / 'public' / 'castle' / 'voice.wav'
WORDS = KIT / 'src' / 'films' / 'castle' / 'words.json'
OUTPUT = KIT / 'src' / 'films' / 'castle' / 'mouth.json'
FPS = 30

words = json.loads(WORDS.read_text(encoding='utf-8'))
with wave.open(str(VOICE), 'rb') as wav:
    if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
        sys.exit('castle mouth: voice.wav must be mono 16-bit PCM')
    rate = wav.getframerate()
    samples = array('h', wav.readframes(wav.getnframes()))
if sys.byteorder != 'little':
    samples.byteswap()

frame_count = math.ceil((words[-1]['e'] + 0.65) * FPS)
window = round(rate * 0.024)  # 24 ms: tracks syllables without measuring individual cycles
raw = []
for frame in range(frame_count):
    centre = round(frame * rate / FPS)
    lo = max(0, centre - window // 2)
    hi = min(len(samples), lo + window)
    lo = max(0, hi - window)
    section = samples[lo:hi]
    rms = math.sqrt(sum(sample * sample for sample in section) / max(1, len(section))) / 32768
    raw.append(rms)

# Fast attack and slightly slower release follow the performance rather than a
# synthetic oscillator. A 25 ms lead keeps consonants from appearing late.
envelope = []
level = 0.0
for value in raw:
    level += (0.68 if value > level else 0.30) * (value - level)
    envelope.append(level)

track = []
viseme = 0
held = 99
quiet = 0
for frame, energy in enumerate(envelope):
    t = frame / FPS
    aligned = any(word['s'] - 0.035 <= t < word['e'] + 0.055 for word in words)
    audible = energy >= 0.018 or raw[frame] >= 0.032
    if not aligned or not audible:
        target = 0
    elif viseme == 4:
        # Hysteresis prevents a loud shape from rapidly alternating with a
        # small one when the waveform sits near a threshold.
        target = 2 if energy < 0.105 else 4
    elif viseme == 2:
        target = 4 if energy > 0.175 else 2
    else:
        target = 4 if energy > 0.175 else 2

    quiet = quiet + 1 if target == 0 else 0
    if target == 0 and quiet < 2:
        target = viseme  # two quiet frames before closing: no one-frame dropouts
    if viseme and target > viseme and held < 3:
        target = viseme  # openings hold for at least 100 ms
    if viseme == 4 and target == 2 and held < 3:
        target = viseme
    if target != viseme:
        viseme = target
        held = 0
    else:
        held += 1
    track.append(viseme)

# Never leave a talking mouth after the supplied narration has ended.
last_word_end = words[-1]['e']
for frame in range(frame_count):
    if frame / FPS >= last_word_end + 0.09:
        track[frame] = 0

OUTPUT.write_text(json.dumps(track, separators=(',', ':')) + '\n', encoding='utf-8')
changes = sum(a != b for a, b in zip(track, track[1:]))
active = sum(value != 0 for value in track)
print(f'{OUTPUT.relative_to(KIT)}: {len(track)} frames, {changes} changes '
      f'({changes / (len(track) / FPS):.2f}/s), {active / FPS:.2f}s open, '
      f'{len(track) - active} natural-expression frames')
