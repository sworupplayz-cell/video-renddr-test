#!/usr/bin/env python3
"""Extract transparent character-group cutouts from the supplied comparison MP4.

The source video is kept out of Git. This one-shot preprocessing script samples it,
uses a temporal-median background plate to remove the fixed comparison wall, and
writes compact transparent WebP sprites plus a timeline manifest under public/scale-walk.
No generative image model is used.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

FPS = 30
START_SECONDS = 8
SAMPLE_SECONDS = 2


def read_frame(cap: cv2.VideoCapture, second: float) -> np.ndarray:
    cap.set(cv2.CAP_PROP_POS_MSEC, second * 1000)
    ok, bgr = cap.read()
    if not ok:
        raise RuntimeError(f"could not decode frame at {second:.2f}s")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def padded_box(mask: np.ndarray, pad: int = 7) -> tuple[int, int, int, int] | None:
    ys, xs = np.where(mask > 0)
    if len(xs) < 120:
        return None
    h, w = mask.shape
    x0, x1 = max(0, int(xs.min()) - pad), min(w, int(xs.max()) + pad + 1)
    y0, y1 = max(0, int(ys.min()) - pad), min(h, int(ys.max()) + pad + 1)
    if x1 - x0 < 24 or y1 - y0 < 24:
        return None
    return x0, y0, x1, y1


def extract(source: Path, output: Path) -> dict:
    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open source video: {source}")
    fps = cap.get(cv2.CAP_PROP_FPS) or FPS
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = frame_count / fps
    sample_times = np.arange(START_SECONDS, max(START_SECONDS + SAMPLE_SECONDS, duration - 1), SAMPLE_SECONDS)

    # A median plate suppresses transient character art, labels, and manga panels,
    # while retaining the fixed background/ruler pixels as the matte reference.
    plate_times = np.arange(START_SECONDS, duration - 1, SAMPLE_SECONDS * 2)
    plate_frames = np.stack([read_frame(cap, float(t)) for t in plate_times], axis=0)
    background = np.median(plate_frames, axis=0).astype(np.uint8)
    del plate_frames

    output.mkdir(parents=True, exist_ok=True)
    sprites = output / "sprites"
    sprites.mkdir(parents=True, exist_ok=True)
    timeline: list[dict] = []
    seen: dict[str, str] = {}

    for sec in sample_times:
        frame = read_frame(cap, float(sec))
        # Difference against the robust static wall plate. The soft alpha ramp keeps
        # anti-aliased edges while rejecting H.264 background noise.
        delta = np.max(np.abs(frame.astype(np.int16) - background.astype(np.int16)), axis=2)
        alpha = np.clip((delta.astype(np.float32) - 16.0) * 13.0, 0, 255).astype(np.uint8)
        alpha = cv2.medianBlur(alpha, 3)
        mask = (alpha > 32).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        box = padded_box(mask)
        if box is None:
            continue
        x0, y0, x1, y1 = box
        rgba = np.dstack((frame, alpha))[y0:y1, x0:x1]
        # Quantize only the alpha for stable deduplication; retain the source RGB.
        rgba[:, :, 3] = np.where(rgba[:, :, 3] < 24, 0, rgba[:, :, 3])
        digest = hashlib.sha1(rgba.tobytes()).hexdigest()[:12]
        if digest not in seen:
            name = f"group-{len(seen):04d}-{digest}.webp"
            Image.fromarray(rgba, "RGBA").save(sprites / name, "WEBP", lossless=False, quality=90, method=0, exact=True)
            seen[digest] = name
        with Image.open(sprites / seen[digest]) as image:
            width, height = image.size
        timeline.append({"time": round(float(sec), 3), "sprite": f"scale-walk/sprites/{seen[digest]}", "width": width, "height": height})

    cap.release()
    result = {
        "sourceDuration": round(duration, 3),
        "sourceFps": round(fps, 3),
        "sampleEverySeconds": SAMPLE_SECONDS,
        "startSeconds": START_SECONDS,
        "uniqueSprites": len(seen),
        "timeline": timeline,
    }
    (output / "timeline.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="local path to the supplied MP4")
    parser.add_argument("--output", type=Path, default=Path("kit/public/scale-walk"))
    args = parser.parse_args()
    result = extract(args.source, args.output)
    print(json.dumps({k: v for k, v in result.items() if k != "timeline"}, indent=2))
    print(f"Timeline entries: {len(result['timeline'])}")


if __name__ == "__main__":
    main()
