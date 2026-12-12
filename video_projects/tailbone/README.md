# Why Humans Have a Tailbone — 3D CGI short

A 38.9-second English explainer made from the supplied narration, with a stylized low-poly 3D primate, tree-climbing scene, evolutionary progression, and highlighted human coccyx. Phrase-level captions are burned into the video; `subtitles.srt` is also included as a sidecar.

## Deliverable settings

- 1920 × 1080, 16:9
- 30 fps, H.264 MP4
- 38.92 seconds (1,168 frames)
- English synthesized narration + quiet background bed
- Burned-in captions and matching SRT
- 8 independent video chunks concatenated before the narration/music is muxed

## Render locally

Python 3.11+ and a working FFmpeg executable are required. The helper uses the FFmpeg binary bundled by `imageio-ffmpeg`.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r video_projects/tailbone/requirements.txt
video_projects/tailbone/render_local.sh
```

The final file is written to `video_projects/tailbone/rendered/why-humans-have-a-tailbone.mp4`. Chunk count and parallel workers can be adjusted:

```bash
CHUNKS=8 WORKERS=4 video_projects/tailbone/render_local.sh
```

To render a single section/chunk manually, use half-open frame ranges:

```bash
.venv/bin/python video_projects/tailbone/render.py \
  --start-frame 0 --end-frame 146 --out chunk-000.mp4
```

## Render on GitHub Actions

The manual workflow `.github/workflows/render-tailbone.yml` uses a planning job, a parallel matrix of frame-range jobs, and a final chunk-stitch/audio-mux job. Run **Actions → Render Tailbone CGI Short → Run workflow**. The stitched MP4, SRT, and project sources are stored in the workflow artifact.

All meshes, camera projection, color, and subtitle timings are generated from this folder; no external 3D models or stock footage are required. Update `script.txt`, narration audio, `DURATION` in `render.py`, and the workflow planner together for a different episode.
