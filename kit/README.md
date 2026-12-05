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

The preprocessing script samples the supplied MP4 every ten seconds and exports transparent WebP lineup sprites plus a source-time manifest. Its preferred `u2netp` mode combines a pretrained foreground mask with a conservative color-key fallback for tiny figures. The ONNX weights are kept outside this public repository:

```bash
python -m venv .venv
.venv/bin/pip install opencv-python-headless numpy pillow onnxruntime
npm pack @planby-tech/rmbg-webgpu@0.2.1 --pack-destination /tmp
mkdir -p /tmp/u2netp-model
tar -xzf /tmp/planby-tech-rmbg-webgpu-0.2.1.tgz -C /tmp/u2netp-model
.venv/bin/python scripts/extract_cutouts.py /path/to/source.mp4 \\
  --matte u2netp \\
  --model-path /tmp/u2netp-model/package/models/u2netp.onnx \\
  --output public/scale-walk
```

Use `--matte color` only if model weights are unavailable; that fallback can leave more ruler fragments. The checked-in `public/scale-walk` folder contains derived sprites and the timeline only—not the original MP4 or model weights. The source soundtrack is not reused; the render job adds a quiet, original procedural ambient bed from `scripts/generate_ambience.py`.

## Fast GitHub render

The workflow `.github/workflows/renderrr.yml` renders 16 frame ranges in parallel and stitches them into one MP4 artifact:

```bash
gh workflow run renderrr.yml --ref <current-branch> -f scale=1
```

Choose `scale=0.5` for a quick half-resolution review render. The full 1.0 render is 1920×1080 at 30 fps and lasts 15:34.
