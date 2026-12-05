#!/usr/bin/env python3
"""Extract transparent lineup sprites from the supplied comparison MP4.

The preferred matte combines a pretrained U2NetP foreground mask with a
conservative source-specific color key for tiny figures. The optional color-only
mode remains available when ONNX Runtime/model weights are unavailable. Only
source-derived cutouts are exported; the source video and model weights are not.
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
SAMPLE_SECONDS = 10
AI_THRESHOLD = 95


def read_frame(cap: cv2.VideoCapture, second: float) -> np.ndarray:
    cap.set(cv2.CAP_PROP_POS_MSEC, second * 1000)
    ok, bgr = cap.read()
    if not ok:
        raise RuntimeError(f"could not decode frame at {second:.2f}s")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def padded_box(mask: np.ndarray, pad: int = 5) -> tuple[int, int, int, int] | None:
    ys, xs = np.where(mask > 0)
    if int(np.count_nonzero(mask)) < 500:
        return None
    height, width = mask.shape
    x0, x1 = max(0, int(xs.min()) - pad), min(width, int(xs.max()) + pad + 1)
    y0, y1 = max(0, int(ys.min()) - pad), min(height, int(ys.max()) + pad + 1)
    if x1 - x0 < 20 or y1 - y0 < 24:
        return None
    return x0, y0, x1, y1


def make_color_matte(frame: np.ndarray) -> np.ndarray:
    """Source-specific key, including selective suppression of gold ruler strokes."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    hue, saturation, value = cv2.split(hsv)
    y = np.indices(frame.shape[:2])[0]
    gold_wall = (hue >= 18) & (hue <= 28) & (saturation >= 145) & (value >= 95)
    neutral_floor = (y > 315) & (saturation < 35)
    mask = (~(gold_wall | neutral_floor)).astype(np.uint8)

    # Some ruler pixels are darker than the wall and survive the key. Restrict
    # morphology to warm residual pixels to avoid stripping character silhouettes.
    residual_gold = ((hue <= 35) & (saturation >= 90) & (value < 230) & (~gold_wall)).astype(np.uint8)
    horizontal = cv2.morphologyEx(residual_gold, cv2.MORPH_CLOSE, np.ones((1, 8), np.uint8))
    horizontal = cv2.morphologyEx(horizontal, cv2.MORPH_OPEN, np.ones((1, 30), np.uint8))
    vertical = cv2.morphologyEx(residual_gold, cv2.MORPH_CLOSE, np.ones((8, 1), np.uint8))
    vertical = cv2.morphologyEx(vertical, cv2.MORPH_OPEN, np.ones((45, 1), np.uint8))
    line_mask = cv2.dilate(((horizontal > 0) | (vertical > 0)).astype(np.uint8), np.ones((3, 3), np.uint8))
    mask[line_mask > 0] = 0

    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    clean = np.zeros_like(mask)
    for component in range(1, count):
        if stats[component, cv2.CC_STAT_AREA] >= 8:
            clean[labels == component] = 1
    return cv2.GaussianBlur(clean.astype(np.uint8) * 255, (3, 3), 0.7)


def u2netp_alpha(frame: np.ndarray, session: object) -> np.ndarray:
    """Run U2NetP inference and return its per-frame 8-bit foreground confidence."""
    height, width = frame.shape[:2]
    resized = Image.fromarray(frame, "RGB").resize((320, 320), Image.Resampling.LANCZOS)
    pixels = np.asarray(resized, dtype=np.float32) / 255.0
    mean = np.asarray([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.asarray([0.229, 0.224, 0.225], dtype=np.float32)
    tensor = ((pixels - mean) / std).transpose(2, 0, 1)[None, ...]
    input_name = session.get_inputs()[0].name
    prediction = session.run(None, {input_name: tensor})[0][:, 0, :, :]
    prediction = np.squeeze(prediction).astype(np.float32)
    lo, hi = float(prediction.min()), float(prediction.max())
    if hi <= lo:
        return np.zeros((height, width), dtype=np.uint8)
    prediction = (prediction - lo) / (hi - lo)
    mask = Image.fromarray(np.clip(prediction * 255, 0, 255).astype(np.uint8), "L")
    return np.asarray(mask.resize((width, height), Image.Resampling.LANCZOS), dtype=np.uint8)


def make_ai_matte(frame: np.ndarray, session: object) -> np.ndarray:
    """Keep coherent model foregrounds and use the color key for tiny low-salience art."""
    ai = u2netp_alpha(frame, session)
    binary = (ai >= AI_THRESHOLD).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(binary, 8)
    keep = np.zeros_like(binary)
    for component in range(1, count):
        x, y, width, height, area = stats[component]
        if area < 50:
            continue
        # Source-edge detections are usually clipped ruler/wall fragments, not
        # complete figures. Omitting them avoids turning a side panel into a sprite.
        if x <= 1 or x + width >= frame.shape[1] - 1:
            continue
        # Height names sit above the lineup. Retain only genuinely tall/large
        # foreground components in that band; discard short label-like strokes.
        if y < 205 and not (height > 65 and area > 1200):
            continue
        if height <= 8 and width >= 8:
            continue
        if width > 12 and height <= 3:
            continue
        keep[labels == component] = 1

    # Softly extend only one pixel around accepted components so low-res edges remain.
    support = cv2.dilate(keep, np.ones((3, 3), np.uint8)) > 0
    alpha = np.where(support, np.maximum(ai, 100), 0).astype(np.uint8)

    # U2NetP overlooks some tiny anime figures. Restore saturated source pixels in
    # the bottom lineup band only; the geometric band excludes most names/ruler text.
    key_alpha = make_color_matte(frame)
    saturation = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)[:, :, 1]
    y = np.indices(key_alpha.shape)[0]
    fallback = (key_alpha > 24) & (y >= 270) & (saturation >= 55)
    fallback[:, :10] = False
    fallback[:, -10:] = False
    alpha[fallback] = np.maximum(alpha[fallback], key_alpha[fallback])
    return cv2.GaussianBlur(alpha, (3, 3), 0.55)


def extract(source: Path, output: Path, matte: str, model_path: Path | None = None) -> dict:
    session = None
    if matte == "u2netp":
        if model_path is None or not model_path.is_file():
            raise FileNotFoundError("--model-path must point to the U2NetP ONNX model")
        try:
            import onnxruntime as ort
        except ImportError as exc:
            raise RuntimeError("install onnxruntime to use --matte u2netp") from exc
        session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])

    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open source video: {source}")
    fps = cap.get(cv2.CAP_PROP_FPS) or FPS
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = frame_count / fps
    sample_times = np.arange(START_SECONDS, max(START_SECONDS + SAMPLE_SECONDS, duration - 1), SAMPLE_SECONDS)

    output.mkdir(parents=True, exist_ok=True)
    sprites = output / "sprites"
    sprites.mkdir(parents=True, exist_ok=True)
    timeline: list[dict] = []
    seen: dict[str, str] = {}

    for sec in sample_times:
        # These sampled moments are poster-like panels/partial giant collages rather
        # than clean lineup cutouts. The sequence resumes with the clean elephant at 908s.
        if sec in {848, 858, 868, 878, 888, 898, 918, 928}:
            continue
        frame = read_frame(cap, float(sec))
        # The last regular giant-character groups are dense illustrations: the
        # general-purpose segmenter mistakes their details for the backdrop. The
        # source-specific wall key retains these groups more faithfully.
        if session is None or 808 <= sec < 848:
            alpha = make_color_matte(frame)
        else:
            alpha = make_ai_matte(frame, session)
        # Chopper is fixed as a reference ruler at the far left throughout the
        # source. Keep him with the first visible lineup only; later samples contain
        # new figures, so remove this repeated anchor to prevent obvious duplicates.
        if sec > 18:
            alpha[165:, :88] = 0
        box = padded_box((alpha > 24).astype(np.uint8))
        if box is None:
            continue
        x0, y0, x1, y1 = box
        rgba = np.dstack((frame, alpha))[y0:y1, x0:x1]
        digest = hashlib.sha1(rgba.tobytes()).hexdigest()[:12]
        if digest not in seen:
            name = f"group-{len(seen):04d}-{digest}.webp"
            Image.fromarray(rgba, "RGBA").save(sprites / name, "WEBP", lossless=True, method=4, exact=True)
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
        "matteMethod": "u2netp hybrid (color key 808-838s)" if matte == "u2netp" else "color",
        "uniqueSprites": len(seen),
        "timeline": timeline,
    }
    (output / "timeline.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="local path to the supplied MP4")
    parser.add_argument("--output", type=Path, default=Path("kit/public/scale-walk"))
    parser.add_argument("--matte", choices=("u2netp", "color"), default="u2netp")
    parser.add_argument("--model-path", type=Path, help="U2NetP ONNX model (not included in the repository)")
    args = parser.parse_args()
    result = extract(args.source, args.output, args.matte, args.model_path)
    print(json.dumps({k: v for k, v in result.items() if k != "timeline"}, indent=2))
    print(f"Timeline entries: {len(result['timeline'])}")


if __name__ == "__main__":
    main()
