#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
PYTHON="${PYTHON:-$REPO/.venv/bin/python}"
CHUNKS="${CHUNKS:-8}"
WORKERS="${WORKERS:-4}"
FPS=30
TOTAL_FRAMES=1168
CHUNK_FRAMES=$(((TOTAL_FRAMES + CHUNKS - 1) / CHUNKS))
OUT_DIR="$HERE/rendered"
CHUNK_DIR="$OUT_DIR/chunks"
mkdir -p "$CHUNK_DIR"

pids=()
for ((i=0; i<CHUNKS; i++)); do
  start=$((i * CHUNK_FRAMES))
  end=$(((i + 1) * CHUNK_FRAMES))
  (( end > TOTAL_FRAMES )) && end=$TOTAL_FRAMES
  (( start >= TOTAL_FRAMES )) && break
  printf 'Launching chunk %02d: frames %d-%d\n' "$i" "$start" "$end"
  "$PYTHON" "$HERE/render.py" --start-frame "$start" --end-frame "$end" \
    --out "$CHUNK_DIR/chunk-$(printf '%03d' "$i").mp4" &
  pids+=("$!")
  if (( ${#pids[@]} >= WORKERS )); then
    for pid in "${pids[@]}"; do wait "$pid"; done
    pids=()
  fi
done
for pid in "${pids[@]}"; do wait "$pid"; done

"$HERE/stitch.sh" "$CHUNK_DIR" "$OUT_DIR/why-humans-have-a-tailbone.mp4"
