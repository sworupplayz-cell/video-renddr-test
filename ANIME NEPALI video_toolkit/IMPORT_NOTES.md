# Import Notes

Imported from Google Drive on 2026-12-08.

- Source folder: `ANIME NEPALI video_toolkit`
- Drive link: https://drive.google.com/drive/folders/1diYlpB4AEb0UObAX_DTK0SuA8rkaKiJp
- Imported into: `ANIME NEPALI video_toolkit/` in the `video-renddr-test` repo.

## Two toolkits share this folder on Drive

The Drive folder mixes two document sets:

1. **Anime Anxiety Shorts toolkit** (created 2026-11-28) — matches the code and
   assets in this folder (`config.py`, `core/`, `demo/`, anime `assets/`).
   Its docs are kept as `PRODUCTION_BIBLE.md` and `TOOLKIT_GUIDE.md`.
2. **Real-Life Informational Shorts toolkit** docs (added 2026-12-03) — only the
   docs were present; the `reallife_video_kit` code they reference was not in
   this Drive folder. They are kept as `PRODUCTION_BIBLE.reallife.md`,
   `TOOLKIT_GUIDE.reallife.md`, and `templates/example_shotlist.json`.

## Path note

The guides use absolute paths from the original machine
(`/home/user/video_toolkit/` and `/home/user/reallife_video_kit/`).
Run commands from this folder or substitute its actual path. `config.py`
resolves `assets/` relative to itself, so the toolkit works from any location.

## Verification

All 43 files were downloaded and checked: Python compiles, JSON parses,
WAV/TTF/PNG/JPG/MP4 headers are valid. Total size ~34 MB.

## 16:9 long-form conversion (2026-12-08)

The toolkit was converted from 9:16 Shorts to 16:9 long-form video:

- Defaults are now 1920x1080 / 30fps; pacing allows scenes up to 600s.
- New landscape caption presets (`landscape_yellow`, `landscape_clean`,
  `landscape_caps`); lower-third placement replaces dead-center Shorts text.
- New `title_card` scene and `lower_third` / `chapter_banner` overlays.
- Long video clips use a streaming ffmpeg decoder (bounded RAM).
- BGM loops are crossfaded to avoid clicks on long videos.
- `.github/workflows/render-longform.yml` renders frame ranges in parallel
  GitHub Actions jobs and stitches them with one mastered audio track.
- `templates/longform_example.json` is a small renderable CI smoke test;
  `templates/example_project.json` shows every scene type.
- `demo/demo_project.json` was converted to 16:9 (durations lengthened,
  cutouts scaled). The bundled `demo/toolkit_showcase_demo.mp4` remains the
  original 9:16 showcase and is only used as sample footage.
