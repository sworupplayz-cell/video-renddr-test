# Levy Rozman — The GM Question

A 16:9, 1920×1080, 30 fps documentary edit for the script supplied in chat. The visual language follows the user’s earlier 4000 Elo reference: cream textured paper, bold condensed numbers, italic serif headings, handwritten red annotations, real chess/Levy B-roll, asymmetric split screens, animated type and staggered red/gold callouts. Paper edges and type settle in on split layouts; the footage uses deliberate push-ins and alternating warm/archival grades; red handwriting and gold callouts arrive as a second beat; selective short wipes and dissolves punctuate the mostly quick-cut edit. The reference is a visual/editorial guide, not reused content.

## What is included

- `script.txt`: the user's original script, preserved.
- `narration.json`: the edit-ready narration; two factual clarifications are noted in `SOURCES.md`.
- `graphics.py`: original data graphics, no external templates.
- `timeline.py`: semantic 2–4.5 second pacing (72 shots; about 2.97 seconds per visual), with frame-safe paper wipes and selective transitions.
- `graphics.py` / `render.py`: motion-ready paper, type, and accent layers; text settles in, red/gold annotations follow, split panels slide, and B-roll receives graded camera movement.
- `captions.py`: forced word alignment, rounded subtitle pills and clean ASS/SRT subtitles.
- `audio.py`: original quiet cinematic score, narration mastering and ducking.
- `render.py`: parallel chunk rendering, stitch, AAC mux and decode check.
- `blob_transfer.py`: split/restore verified unreferenced Git blobs without committing large private files.
- `.github/workflows/chess-levy.yml`: GitHub Actions plan → audio + parallel chunks → stitch → optional delivery manifest.

## Local setup

```bash
python -m pip install -r chess-video/requirements.txt
# imageio-ffmpeg supplies a bundled FFmpeg when no system binary is present.
# GitHub Actions does not rely on apt repositories.
python chess-video/prepare.py --source /path/to/Will-Levy-Become-a-Grandmaster-QHD-60fps.mp4
python chess-video/captions.py --voice-dir chess-video/assets/private/voice --out chess-video/timings.json
python chess-video/timeline.py --timings chess-video/timings.json --out chess-video/.cache/plan.json --chunks 8
python chess-video/audio.py --voice-dir chess-video/assets/private/voice --out chess-video/.cache/master.wav
python chess-video/render.py --plan chess-video/.cache/plan.json --chunk 0 --out chess-video/out/chunk-00.mp4
# Repeat for chunks 1-7, or run the GitHub workflow.
python chess-video/render.py --plan chess-video/.cache/plan.json --stitch --chunks-dir chess-video/out --audio chess-video/.cache/master.wav --out chess-video/out/Will-Levy-Become-a-Grandmaster-1080p30.mp4
```

## GitHub rendering and Drive delivery

1. Push changes to the current branch. The workflow runs automatically on branch pushes that touch `chess-video/**` or the workflow; it can also be dispatched manually once GitHub lists it.
2. The workflow restores only short sanitized B-roll clips and generated narration from `assets-manifest.json`. The 80 MB private originals are never committed.
3. GitHub renders scene chunks in parallel, stitches them, muxes one continuous master track, verifies 1920×1080/30 fps and uploads an Actions artifact.
4. With `publish_blobs=true`, it also stages the final archive as unreferenced Git blobs and commits only `delivery.json` to the current branch. Arena can restore that archive and upload the MP4 to the connected Google Drive.

Narration is a separately selected, non-impersonating English narrator; the supplied videos’ original audio is not used. The aligned edit has 95 caption cues and 72 frame-quantized shots across eight default chunks.

The unreferenced blobs are not a permanent private store. They are not linked from Git history, but anyone who knows their SHA could access them in a public repository; do not stage secrets or material that must remain confidential. The full originals stay outside Git. Re-stage a fresh asset archive if GitHub garbage-collects old blobs.

## Visual assets

Anton, Playfair Display Italic and Caveat are bundled with their OFL licenses. The paper texture is local and the footage is derived only from the user-supplied Levy edit.

## Fact checking

The FIDE rating and peak, title requirements, arithmetic and October 2026 interview were checked. The supplied Chess.com `281 IMs / 1 GM` statistic could not be independently located; it is visibly attributed and explicitly not a personal or lifetime probability. See `SOURCES.md` for URLs and caveats.
