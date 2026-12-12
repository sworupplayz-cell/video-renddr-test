# Why Humans Have a Tailbone — vertical 3D CGI short

A 38.9-second portrait explainer built from the supplied narration. Unlike a slideshow or a sequence of still shots, every rendered frame advances an articulated character, a swaying tail, the environment, particles, and the camera. The video moves continuously from a tree-climbing primate, through an upright evolutionary transition, into a close-up of the human coccyx. Smoothly shaded 3D meshes are rendered in Three.js using headless Chromium/SwiftShader.

## Deliverable settings

- **1080 × 1920 portrait (9:16)**
- **30 fps**, H.264 MP4
- **38.92 seconds** (1,168 frames)
- English synthesized narration with quiet background music
- Burned-in phrase captions and a matching `subtitles.srt` sidecar
- Eight independently rendered frame chunks, stitched before audio is muxed

## Render locally

Node.js 22+, Python 3.11+, and the bundled FFmpeg dependency are used. Chromium and SwiftShader are provided by the npm dependency, so no system Blender install or external 3D asset downloads are needed.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r video_projects/tailbone/requirements.txt
npm ci --prefix video_projects/tailbone
video_projects/tailbone/render_local.sh
```

The final file is written to `video_projects/tailbone/rendered/why-humans-have-a-tailbone-vertical.mp4`. Chunk count and local parallel workers can be adjusted:

```bash
CHUNKS=8 WORKERS=2 video_projects/tailbone/render_local.sh
```

To render one chunk manually:

```bash
PYTHON="$PWD/.venv/bin/python" node video_projects/tailbone/render_3d.mjs \
  --start-frame 0 --end-frame 146 --out chunk-000.mp4
```

## Render on GitHub Actions

The manual workflow `.github/workflows/render-tailbone.yml` plans frame ranges, renders them as a parallel matrix, then stitches the chunks and muxes the master audio. Run **Actions → Render Tailbone CGI Short → Run workflow**. The final MP4, SRT, and project source are stored in the workflow artifact.

The animated meshes, rig motions, camera path, scene lighting, and caption timing are generated from this folder; no external 3D models or stock footage are required. Update `script.txt`, the voiceover, `DURATION` in `render_3d.mjs` and `scene.js`, `subtitles.srt`, and the workflow planner together for a different episode.
