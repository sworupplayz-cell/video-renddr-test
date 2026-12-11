# Using 3D shots in the existing 16:9 toolkit

The 3D engine writes silent H.264 MP4s. The long-form toolkit already reads
arbitrary video in `anime_clip_punch` scenes, so 3D footage can be dropped in
as clips while the toolkit supplies voice, BGM, SFX, captions and grading.

```bash
# 1. Render 16:9 footage from this folder
cd claude-3d-animated-shorts/engine
XQ='&viewer=1&skit=1&lang=en&dur=3' node render.cjs out/clip16x9.mp4 640 360 24

# 2. Add an anime_clip_punch scene that points at it, e.g.
#    {"type": "anime_clip_punch", "duration": 3.0,
#     "video": "../demos/clip16x9-3d.mp4", "clip_start": 0.0, "speed": 1.0,
#     "zoom_start": 1.02, "zoom_end": 1.10, "grade": "anime_punch"}
#    See example-project.json for a complete one-scene project.

# 3. Render it with the toolkit (its venv needs the toolkit's own
#    requirements: numpy, opencv-python-headless, pillow, scipy)
cd "../../ANIME NEPALI video_toolkit"
PATH="/home/user/video-renddr-test/claude-3d-animated-shorts/.cache/bin:$PATH" \
  python render_video.py ../claude-3d-animated-shorts/integration/example-project.json \
  --out ../claude-3d-animated-shorts/demos/toolkit-16x9-3d.mp4 --draft --video-only --no-strict
```

Notes:

- `scripts/setup.sh` writes `ffmpeg` and a small `ffprobe` shim into
  `.cache/bin` when it runs; the toolkit checks for both before rendering.
  They are symlinks into `.venv` and `.cache/`, so re-run setup after a
  snapshot if they are missing. On a desktop with real FFmpeg, ignore this.
- Keep clips wider than 9:16 for the 16:9 toolkit. The 3D shots are authored
  for vertical framing: `640x360` frames center-crop the vertical camera,
  which is usable but crops the edges. For important 16:9 shots, set the
  camera in `engine/main.js` for landscape rather than relying on the crop.
- Toolkit renders are faster than 3D renders: 72 frames at 960x540 took
  about 1.7 s here, versus about 0.7 s per 3D frame. Render 3D at the
  smallest acceptable size, then let the toolkit upscale and grade.
- `speed` in the toolkit resamples the clip; `clip_start` offsets into it.
  With `zoom_start`/`zoom_end` the toolkit adds its own push-in on top of
  the 3D camera move, so keep the 3D move modest.

## The 60 s film as toolkit material

`&film=1` renders a 60-second office piece (`engine/replyall.js`). It is silent footage
plus burned-in word captions, so the toolkit can take it two ways:

- **As clips** — render chunks (`&t0=…&dur=…`) and drop them into `anime_clip_punch`
  scenes, letting the toolkit add voice, BGM and grading.
- **As a finished Short** — `film/build_audio.py --mux` adds the narration bed; upload
  the result straight to Shorts. See `film/README.md`.
