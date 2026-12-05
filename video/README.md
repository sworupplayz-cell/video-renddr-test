# Blackbeard theory video

A faceless 16:9 One Piece theory essay, rendered at 1920×1080 and 30 fps. The narration and 4:36 timeline are retained; the visual direction is a cinematic mystery cut built from sourced anime/manga images, full-frame clip reveals, slow camera pushes, parallax, warm serif title reveals, and letterboxed framing. Text fades away to let the imagery breathe instead of keeping the story inside evidence-card layouts.

## Deliverables

- `script.md`: narration, editorial notes, and manga chapter checkpoints.
- `public/voice/part-01.mp3` through `part-03.mp3`: selected narration takes (270.36 seconds total).
- `public/assets/images/`: sourced One Piece reference images and a transparent character cutout.
- `public/assets/clips/`: short clip excerpts and processed CC0 ocean B-roll used in the composition.
- `assets/CREDITS.md`: asset source links and license/clearance notes.
- `out/BlackbeardTheory-1080p30.mp4`: final upload-ready render (not committed).

## Render

The GitHub Actions workflow renders six frame ranges in parallel, stitches the silent picture, then mixes the narration with the quiet ambient bed and encodes an H.264 MP4 below the 100 MB Drive target.

For a local preview:

```bash
cd video
npm ci
npm run typecheck
npx remotion render src/index.ts BlackbeardTheory out/preview.mp4 --frames=0-900 --codec=h264 --crf=18
```

A compatible Chrome/Chromium executable is required for local Remotion renders. The checked-in workflow installs its render dependencies on GitHub Actions.

## Rights and credits

The ocean B-roll is derived from the Shotstack test-media repository, whose README declares its assets CC0. The One Piece stills and short anime/GIF excerpts are copyrighted material sourced from search-result pages and fan/editorial sites; their reuse rights are not confirmed by those pages. They are edited into a commentary/criticism context, but this project does not claim that fair use or any local exception is guaranteed. Review `assets/CREDITS.md` and obtain appropriate permission before public or monetized distribution where required.
