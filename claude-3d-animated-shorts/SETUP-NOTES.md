# Workspace install notes

Upstream: <https://github.com/thuann-vn/claude-3d-animated-shorts> at
`f5b4c4aebfc5eeb7acc51fac1f29bfef10389ff5` (MIT). This folder is a pinned
snapshot, not a Git clone, so nothing here is committed to the parent
repository. `../.claude/skills/claude-3d-animated-shorts` is a symlink to it,
so Claude Code can load `SKILL.md` as a skill.

## Install / repair (after a fresh checkout or snapshot)

```bash
cd claude-3d-animated-shorts
bash scripts/setup.sh        # or: npm --prefix engine run setup
```

`setup.sh` verifies the four non-bundled assets (Xbot rig, horse, Anton and
Inter fonts, pinned GitHub blobs), creates `.venv` with Pillow + FFmpeg,
installs the npm deps without running install scripts, and on Linux x86_64
without Chrome downloads Chromium 131 + SwiftShader + fonts into
`.cache/chromium`. Nothing is installed globally and no `sudo` is used.
The browser and FFmpeg are only used by the CLI renderer.

Requirements: Node 18+, Python 3 with venv, and either a desktop Chrome
(`CHROME=/path/to/chrome`) or Linux x86_64 for the bundled one.

## Local changes to upstream

- `engine/render.cjs`: finds a local/desktop/bundled browser and FFmpeg,
  sets a working fontconfig and library path, fails on a non-zero FFmpeg
  exit, and writes faststart MP4.
- `scripts/fetch-assets.sh`: creates directories, downloads via GitHub blob
  API, and only fetches the 28 Poly Haven scans with `--polyhaven` (the
  workspace has no access to Poly Haven).
- `engine/main.js`:
  - the office uses the bundled CC0 Kenney + KayKit furniture instead of the
    Poly Haven desk crop, keeping the four desk/monitor anchors the skit
    needs; `&polyhaven=1` asks for the original scans;
  - the mail window text follows `&lang=en` (the default demo renders "Reply
    all" in English);
  - focus distances are computed from the camera to the subject, so the
    mouse, the mail window and the reactions stay sharp instead of the
    monitor glass;
  - the final "oh no" move now orbits beside the monitor instead of passing
    through it, and the protagonist sinks and turns rather than clipping
    his desk.
- `engine/index.html` / `engine/viewer.html`: opening the folder root sends
  you to a live viewer sized to the window. The floating **Cast viewer**
  panel switches set, focus character, face and pose, and links to the
  rendered demo when it exists. The old LAN feedback form (it posted to a
  service that is not part of the repo) is gone.
- `.gitignore`: also ignores `.venv/`, `.cache/`, `engine/out/`,
  downloaded rigs/fonts and partial downloads.

## Use

```bash
cd claude-3d-animated-shorts

# Interactive preview (browser) on port 5310
npm --prefix engine run serve

# 10-second 360x640 office skit -> engine/out/reply-all.mp4
npm --prefix engine run demo

# Frames only: one JPEG per time (seconds) -> engine/out/still-<t>.jpg
cd engine && XQ='&viewer=1&skit=1&lang=en' node render.cjs out/s.mp4 360 640 12 0.5 3 5.3

# Silent MP4 from any set / story, size and frame rate
cd engine
node render.cjs out/rail.mp4 1080 1920 30                 # rail film, true 9:16
XQ='&set=home' node render.cjs out/home.mp4 720 1280 30    # living room
XQ='&chase=1&dur=10' node render.cjs out/chase.mp4 1080 1920 30

# 16:9 footage for the long-form toolkit
XQ='&viewer=1&skit=1&lang=en&dur=3' node render.cjs out/skit16x9.mp4 640 360 24
```

Rendering is CPU-only here (software WebGL). Measured on 2 vCPU: about
0.7 s per frame at 360x640/12 fps (10 s skit ≈ 2.8 min), about 1 s per
frame at 640x360/24 fps. A 1080x1920 render will take much longer; render
at 540x960 and upscale if time matters.

Everything is silent unless you add audio: `tools/tts.mjs` needs an
ElevenLabs key, and `tools/captions.py` builds word-by-word caption
overlays from a timing JSON. The toolkit's own voice/BGM/SFX path can be
used instead (see `integration/README.md`).

## Changing the content

There is no text-to-video step. Shots, camera moves and timing are code in
`engine/main.js` (`frame(t)` builds one still for a given time, `DUR` is the
length), `engine/world.js` builds the train and landscape, and
`engine/stickrig.js` builds and poses characters. The SKILL.md workflow is
still the sensible way to plan a story, but writing the animation is
programming, not prompting.

## Integration with `ANIME NEPALI video_toolkit`

See `integration/README.md`. The rendered MP4s are ordinary H.264 files, so
`anime_clip_punch` scenes in the 16:9 toolkit can use them directly. This
was verified: `demos/toolkit-16x9-3d.mp4` is a toolkit render of
`demos/clip16x9-3d.mp4`.

## The 60 s film (`&film=1`)

`engine/replyall.js` is a second, longer piece built on the same set: seven beats, one
office, the bundled cast plus Xbot as the boss. The narration lives in `film/`
(see `film/README.md`); `film/timeline.py` turns the voice clips into the word captions
the engine burns in, and `film/build_audio.py` mixes them into one bed.

```bash
npm --prefix engine run film                                     # full film, silent
cd engine && XQ='&viewer=1&film=1&t0=30&dur=10' node render.cjs out/part.mp4 360 640 12
python3 ../film/timeline.py && python3 ../film/build_audio.py --mux out/reply-all-film.mp4
```

GitHub renders it in parallel: `.github/workflows/render-3d-film.yml` at the repo root.
It renders each frame range on a fresh runner, concatenates the chunks and muxes the
voice bed. Frame cost here is the same as the skit (≈0.5–0.7 s per frame at 360×640);
a 60 s 12 fps film is ~720 frames, so six chunks of two minutes each, plus setup.
