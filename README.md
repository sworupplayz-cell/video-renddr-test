# Chess, but Every Capture Upgrades My Graphics

A complete **16:9, 1920×1080, 30fps** Remotion production. It follows an original anonymous 54-move game created for this video — no named player or Grandmaster game is referenced. I play White, force eleven captures, and finish with **54. Rh6#**.

The board begins with only random black and white stick figures. Each White capture upgrades **both** sides: chunky pixels, fine pixels, flat silhouettes, beveled silhouettes, low-poly, shaded chess pieces, marble/ebony, gold/obsidian, crystal, real-life cutouts, shaded real-life cutouts, and a final photo-wrap stage.

## Included

- `NARRATION_SCRIPT.md` — revised, first-person fun commentary, verified anonymous game score, and the 13-stage graphics plan.
- `kit/` — Remotion video source. Moves are paced to narration beats rather than a fixed mechanical interval.
- `kit/public/audio/chesscom-*.mp3` — default Chess.com move, capture, and check effects used on their matching events.
- `kit/public/audio/narration-*.mp3` — the selected conversational narration, timed to finish just before the ending card.
- `scripts/make_sfx.py` — deterministic source for the original upgrade and checkmate effects.
- `.github/workflows/renderrr.yml` — parallel GitHub Actions renderer and final MP4 stitcher.

## Magnus photo upload in preview

At level 13, the default wrap is deliberately **gold**. In Remotion Studio preview, the `UPLOAD MAGNUS PHOTO` button is always available beside the board, so the photo can be selected before playback reaches the final level. Choosing a local image applies it as a texture inside every remaining real-life piece while preserving the soldier, horse, rook, bishop, queen, and king details on top.

The control is intentionally preview-only; a final render uses the supplied image once it has been made available as a render asset. This avoids silently using an unapproved portrait in an exported video.

## Render locally

```bash
cd kit
npm ci
npm run render
```

The full video is `1920 × 1080`, 30fps, 12,835 frames (**7:08**), and is written to `kit/out/capture-to-goat-1080p.mp4`. Chrome or Chromium is required by Remotion.

For a short half-resolution review export:

```bash
npm run render:preview
```

## Render on GitHub Actions

The workflow renders the 12,835 frames in eight parallel chunks, then joins them with continuous AAC audio:

1. Push the current branch.
2. Open **Actions** and choose **Render Capture To GOAT (1080p 30fps)**.
3. Run it with `scale=1`.
4. Download the `CaptureToGOAT-1080p-30fps` artifact after the stitch job succeeds.

`scale=0.5` is a review render only, not the final requested resolution.
