# Real-Life Informational Shorts Toolkit — User Guide

Renders 1080×1920 (9:16) vertical documentaries — incidents, facts, biographies,
explainers — from a declarative shotlist. Footage-first: real photos, archival
stills, maps, documents and clips carry the story. No anime VFX (no speedlines,
aura rings, reticles, sticker borders or cut-out halos). Captions use the
Montserrat Black #FCE303 dead-center stretch-blur look.

Demo included: `demo/` — "The Great Molasses Flood (1919)", 56.5 s, 16 scenes.

## Folder layout

```
reallife_video_kit/
├── PRODUCTION_BIBLE.md   # Story forensics, pacing & audio spec of the Molasses Flood demo
├── TOOLKIT_GUIDE.md      # This guide
├── config.py             # Style constants, captions, motion presets, audio targets, enums
├── schema.py             # Validator (meta is free-form; scenes/captions/transitions are enums)
├── render_video.py       # Master CLI renderer -> 1080x1920 H.264 MP4 + -14 LUFS audio
├── shotlist_to_project.py # Compiler: shotlist.json (+ alignment.json) -> strict project.json
├── script_to_project.py   # Auto-director: plain script + assets -> project.json
├── build_assets.py        # Regenerates SFX WAVs, BGM loops, paper texture
├── core/                  # scenes, transitions, captions, overlays, grading, cutout, audio_engine, ...
├── tools/                 # align_captions, fetch_assets, contact_sheet, osm_map, prepare_asset
├── assets/                # fonts (4x Montserrat), sfx (12), bgm (5), textures
├── templates/
│   └── example_shotlist.json  # Documented shotlist template (this file's sibling)
└── demo/
    ├── script.txt, alignment.json (151 words)
    ├── audio/voice_final.wav (50.68 s)
    ├── shotlist.json, project.json   # 16 scenes, 74 caption cues, 56.54 s
    ├── out/demo_draft.mp4             # verified half-res draft
    └── out/molasses_flood_demo.mp4    # verified full-resolution master (97.1 MB)
```

## Quickstart

```bash
cd /home/user/reallife_video_kit

# 1. Write (or copy) a shotlist
cp templates/example_shotlist.json my_shotlist.json
# edit my_shotlist.json: narration, visuals, audio, credits, sources

# 2. Compile into a strict project.json
python3 shotlist_to_project.py my_shotlist.json \
  --out my_project.json \
  --alignment alignment.json        # optional word-level timestamps from tools/align_captions.py

# 3. Preview fast (half res, <=24 fps, CRF 25, no grain)
python3 render_video.py my_project.json --out preview.mp4 --draft

# 4. Final master (1080x1920, CRF 18, bitrate capped, two-pass audio mux)
python3 render_video.py my_project.json --out final.mp4

# QA stills instead of a video
python3 render_video.py my_project.json --stills 4.0,21.2,48.2 --stills-dir qa/
```

CLI reference:

- `shotlist_to_project.py SHOTLIST [--out OUT] [--alignment ALIGNMENT] [--voiceover PATH] [--fps FPS]`
- `render_video.py PROJECT [--out OUT] [--fps FPS] [--draft] [--no-strict] [--stills TS] [--stills-dir DIR]`
- `schema.py PROJECT` — validate a compiled project (warnings on long shots > 5.2 s)

## Shotlist format

Top-level keys:

| Key | Type | Notes |
|-----|------|-------|
| `meta` | object | `title`, `fps` (30/60), `voice_tail_s`, `crf`, `video_maxrate` (e.g. `"14M"`), `video_bufsize` (e.g. `"28M"`). Bitrate caps reach ffmpeg via `-maxrate`/`-bufsize`. |
| `audio` | object | `voiceover` path relative to kit root, `bgm` name (`documentary_pulse_100bpm`, `story_piano_84bpm`, `curious_facts_112bpm`, `dark_suspense_122bpm`, `intense_trap_128bpm`) |
| `captions` | object | `preset`: `classic_yellow`, `classic_caps`, `classic_white_italic` |
| `credits` | string[] | lines shown on the sources end card |
| `sources` | string[] | source URLs / citations shown on the end card |
| `endcard_title` | string | end card heading, e.g. `"SOURCES"` |
| `beats` | object[] | narration beats; each beat = `narration` + `shots` array |

Each shot requires `type` and `transition`; `weight` (default 1.0) stretches/shrinks the shot's duration share.

Scene types (`type`):

| Scene | Required/key fields | Typical use |
|-------|---------------------|-------------|
| `photo_ken_burns` | `visual`, `fit`, `y`, optional `motion`, `focus`, `card_zoom`, `wiggle_px`, `wiggle_rot`, `grade`, `overlays` | stills, documents, maps |
| `clip_punch` | `visual` (mp4), `clip_start`, `grade` | archival video clip with push-in |
| `photo_stack` | `panels[]` with `image`, `enter_at`, `y`, `width_ratio`; optional `background` | evidence sequence on paper texture |
| `split_compare` | `image_a`, `image_b`, `mode` (`stacked`/`wipe`), `labels[]`, `pan_y_a/b`, optional `wipe_at`/`wipe_duration` | then / now, before / after |
| `map_focus` | `visual`, `focus` [x, y], `zoom_start`, `zoom_end`, `pin_at` | map zoom + location pin |
| `timeline_explainer` | `events[]` with `year`, `text`, `at`; optional `background` | dated timeline (vertical) |
| `stat_reveal` | `value`, `label`, optional `background`, `count_duration` | big number count-up |
| `quote_card` | `quote`, `attribution`, optional `image` | witness / historical quote |
| `sources_endcard` | (auto-added by compiler) | single end card listing every source |

Transitions (`transition`): `none`, `hard_beat_cut`, `whip_slide_left/right/up`, `zoom_punch_blur`, `lens_mirror_zoom`, `impact_flash_white`, `defocus_cross`, `cross_dissolve`, `dip_to_black`, `film_burn`, `light_leak_wipe`. Each maps to an auto SFX (`whoosh_whip`, `zoom_punch`, `impact_boom`, `flash_hit`, …).

Overlays (`overlays[]`): `location_pin`, `document_highlighter` (box [x,y,w,h], start, wipe_duration, opacity), `photo_popup` (image, x, y, width, angle, start), `cta_arrow`.

Grades (`grade`): `none`, `natural`, `archival_bw`, `archival_sepia`, `cinematic`, `muted_news`, `cool_night`, `warm_memory`.

Pacing (strict validator): shot duration 0.6–8.0 s (warn > 5.2 s), transition 0.16–0.55 s.

## Audio

Master targets: −14 LUFS, −1 dBTP true peak, 44.1 kHz stereo. Voice is trimmed of silence (>200 ms pauses tightened to 110 ms), compressed, and leveled; BGM ducks −16 dB under active voice and sits −7 dB idle; documentary SFX at −8 dB.

## Low-RAM boxes

On 2 GB, no-swap machines the renderer encodes video-only (rawvideo pipe → x264) in pass 1, then muxes the mastered WAV audio in a second ffmpeg pass (`-c:v copy`, AAC 192k, `+faststart`). This keeps ffmpeg RSS flat (~345 MB) — the old single-pass mux OOM-killed at ~1.1 GB because libavformat's interleave buffer piled up compressed video while the audio demuxer was choked.

Draft renders are memory-cheap and fast: use `--draft` to approve pacing and captions before the final 1080×1920 pass (~5 min for a 56 s short on 2 CPUs).