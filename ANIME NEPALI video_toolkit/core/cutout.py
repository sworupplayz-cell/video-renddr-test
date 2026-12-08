"""
Character PNG Cutout Engine:
- Loads RGBA cutouts or automatically removes uniform/solid backgrounds (flood-fill + soft matte)
- Adds Vid 5-style crisp white sticker border
- Adds Vid 3/Vid 7-style colored anime outer aura glow + soft drop shadow
- Fast affine transform + optional directional motion blur + alpha compositing onto BGR frame
"""
import math
import numpy as np
import cv2


def auto_remove_background(img_bgr: np.ndarray, tolerance: int = 32, remove_pure_holes: bool = True) -> np.ndarray:
    """
    Removes uniform edge-connected background (white, black, green-screen, or flat studio color)
    using multi-border flood-fill + optional tight-tolerance pure interior-hole removal (for gaps
    between arms/capes/legs) + smooth alpha feathering so character edges stay razor-clean.
    Returns BGRA uint8.
    """
    h, w = img_bgr.shape[:2]
    # Sample corner patches to estimate background color
    corners = np.concatenate([
        img_bgr[0:8, 0:8].reshape(-1, 3),
        img_bgr[0:8, w - 8:w].reshape(-1, 3),
        img_bgr[h - 8:h, 0:8].reshape(-1, 3),
        img_bgr[h - 8:h, w - 8:w].reshape(-1, 3),
    ], axis=0)
    bg_col = np.median(corners, axis=0).astype(np.float32)

    # Compute color distance from estimated bg color
    diff = np.linalg.norm(img_bgr.astype(np.float32) - bg_col[None, None, :], axis=2)
    # Border-connected mask via floodFill seeded along all 4 image edges
    cand = (diff < tolerance * 1.45).astype(np.uint8) * 255
    flood = cand.copy()
    mask = np.zeros((h + 2, w + 2), np.uint8)
    for x in range(0, w, 12):
        if flood[0, x] == 255:
            cv2.floodFill(flood, mask, (x, 0), 128)
        if flood[h - 1, x] == 255:
            cv2.floodFill(flood, mask, (x, h - 1), 128)
    for y in range(0, h, 12):
        if flood[y, 0] == 255:
            cv2.floodFill(flood, mask, (0, y), 128)
        if flood[y, w - 1] == 255:
            cv2.floodFill(flood, mask, (w - 1, y), 128)

    bg_mask = (flood == 128).astype(np.uint8) * 255

    # Remove enclosed pure-background holes (e.g. gap between arm & torso or torn cloak holes)
    # Tight distance (< 12) preserves shaded white clothes while cleanly punching out pure #FFFFFF cutouts!
    if remove_pure_holes:
        pure_bg = ((diff < 12.0) & (bg_mask == 0)).astype(np.uint8) * 255
        # Only keep pure holes with reasonable area (skip 1-2px eye specular highlights!)
        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(pure_bg, connectivity=8)
        for lbl in range(1, num_labels):
            area = stats[lbl, cv2.CC_STAT_AREA]
            if area >= 65:
                bg_mask[labels == lbl] = 255

    # Slightly expand bg_mask by 1px to kill white fringe halo on dark ink outlines
    bg_mask = cv2.dilate(bg_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    fg_alpha = 255 - bg_mask

    # Clean tiny noise specks & feather edge subtly for crisp anti-aliasing
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    fg_alpha = cv2.morphologyEx(fg_alpha, cv2.MORPH_OPEN, kernel)
    fg_alpha = cv2.GaussianBlur(fg_alpha, (3, 3), 0.8)

    bgra = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2BGRA)
    bgra[:, :, 3] = fg_alpha
    return bgra


def load_cutout(
    path: str,
    target_height: int = 1280,
    auto_remove_bg: bool = False,
    bg_tolerance: int = 34,
    sticker_border_px: int = 0,
    sticker_color=(255, 255, 255),
    aura_color=None,
    aura_radius: int = 36,
    aura_strength: float = 0.85,
    drop_shadow: bool = True,
    shadow_offset=(12, 18),
    shadow_blur: int = 24,
    shadow_alpha: float = 0.55,
) -> np.ndarray:
    """
    Loads an image as a stylized BGRA sticker/cutout with optional:
    - Automatic background removal
    - Crisp solid sticker outline (RGB tuple)
    - Colored anime aura outer glow (RGB tuple)
    - Soft dark drop shadow
    Returns padded BGRA uint8 ready for instant compositing.
    """
    raw = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if raw is None:
        raise FileNotFoundError(f"Cutout image not found: {path}")

    if raw.ndim == 2:
        bgra = cv2.cvtColor(raw, cv2.COLOR_GRAY2BGRA)
    elif raw.shape[2] == 3:
        if auto_remove_bg:
            bgra = auto_remove_background(raw, tolerance=bg_tolerance)
        else:
            bgra = cv2.cvtColor(raw, cv2.COLOR_BGR2BGRA)
    else:
        bgra = raw.copy()
        # Check if alpha is completely opaque (all 255) and auto_remove_bg requested
        if auto_remove_bg and np.min(bgra[:, :, 3]) > 250:
            bgra = auto_remove_background(bgra[:, :, :3], tolerance=bg_tolerance)

    # Crop tightly to non-transparent bounding box
    alpha = bgra[:, :, 3]
    ys, xs = np.where(alpha > 12)
    if len(xs) > 0 and len(ys) > 0:
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        bgra = bgra[y0:y1, x0:x1]

    # Resize cleanly preserving aspect ratio
    ih, iw = bgra.shape[:2]
    if target_height and ih > 0:
        scale = target_height / float(ih)
        nw = max(2, int(round(iw * scale)))
        nh = max(2, int(round(ih * scale)))
        interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LANCZOS4
        bgra = cv2.resize(bgra, (nw, nh), interpolation=interp)

    # Pad canvas to accommodate border, aura, and drop shadow without clipping
    pad = max(
        sticker_border_px + 8,
        (aura_radius * 2 + 12) if aura_color is not None else 0,
        (shadow_blur * 2 + max(abs(shadow_offset[0]), abs(shadow_offset[1])) + 8) if drop_shadow else 0,
        16,
    )
    ch, cw = bgra.shape[:2]
    out_h, out_w = ch + 2 * pad, cw + 2 * pad
    padded = np.zeros((out_h, out_w, 4), dtype=np.uint8)
    padded[pad:pad + ch, pad:pad + cw] = bgra

    base_a = padded[:, :, 3]
    canvas = np.zeros((out_h, out_w, 4), dtype=np.float32)

    def _over(dst: np.ndarray, src: np.ndarray) -> np.ndarray:
        sa = src[:, :, 3:4] / 255.0
        da = dst[:, :, 3:4] / 255.0
        out_a = sa + da * (1.0 - sa)
        safe_a = np.maximum(out_a, 1e-6)
        out_rgb = (src[:, :, :3] * sa + dst[:, :, :3] * da * (1.0 - sa)) / safe_a
        res = np.zeros_like(dst)
        res[:, :, :3] = out_rgb
        res[:, :, 3:4] = out_a * 255.0
        return res

    # Layer 1: Drop shadow
    if drop_shadow:
        sh_a = np.zeros_like(base_a)
        ox, oy = int(shadow_offset[0]), int(shadow_offset[1])
        M = np.float32([[1, 0, ox], [0, 1, oy]])
        sh_a = cv2.warpAffine(base_a, M, (out_w, out_h), borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        k = (shadow_blur * 2) | 1
        sh_a = cv2.GaussianBlur(sh_a, (k, k), shadow_blur * 0.65)
        sh_layer = np.zeros((out_h, out_w, 4), dtype=np.float32)
        sh_layer[:, :, 3] = sh_a.astype(np.float32) * shadow_alpha
        canvas = _over(canvas, sh_layer)

    # Layer 2: Colored outer energy aura glow
    if aura_color is not None:
        r_rgb = aura_color
        k1 = max(3, (aura_radius // 2) | 1)
        dil = cv2.dilate(base_a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k1, k1)))
        k2 = (aura_radius * 2) | 1
        glow_a = cv2.GaussianBlur(dil, (k2, k2), aura_radius * 0.72).astype(np.float32)
        glow_a = np.clip(glow_a * (1.35 * aura_strength), 0, 255)
        aura_layer = np.zeros((out_h, out_w, 4), dtype=np.float32)
        aura_layer[:, :, 0] = r_rgb[2]
        aura_layer[:, :, 1] = r_rgb[1]
        aura_layer[:, :, 2] = r_rgb[0]
        aura_layer[:, :, 3] = glow_a
        canvas = _over(canvas, aura_layer)

    # Layer 3: Crisp sticker outline (Vid 5 Shizuku thick white outline!)
    if sticker_border_px > 0:
        d = sticker_border_px * 2 + 1
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))
        dilated = cv2.dilate(base_a, kernel)
        dilated = cv2.GaussianBlur(dilated, (3, 3), 0.7)
        stroke_layer = np.zeros((out_h, out_w, 4), dtype=np.float32)
        stroke_layer[:, :, 0] = sticker_color[2]
        stroke_layer[:, :, 1] = sticker_color[1]
        stroke_layer[:, :, 2] = sticker_color[0]
        stroke_layer[:, :, 3] = dilated.astype(np.float32)
        canvas = _over(canvas, stroke_layer)

    # Layer 4: Original character cutout on top
    canvas = _over(canvas, padded.astype(np.float32))
    return np.clip(canvas, 0, 255).astype(np.uint8)


def apply_directional_blur(img: np.ndarray, blur_x: float = 0.0, blur_y: float = 0.0) -> np.ndarray:
    """Fast 1D directional motion blur (horizontal and/or vertical) supporting BGR or BGRA."""
    out = img
    kx = int(round(abs(blur_x)))
    ky = int(round(abs(blur_y)))
    if kx >= 3:
        kx = kx | 1
        kernel = np.zeros((1, kx), dtype=np.float32)
        kernel[0, :] = 1.0 / kx
        out = cv2.filter2D(out, -1, kernel, borderType=cv2.BORDER_CONSTANT)
    if ky >= 3:
        ky = ky | 1
        kernel = np.zeros((ky, 1), dtype=np.float32)
        kernel[:, 0] = 1.0 / ky
        out = cv2.filter2D(out, -1, kernel, borderType=cv2.BORDER_CONSTANT)
    return out


def composite_bgra(
    dst_bgr: np.ndarray,
    src_bgra: np.ndarray,
    cx: float,
    cy: float,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    angle_deg: float = 0.0,
    opacity: float = 1.0,
    blur_x: float = 0.0,
    blur_y: float = 0.0,
) -> np.ndarray:
    """
    Composites a BGRA sprite centered at (cx, cy) onto dst_bgr (in-place / returned)
    with full affine scale, rotation, opacity, and directional motion blur.
    """
    if opacity <= 0.005 or scale_x <= 0.01 or scale_y <= 0.01:
        return dst_bgr

    dh, dw = dst_bgr.shape[:2]
    sh, sw = src_bgra.shape[:2]

    # Compute affine matrix mapping src center (sw/2, sh/2) -> dst (cx, cy)
    rad = math.radians(angle_deg)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    a00 = cos_a * scale_x
    a01 = -sin_a * scale_y
    a10 = sin_a * scale_x
    a11 = cos_a * scale_y
    tx = cx - (a00 * sw * 0.5 + a01 * sh * 0.5)
    ty = cy - (a10 * sw * 0.5 + a11 * sh * 0.5)

    # Bounding box of transformed sprite inside destination frame to save huge CPU time!
    corners = np.array([[0, 0], [sw, 0], [sw, sh], [0, sh]], dtype=np.float32)
    tc_x = a00 * corners[:, 0] + a01 * corners[:, 1] + tx
    tc_y = a10 * corners[:, 0] + a11 * corners[:, 1] + ty
    pad_b = int(max(abs(blur_x), abs(blur_y))) + 4
    x0 = max(0, int(math.floor(tc_x.min())) - pad_b)
    y0 = max(0, int(math.floor(tc_y.min())) - pad_b)
    x1 = min(dw, int(math.ceil(tc_x.max())) + pad_b)
    y1 = min(dh, int(math.ceil(tc_y.max())) + pad_b)
    if x1 <= x0 or y1 <= y0:
        return dst_bgr

    rw, rh = x1 - x0, y1 - y0
    M = np.float32([[a00, a01, tx - x0], [a10, a11, ty - y0]])
    warped = cv2.warpAffine(
        src_bgra,
        M,
        (rw, rh),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0),
    )

    if abs(blur_x) >= 2.5 or abs(blur_y) >= 2.5:
        warped = apply_directional_blur(warped, blur_x=blur_x, blur_y=blur_y)

    alpha = (warped[:, :, 3:4].astype(np.float32) / 255.0) * float(opacity)
    roi = dst_bgr[y0:y1, x0:x1].astype(np.float32)
    blended = roi * (1.0 - alpha) + warped[:, :, :3].astype(np.float32) * alpha
    dst_bgr[y0:y1, x0:x1] = np.clip(blended, 0, 255).astype(np.uint8)
    return dst_bgr
