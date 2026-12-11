#!/bin/sh
# Minimal ffprobe stand-in for environments that only have FFmpeg (e.g. the
# imageio-ffmpeg wheel in .venv): supports the one query the toolkit uses,
# `ffprobe -v error -show_entries format=duration -of csv=p=0 FILE`.
# Usage: PATH="$PWD/../.cache/bin:$PATH" (see SETUP-NOTES.md)
for last; do :; done
[ -f "$last" ] || { echo "ffprobe-shim: no input file" >&2; exit 1; }
ffmpeg -hide_banner -i "$last" 2>&1 | sed -n 's/.*Duration: \([0-9][0-9:.]*\).*/\1/p' | head -1 |
  awk -F'[:,]' '{ printf "%.3f\n", $1 * 3600 + $2 * 60 + $3 + ($4 ? $4 / 100 : 0) }'
