# Will Levy Rozman Become a Grandmaster? — 1080p30 Documentary Pipeline

Editorial, non-AI-aesthetic 16:9 1080p 30fps chess documentary rendered in parallel chunks on GitHub Actions.

## Layout
- `audio/` — Synthesized narration (`vo_01.mp3`–`vo_10.mp3`) generated verbatim from the supplied script + `vo_timing.json`.
- `clips/` — Curated, cropped, muted 1920x1080 30fps B-roll excerpts extracted from the user's Google Drive folder (`vidoes for reference `):
  - `The-Chess-Game-SnapYT.App.mp4` (wooden cinematic pieces)
  - `Amazing-HDR-8k-SnapYT.App.mp4` (metallic cinematic pieces)
  - `GothamChess-raging-for-SnapYT.App.mp4` (cropped Levy Rozman & clean online board)
  - `Magnus-Carlsen-Vs-SnapYT.App.mp4` (13-year-old Magnus Carlsen vs Garry Kasparov)
- `stills/` — Editorial photography (Levy Rozman portraits, classical tournament hall, DGT 2500 clock).
- `script_manifest.py` — Verbatim narration segments, pacing pauses, chapter labels, caption highlight keywords.
- `timeline.py` — Frame-exact 61-shot storyboard synced to narration beats.
- `audio_build.py` — Voice processing, original felt-piano documentary score, analog wooden SFX, `-14.5 LUFS` mastering, and `faster-whisper` word-level subtitle alignment (with pause-aware RMS fallback).
- `render_engine.py` — Deterministic frame-by-frame 1920x1080 renderer (warm cream paper texture, matte charcoal, subtle film grain, editorial typography using `ANIME NEPALI video_toolkit/assets/fonts/Montserrat-*.ttf`).

## Workflow
`.github/workflows/render-levy-gm.yml` runs automatically on push to `arena/ae3c68f2-video-renddr-test` (or manual `workflow_dispatch`):
1. `plan` — Builds exact frame ranges for 8 parallel chunks.
2. `audio` — Masters `master.wav` and generates `aligned_cues.json` + `Will-Levy-Become-a-Grandmaster-1080p30.en.srt`.
3. `render` (×8 parallel jobs) — Renders disjoint frame ranges as H.264 chunks (`crf 21`, `-maxrate 3000k`, 30fps).
4. `stitch` — Stream-copies chunks together, muxes `master.wav`, runs `ffprobe` + full decode verification, produces a 16-frame QA contact sheet, and uploads the `Levy-Rozman-GM-1080p30` artifact.
5. `gdrive_upload` — Uploads directly to Google Drive when `GDRIVE_CREDENTIALS_JSON` and `GDRIVE_FOLDER_ID` secrets are configured.

## Factual notes
- Levy Rozman FIDE classical rating: `2318` (Dec 2026), peak `2421` (Aug 2018, age 22), FIDE ID `2039877`.
- October 20, 2026 *El Mundo* interview quote attributed directly to source.
- The 281-IM Chess.com cohort figure (`1 / 281 = 0.36%`) is presented as supplied in the user's script and clearly footnoted as unverified in the on-screen graphics.
