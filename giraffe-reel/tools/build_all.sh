#!/usr/bin/env bash
# Everything up to a watchable film, from a fresh checkout:
#   voice -> timings -> music + effects -> frames -> mp4
# Needs Node 18+, ffmpeg, Python 3.10-3.13 and the repo's kit (claude-animation-skills).
#   bash tools/build_all.sh            # the film
#   SUBS=1 bash tools/build_all.sh     # and burn the captions into the bottom third too
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$HERE"

PY="${PY:-python3}"
$PY --version
node --version
ffmpeg -hide_banner -version | head -1

mkdir -p audio tmp out

# 1. the voice needs the kit's free Kokoro voice models (kit/setup.sh --voice, ~1 GB once)
if [ ! -s audio/vo.wav ] || [ "${FORCE_VOICE:-0}" = "1" ]; then
  "$PY" tools/build_audio.py
else
  echo "using the existing audio/vo.wav"
  [ -s audio/words.json ] || "$PY" tools/build_audio.py
fi

# 2. the edit: shot boundaries and captions from the voice timings
"$PY" tools/build_timing.py

# 3. the pictures
bash tools/setup.sh
for f in src/*.js; do node --check "$f"; done
GL="${GL:-swiftshader}" node tools/render.mjs frames 30

# 4. the film
if [ "${SUBS:-0}" = "1" ]; then
  "$PY" - <<'PY'
from pathlib import Path
p = Path('index.html'); h = p.read_text()
if 'class="subs"' not in h.split('<body')[1][:40]:
    p.write_text(h.replace('<body>', '<body class="subs">', 1))
PY
fi
"$PY" tools/stitch.py
ls -lh out/
