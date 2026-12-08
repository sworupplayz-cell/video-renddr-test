"""
All 7 Frame-Exact Transition Shaders matched from our 15-30fps forensic strips:
1. whip_slide_left / whip_slide_right / whip_slide_up (Vid 5 horizontal/vertical motion-blur whip!)
2. zoom_punch_blur (Vid 3 radial zoom-blur punch-in -> punch-out!)
3. swirl_vortex_spin (Vid 3 twisted chromatic vortex spin!)
4. lens_mirror_zoom (Vid 2 Motion-Tile mirrored edge zoom-warp!)
5. impact_flash_white / impact_flash_red (Vid 5/1 blinding flash + camera trauma shake!)
6. defocus_cross (Vid 1 fast Gaussian defocus zoom-dissolve!)
7. hard_beat_cut (Zero-overlap crisp beat cut with incoming micro-scale punch!)
"""
import math
import numpy as np
import cv2
from core.easing import clamp01, ease_in_expo, ease_out_expo, ease_in_out_expo, trauma_shake
from core.cutout import apply_directional_blur


_SWIRL_GRID_CACHE = {}


def _get_polar_grid(h: int, w: int):
    key = (h, w)
    if key not in _SWIRL_GRID_CACHE:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w * 0.5, h * 0.5
        dx = xx - cx
        dy = yy - cy
        r = np.sqrt(dx * dx + dy * dy)
        max_r = math.sqrt(cx * cx + cy * cy)
        theta = np.arctan2(dy, dx)
        _SWIRL_GRID_CACHE[key] = (cx, cy, r, max_r, theta)
    return _SWIRL_GRID_CACHE[key]


def radial_zoom_blur(frame: np.ndarray, strength: float, samples: int = 7) -> np.ndarray:
    """Fast vectorized multi-scale radial zoom blur around frame center (Vid 3 49s)."""
    if strength < 0.015:
        return frame
    h, w = frame.shape[:2]
    cx, cy = w * 0.5, h * 0.5
    acc = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(samples):
        s = 1.0 + strength * (i / float(samples - 1)) * 0.34
        M = np.float32([[s, 0, cx * (1.0 - s)], [0, s, cy * (1.0 - s)]])
        warped = cv2.warpAffine(frame, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        acc += warped.astype(np.float32)
    return np.clip(acc / float(samples), 0, 255).astype(np.uint8)


def swirl_chromatic_frame(frame: np.ndarray, twist_rad: float, zoom: float = 1.0, chroma_px: float = 0.0) -> np.ndarray:
    """Vid 3 32s chromatic swirl vortex transition shader."""
    h, w = frame.shape[:2]
    # Work at half-res during heavy blur vortex -> 4x faster and authentically smooth!
    sw, sh = w // 2, h // 2
    small = cv2.resize(frame, (sw, sh), interpolation=cv2.INTER_AREA)
    cx, cy, r, max_r, theta = _get_polar_grid(sh, sw)

    r_norm = r / (max_r + 1e-6)
    ang = theta + twist_rad * np.exp(-r_norm * 1.45)
    r_scaled = r / max(0.3, zoom)

    map_x = (cx + r_scaled * np.cos(ang)).astype(np.float32)
    map_y = (cy + r_scaled * np.sin(ang)).astype(np.float32)
    warped = cv2.remap(small, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    # RGB chromatic aberration split along swirl
    if chroma_px >= 1.5:
        c = int(round(chroma_px * 0.5))
        b, g, r_ch = cv2.split(warped)
        M_r = np.float32([[1, 0, c], [0, 1, -c // 2]])
        M_b = np.float32([[1, 0, -c], [0, 1, c // 2]])
        r_ch = cv2.warpAffine(r_ch, M_r, (sw, sh), borderMode=cv2.BORDER_REFLECT_101)
        b = cv2.warpAffine(b, M_b, (sw, sh), borderMode=cv2.BORDER_REFLECT_101)
        warped = cv2.merge([b, g, r_ch])

    # Subtle rotational blur softening
    blur_k = int(min(21, abs(twist_rad) * 4.5)) | 1
    if blur_k >= 3:
        warped = cv2.GaussianBlur(warped, (blur_k, blur_k), blur_k * 0.35)

    return cv2.resize(warped, (w, h), interpolation=cv2.INTER_LINEAR)


def render_transition(
    frame_a: np.ndarray,
    frame_b: np.ndarray,
    progress: float,
    transition_type: str = "whip_slide_left",
) -> np.ndarray:
    """
    Blends outgoing `frame_a` into incoming `frame_b` at normalized `progress` in [0.0, 1.0].
    """
    t = clamp01(progress)
    h, w = frame_a.shape[:2]

    # 1. Horizontal & Vertical Motion-Blur Whip Slides (Vid 5 `v5_t1` & `v5_t2`)
    if transition_type in ("whip_slide_left", "whip_slide_right", "whip_slide_up"):
        p = ease_in_out_expo(t)
        # Velocity bell curve peaks sharply at t=0.5 for authentic camera shutter blur!
        vel = math.sin(math.pi * t) ** 1.4
        blur_mag = vel * 72.0

        canvas = np.zeros_like(frame_a)
        if transition_type == "whip_slide_left":
            shift = int(round(p * w))
            # Outgoing shifts left: [0 .. w-shift] gets frame_a[:, shift:]
            if w - shift > 0:
                canvas[:, :w - shift] = frame_a[:, shift:]
            if shift > 0:
                canvas[:, w - shift:] = frame_b[:, :shift]
            if blur_mag >= 3.0:
                canvas = apply_directional_blur(canvas, blur_x=blur_mag)
            return canvas

        elif transition_type == "whip_slide_right":
            shift = int(round(p * w))
            if shift > 0:
                canvas[:, :shift] = frame_b[:, w - shift:]
            if w - shift > 0:
                canvas[:, shift:] = frame_a[:, :w - shift]
            if blur_mag >= 3.0:
                canvas = apply_directional_blur(canvas, blur_x=blur_mag)
            return canvas

        else:  # whip_slide_up
            shift = int(round(p * h))
            if h - shift > 0:
                canvas[:h - shift, :] = frame_a[shift:, :]
            if shift > 0:
                canvas[h - shift:, :] = frame_b[:shift, :]
            if blur_mag >= 3.0:
                canvas = apply_directional_blur(canvas, blur_y=blur_mag * 1.1)
            return canvas

    # 2. Radial Zoom-Blur Punch (Vid 3 `v3_t3` Toji -> Mahito!)
    elif transition_type == "zoom_punch_blur":
        cx, cy = w * 0.5, h * 0.5
        if t < 0.5:
            u = ease_in_expo(t * 2.0)
            s = 1.0 + u * 1.15
            M = np.float32([[s, 0, cx * (1.0 - s)], [0, s, cy * (1.0 - s)]])
            out = cv2.warpAffine(frame_a, M, (w, h), borderMode=cv2.BORDER_REFLECT_101)
            return radial_zoom_blur(out, strength=u * 1.15, samples=7)
        else:
            u = ease_out_expo((t - 0.5) * 2.0)
            s = 1.65 - u * 0.65
            M = np.float32([[s, 0, cx * (1.0 - s)], [0, s, cy * (1.0 - s)]])
            out = cv2.warpAffine(frame_b, M, (w, h), borderMode=cv2.BORDER_REFLECT_101)
            return radial_zoom_blur(out, strength=(1.0 - u) * 1.05, samples=7)

    # 3. Chromatic Swirl Vortex Spin (Vid 3 `v3_t2` Hanami/Toji vortex!)
    elif transition_type == "swirl_vortex_spin":
        if t < 0.5:
            u = ease_in_expo(t * 2.0)
            return swirl_chromatic_frame(frame_a, twist_rad=u * 4.4, zoom=1.0 + u * 0.45, chroma_px=u * 26.0)
        else:
            u = ease_out_expo((t - 0.5) * 2.0)
            return swirl_chromatic_frame(frame_b, twist_rad=-(1.0 - u) * 4.0, zoom=1.45 - u * 0.45, chroma_px=(1.0 - u) * 24.0)

    # 4. Motion-Tile Mirrored-Edge Lens Zoom Snap (Vid 2 `v2_impact_cut`!)
    elif transition_type == "lens_mirror_zoom":
        cx, cy = w * 0.5, h * 0.5
        if t < 0.48:
            u = ease_in_expo(t / 0.48)
            s = 1.0 + u * 1.45
            M = cv2.getRotationMatrix2D((cx, cy), u * 12.0, s)
            out = cv2.warpAffine(frame_a, M, (w, h), borderMode=cv2.BORDER_REFLECT_101)
            return radial_zoom_blur(out, strength=u * 0.7, samples=5)
        else:
            u = ease_out_expo((t - 0.48) / 0.52)
            # Zoom OUT from 0.58 with mirrored Motion Tile edges snapping up to 1.0!
            s = 0.58 + 0.42 * u
            M = cv2.getRotationMatrix2D((cx, cy), -(1.0 - u) * 10.0, s)
            out = cv2.warpAffine(frame_b, M, (w, h), borderMode=cv2.BORDER_REFLECT_101)
            return radial_zoom_blur(out, strength=(1.0 - u) * 0.65, samples=5)

    # 5. Impact Strobe Flash + Trauma Shake (Vid 5 40s / Vid 1 climax!)
    elif transition_type in ("impact_flash_white", "impact_flash_red"):
        flash_bgr = np.array([255, 255, 255], dtype=np.float32) if transition_type == "impact_flash_white" else np.array([28, 22, 245], dtype=np.float32)
        base = frame_a if t < 0.35 else frame_b
        # Sharp bell peak at t=0.35
        if t < 0.35:
            fa = (t / 0.35) ** 1.5
        else:
            fa = max(0.0, (1.0 - (t - 0.35) / 0.65) ** 1.8)
        sdx, sdy, sang = trauma_shake(max(0.0, t - 0.25) * 0.3, 0.25, 28.0)
        M = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), sang, 1.04)
        M[0, 2] += sdx
        M[1, 2] += sdy
        shaken = cv2.warpAffine(base, M, (w, h), borderMode=cv2.BORDER_REFLECT_101)
        return np.clip(shaken.astype(np.float32) * (1.0 - fa * 0.92) + flash_bgr * (fa * 0.92), 0, 255).astype(np.uint8)

    # 6. Fast Defocus Zoom Crossfade (Vid 1 3.4s King -> Child Emperor!)
    elif transition_type == "defocus_cross":
        cx, cy = w * 0.5, h * 0.5
        bell = math.sin(math.pi * t)
        k = int(bell * 46) | 1
        sa = 1.0 + t * 0.14
        sb = 1.14 - t * 0.14
        Ma = np.float32([[sa, 0, cx * (1.0 - sa)], [0, sa, cy * (1.0 - sa)]])
        Mb = np.float32([[sb, 0, cx * (1.0 - sb)], [0, sb, cy * (1.0 - sb)]])
        fa = cv2.warpAffine(frame_a, Ma, (w, h), borderMode=cv2.BORDER_REFLECT_101)
        fb = cv2.warpAffine(frame_b, Mb, (w, h), borderMode=cv2.BORDER_REFLECT_101)
        blended = cv2.addWeighted(fa, 1.0 - t, fb, t, 0)
        if k >= 3:
            blended = cv2.GaussianBlur(blended, (k, k), k * 0.38)
        return blended

    # 7. Hard Beat Cut with incoming micro-scale punch
    elif transition_type == "hard_beat_cut":
        if t < 0.05:
            return frame_a
        u = ease_out_expo((t - 0.05) / 0.95)
        s = 1.07 - 0.07 * u
        cx, cy = w * 0.5, h * 0.5
        M = np.float32([[s, 0, cx * (1.0 - s)], [0, s, cy * (1.0 - s)]])
        return cv2.warpAffine(frame_b, M, (w, h), borderMode=cv2.BORDER_REFLECT_101)

    return frame_b
