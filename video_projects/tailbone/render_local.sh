#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
PYTHON="${PYTHON:-$REPO/.venv/bin/python}"
CHUNKS="${CHUNKS:-8}"
WORKERS="${WORKERS:-2}"
FPS=30
TOTAL_FRAMES=1168
CHUNK_FRAMES=$(((TOTAL_FRAMES + CHUNKS - 1) / CHUNKS))
OUT_DIR="$HERE/rendered"
CHUNK_DIR="$OUT_DIR/chunks"
TMP_ROOT="$OUT_DIR/chromium-tmp"
mkdir -p "$CHUNK_DIR" "$TMP_ROOT"
export PYTHON
export AWS_EXECUTION_ENV="AWS_Lambda_nodejs22.x"

pids=()
for ((i=0; i<CHUNKS; i++)); do
  start=$((i * CHUNK_FRAMES))
  end=$(((i + 1) * CHUNK_FRAMES))
  (( end > TOTAL_FRAMES )) && end=$TOTAL_FRAMES
  (( start >= TOTAL_FRAMES )) && break
  worker=$((i % WORKERS))
  tmp="$TMP_ROOT/worker-$worker"
  mkdir -p "$tmp"
  printf 'Launching vertical 3D chunk %02d: frames %d-%d\n' "$i" "$start" "$end"
  TMPDIR="$tmp" node "$HERE/render_3d.mjs" \
    --start-frame "$start" --end-frame "$end" \
    --out "$CHUNK_DIR/chunk-$(printf '%03d' "$i").mp4" &
  pids+=("$!")
  if (( ${#pids[@]} >= WORKERS )); then
    for pid in "${pids[@]}"; do wait "$pid"; done
    pids=()
  fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
rm -rf "$TMP_ROOT"

"$HERE/stitch.sh" "$CHUNK_DIR" "$OUT_DIR/why-humans-have-a-tailbone-vertical.mp4"
