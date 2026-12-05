# Capture = Realism — Chess Video

A complete **16:9, 1920×1080, 30fps** Remotion production. We play White in a verified 54-move Petrov-style game, taking eleven Black pieces and ending with **54. Rh6#**. Every White capture makes both armies more realistic, from line art through pixel, low-poly, Staunton, wood, lacquer, marble, and a final Magnus Carlsen GOAT photo texture.

## Included

- `NARRATION_SCRIPT.md` — complete natural-sounding commentary, the verified game score, timing, and 13-level art direction.
- `kit/` — the Remotion project, including a board with smooth three-second moves, 11 capture upgrades, the selected conversational narration, original move/capture/upgrade/checkmate SFX, and the final photo texture.
- `.github/workflows/renderrr.yml` — eight-way GitHub Actions render and stitch pipeline for a final MP4.
- `scripts/make_sfx.py` — the deterministic Python source for the original synthesized WAV SFX.

## Render locally

```bash
cd kit
npm ci
npm run render
```

The full video is written to `kit/out/capture-to-goat-1080p.mp4`. The source is intentionally set to `1920 × 1080`, 30fps, 10,320 frames (**5:44**). A workstation with Chrome/Chromium available is required by Remotion.

For the first 30 seconds at half resolution:

```bash
npm run render:preview
```

## Render on GitHub Actions

The workflow is designed for the heavier final export, where the 10,320 frames are rendered in eight parallel chunks and then joined with continuous AAC audio:

1. Push this current branch.
2. In **Actions**, choose **Render Capture To GOAT (1080p 30fps)**.
3. Click **Run workflow** and leave `scale` at `1`.
4. Download the `CaptureToGOAT-1080p-30fps` artifact when the `stitch` job completes.

`scale=0.5` is useful for a fast review render. It is not the requested final resolution.

## Notes

- All move data is in `kit/src/game.ts`; it is a legal 1–0 checkmate with eleven White captures.
- All comments and narration were written specifically for this production in `kit/src/narration.ts` and are generated into the checked-in narration audio files.
- The final texture uses a Magnus Carlsen portrait returned from Total Chess: `https://totalchess.com/players/magnus-carlsen`. Confirm you have the rights you need before publishing or monetizing the final video.
