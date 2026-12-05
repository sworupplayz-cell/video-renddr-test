# The Future Did Not Force Eren — It Exposed Him

An Attack on Titan fan-theory video package, revised into an image-led anime edit: 63 scene cuts, full-frame episode stills, manually varied crops/pans/zooms, and simple subtitle styling. No presenter or live-action host.

## Local checks and render

```bash
npm ci
npm run typecheck
npm run render
```

The composition is 1920×1080, 30 fps, about 3:57. Remotion uses H.264 (`crf=17`, slow preset), the four narration recordings in `public/audio/`, and a quiet original ambient bed. Full anime episode video files were not available from the web search, so the edit uses web-found still frames with short, varied motion crops rather than pretending they are moving footage.

A standalone CPU fallback renderer is also included. It reproduces the same shot plan and delivers the MP4 without needing Remotion's separately downloaded Chrome binary:

```bash
python -m pip install Pillow imageio-ffmpeg
python render_fallback.py
```

It writes `out/Eren-Theory-1080p-30fps.mp4` (H.264, CRF 17). Rendering takes a few minutes on a typical CPU.

## GitHub Actions render

Run **Render Eren Theory (1080p landscape)** from the Actions tab. Eight frame ranges render in parallel and are stitched into one MP4 artifact, retained for seven days. The completed artifact can then be uploaded to Drive.

## Editorial notes

- Full-series spoilers; the narration is an interpretation, not a claim of confirmed authorial intent.
- Visual language: restrained ink-and-paper textures, cold blue-gray fields, a vermilion accent, cutout silhouettes from behind, moving map lines, mirror shards, chapter cards, and timed captions.
- No direct reproduction of the linked videos' footage or graphic assets. This is an original edit using broad pacing and motion-graphic conventions.
- The narration is generated speech, selected from an audition. Give it a listen before publishing and re-record any lines that feel too polished or synthetic. Do not label it as a human recording.
