# Long-Form 16:9 Video Toolkit — User Guide

Converts the original Anime Anxiety Shorts engine into a **1920x1080 (16:9)
long-form** renderer. It keeps the anime editing language (speedlines, manga
camera moves, whip/zoom transitions, yellow captions) but removes the Shorts
limits: scenes can run for minutes, captions sit in the lower third, and
renders are split across parallel GitHub Actions jobs.

## What changed from the Shorts version

| Area | Before (Shorts) | Now (long-form 16:9) |
|---|---|---|
| Canvas | 1080x1920 (9:16) | **1920x1080 (16:9)** |
| Shot length | 0.35–7.5 s hard cap | 0.5–600 s; ~3–15 s recommended |
| Captions | 1–3 words, dead-center | 5–8 word phrases, lower third |
| Voice pauses | 140 ms hard trim | 250 ms trim, natural 120 ms breaths |
| Video clips | Entire clip decoded into RAM | **Streaming decoder** (bounded RAM) |
| BGM looping | Hard tile (clicks on long videos) | Crossfaded seamless loop |
| Rendering | One local process | **Parallel GitHub Actions chunks** |
| Structure | Shorts only | Title cards, chapter banners, lower thirds |

## Folder layout

```
ANIME NEPALI video_toolkit/
├── config.py                 # 1920x1080 defaults, long-form pacing, caption presets
├── schema.py                 # Validator (16:9 + long-form rules)
├── render_video.py           # Master renderer + chunk/audio/plan modes
├── script_to_project.py      # Script + assets -> long-form project.json
├── build_assets.py           # Regenerates SFX, BGM loops, paper texture
├── requirements.txt          # numpy, opencv-headless, pillow, scipy
├── core/
│   ├── scenes.py             # All scene renderers + streaming clip decoder
│   ├── backgrounds.py        # Procedural 16:9 backgrounds
│   ├── transitions.py        # 7 transition shaders
│   ├── captions.py           # Landscape caption engine
│   ├── overlays.py           # HUD, lower thirds, chapter banners, CTA...
│   ├── audio_engine.py       # Voice, seamless BGM, SFX, -14 LUFS
│   ├── cutout.py             # Cutout / sticker / aura / compositor
│   ├── grading.py            # Color grades + atmospheric VFX
│   └── easing.py
├── assets/                   # Fonts, SFX, BGM, textures
├── templates/
│   ├── longform_example.json # Small renderable 16:9 quickstart (used by CI)
│   ├── example_project.json  # Full scene-type showcase
│   └── example_shotlist.json # Real-life toolkit doc (legacy)
└── demo/                     # Converted 16:9 demo project + legacy 9:16 MP4
```

> The bundled `demo/toolkit_showcase_demo.mp4` is the original 9:16 showcase.
> It is kept only as sample footage for `anime_clip_punch`; new renders are 16:9.

## Quickstart (local)

```bash
cd "ANIME NEPALI video_toolkit"
pip install -r requirements.txt          # ffmpeg/ffprobe required on PATH

# 1. Turn a script + asset folder into a long-form project
python3 script_to_project.py \
  --script my_script.txt \
  --assets-dir ./my_assets \
  --voiceover ./voice.mp3 \
  --title "MY DOCUMENTARY" \
  --subtitle "The story nobody tells" \
  --outro "THANKS FOR WATCHING" \
  --shot-duration 5 \
  --out project.json

# 2. Validate
python3 schema.py project.json

# 3. Fast draft preview (half-res, <=24fps)
python3 render_video.py project.json --out preview.mp4 --draft

# 4. Full 1920x1080 master
python3 render_video.py project.json --out final.mp4
```

### Useful project options

- `meta.width` / `meta.height`: defaults to 1920x1080; any 16:9 size works.
- `meta.fps`: 24, 30 (default), or 60.
- `audio.max_pause_ms` / `keep_pause_ms`: default 250/120 for natural narration.
- `captions.preset`: `landscape_yellow` (default), `landscape_clean`,
  `landscape_caps`, or the legacy center presets (`anime_anxiety_classic`, etc.).
- `scenes[].type`: now includes `title_card` for intros/chapters/end cards.
- `overlays[]`: `lower_third`, `chapter_banner`, `hud_lockon_reticle`,
  `speech_bubble_highlighter`, `popup_cutout`, `stat_badge`, `cta_arrow`.

## Render on GitHub (fastest path — no chat rendering)

Workflow: `.github/workflows/render-longform.yml` (manual `workflow_dispatch`).

1. Push this repo to GitHub.
2. Open **Actions → Render Long-Form 16:9 Video (Parallel) → Run workflow**.
3. Inputs:
   - `project`: project JSON path (default `templates/longform_example.json`)
   - `fps`: 24 / 30 / 60
   - `chunks`: parallel jobs (8 by default; raise to 16–20 for long videos)
   - `crf` / `preset`: quality/speed tradeoff (`veryfast` is a good default)
   - `draft`: half-res preview
4. When the run finishes, download the final MP4 from **Artifacts**.

### How it works

- **Plan job** computes the exact frame count from the prepared timeline.
- **Audio job** masters the full audio track once (voice, seamless BGM, SFX).
- **Render matrix** renders disjoint frame ranges in parallel; every frame is a
  pure function of global time, so chunk boundaries are seamless.
- **Stitch job** concatenates chunks with stream copy and muxes the audio.

The same modes are available locally for custom pipelines:

```bash
python3 render_video.py project.json --print-plan --out unused
python3 render_video.py project.json --audio-only --out master.wav
python3 render_video.py project.json --video-only --start-frame 0 --end-frame 1800 --out chunk.mp4
```

### Speed notes

- More chunks = faster wall-clock time, but each job repeats setup (~30–60 s).
  For short videos use 4–8 chunks; for multi-minute videos use 16–20.
- `ultrafast`/`superfast` encode faster but produce larger files; `veryfast`
  is the recommended balance for artifact downloads.
- Video clips are streamed, so long 1080p B-roll no longer exhausts RAM.
- Long BGM tracks are crossfaded at every loop seam, avoiding clicks.

## Path note

The original guides referenced `/home/user/video_toolkit/` and
`/home/user/reallife_video_kit/`. Run commands from this folder; `config.py`
resolves `assets/` relative to itself, so the toolkit works from any location.

## Validation / integrity

All Python modules compile and all bundled JSON parses. Draft renders of
`templates/longform_example.json` and `templates/example_project.json` were
tested locally, including a 3-chunk render + audio mux that matches a
single-process render frame-for-frame at the seams.
