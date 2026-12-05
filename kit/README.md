# One Piece Scale Walk

A 1920×1080, 30 fps Remotion composition designed as one uninterrupted camera glide through a continuous size-comparison lineup. It uses transparent, non-generative cutout groups extracted from the user-provided reference MP4; the source MP4 itself is intentionally not stored in this public repository.

## Local preview

```bash
cd kit
npm ci
npm run studio -- --host 0.0.0.0 --port 3000 --no-open
```

Composition ID: `OnePieceScaleWalk`.

## Cutout preprocessing

The preprocessing script samples the supplied MP4 every two seconds, builds a temporal-median matte from the fixed comparison wall, and exports WebP cutout sprites plus the source-time manifest:

```bash
python -m venv .venv
.venv/bin/pip install opencv-python-headless numpy pillow
.venv/bin/python scripts/extract_cutouts.py /path/to/source.mp4 --output public/scale-walk
```

The checked-in `public/scale-walk` folder contains the derived sprites and timeline only, not the source MP4. The source soundtrack is not reused; the render job adds a quiet, original procedural ambient bed from `scripts/generate_ambience.py`.

## Fast GitHub render

The workflow `.github/workflows/renderrr.yml` renders 16 frame ranges in parallel and stitches them into one MP4 artifact:

```bash
gh workflow run renderrr.yml --ref <current-branch> -f scale=1
```

Choose `scale=0.5` for a quick half-resolution review render. The full 1.0 render is 1920×1080 at 30 fps and lasts 15:34.
