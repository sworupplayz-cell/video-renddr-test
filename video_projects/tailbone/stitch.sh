#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
PYTHON="${PYTHON:-$REPO/.venv/bin/python}"
CHUNK_DIR="${1:-$HERE/rendered/chunks}"
OUT="${2:-$HERE/rendered/why-humans-have-a-tailbone-vertical.mp4}"
DURATION="38.92"
FFMPEG="$($PYTHON -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')"
mkdir -p "$(dirname "$OUT")"

LIST="$(mktemp)"
trap 'rm -f "$LIST"' EXIT
while IFS= read -r file; do printf "file '%s'\n" "$file" >> "$LIST"; done < <(find "$CHUNK_DIR" -maxdepth 1 -type f -name 'chunk-*.mp4' | sort)
[[ -s "$LIST" ]] || { echo "No chunk-*.mp4 files in $CHUNK_DIR" >&2; exit 1; }

VIDEO_ONLY="${OUT%.mp4}.video-only.mp4"
"$FFMPEG" -hide_banner -loglevel error -y -f concat -safe 0 -i "$LIST" -c copy "$VIDEO_ONLY"

# Keep the music beneath narration and fade the bed during the last two seconds.
"$FFMPEG" -hide_banner -loglevel error -y \
  -stream_loop -1 -i "$HERE/../../ANIME NEPALI video_toolkit/assets/bgm/dark_suspense_122bpm.wav" \
  -i "$HERE/assets/tailbone_narration.mp3" \
  -filter_complex "[0:a]atrim=duration=${DURATION},volume=0.075,afade=t=out:st=36.92:d=2[bed];[1:a]volume=1.35,apad,atrim=duration=${DURATION}[voice];[bed][voice]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95,loudnorm=I=-16:TP=-1.5:LRA=11[a]" \
  -i "$VIDEO_ONLY" -map 2:v:0 -map "[a]" \
  -c:v copy -c:a aac -b:a 192k -movflags +faststart -t "$DURATION" \
  -metadata title="Why Humans Have a Tailbone" \
  -metadata comment="1080x1920 9:16 at 30fps; continuous 3D CGI animation with burned-in English captions" \
  "$OUT"

"$FFMPEG" -hide_banner -loglevel error -i "$OUT" -f null -
"$FFMPEG" -hide_banner -i "$OUT" 2>&1 | tail -n 18 || true
printf '\nFinal video: %s\n' "$OUT"
