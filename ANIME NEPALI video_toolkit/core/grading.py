"""
Color Grading & Animated Atmospheric VFX Overlays observed across the 8 Anime Anxiety Shorts:
- Grades: anime_punch, manga_crisp_bw, crimson_fury (Vid 1), toxic_purple (Vid 7/8),
          golden_aura (Vid 1 climax), dark_cinematic, duotone_impact (Vid 3 53s)
- VFX: vignette, floating_embers, fire_bottom (Vid 3), lightning_arcs (Vid 1), blood_drip (Vid 5), aura_ring (Vid 3)
"""
import math
import numpy as np
import cv2


def apply_color_grade(frame_bgr: np.ndarray, grade: str = "none") -> np.ndarray:
    if not grade or grade == "none":
        return frame_bgr

    f = frame_bgr.astype(np.float32)

    if grade == "anime_punch":
        # Richer contrast + punchier saturation (like Vid 5/6/8 anime cuts)
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.24, 0, 255)
        hsv[:, :, 2] = np.clip((hsv[:, :, 2] - 128.0) * 1.12 + 131.0, 0, 255)
        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

    elif grade == "manga_crisp_bw":
        # Ultra-clean high-contrast ink manga look
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        gray = np.clip((gray - 128.0) * 1.32 + 132.0, 0, 255).astype(np.uint8)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    elif grade == "crimson_fury":
        # Vid 1 King intro: intense crimson shadows & blazing red highlights
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
        out = np.zeros_like(f)
        out[:, :, 2] = np.clip((gray ** 0.72) * 255.0 * 1.18, 0, 255)   # Red dominant
        out[:, :, 1] = np.clip((gray ** 1.65) * 175.0, 0, 255)
        out[:, :, 0] = np.clip((gray ** 1.85) * 145.0, 0, 255)
        # Blend 75% crimson grade + 25% original for face detail
        return np.clip(out * 0.78 + f * 0.22, 0, 255).astype(np.uint8)

    elif grade == "toxic_purple":
        # Vid 7 Hisoka / Vid 8 Gojo: cursed violet/magenta mood
        out = np.zeros_like(f)
        out[:, :, 0] = np.clip(f[:, :, 0] * 1.28 + 26.0, 0, 255)  # Blue
        out[:, :, 1] = np.clip(f[:, :, 1] * 0.72, 0, 255)         # Green suppressed
        out[:, :, 2] = np.clip(f[:, :, 2] * 1.18 + 22.0, 0, 255)  # Red -> magenta/violet
        return out.astype(np.uint8)

    elif grade == "golden_aura":
        # Vid 1 climax King: blazing golden super-aura bloom (fast half-res GPU-style bloom!)
        h, w = frame_bgr.shape[:2]
        sm = cv2.resize(frame_bgr, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        gl_sm = cv2.GaussianBlur(sm, (0, 0), 9.0)
        glow = cv2.resize(gl_sm, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)
        out = f * 0.85 + glow * 0.35
        out[:, :, 2] = np.clip(out[:, :, 2] * 1.22 + 24.0, 0, 255)
        out[:, :, 1] = np.clip(out[:, :, 1] * 1.12 + 16.0, 0, 255)
        out[:, :, 0] = np.clip(out[:, :, 0] * 0.65, 0, 255)
        return out.astype(np.uint8)

    elif grade == "dark_cinematic":
        # Moody anime thriller grade with deep shadows & crisp mids
        out = (f - 128.0) * 1.18 + 114.0
        out[:, :, 0] = out[:, :, 0] * 1.06
        out[:, :, 2] = out[:, :, 2] * 0.96
        return np.clip(out, 0, 255).astype(np.uint8)

    elif grade == "duotone_impact":
        # Vid 3 53s Mahito: punchy cyan/crimson comic impact frame!
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
        out = np.zeros_like(f)
        # Dark areas -> vivid crimson, bright areas -> electric cyan
        out[:, :, 0] = np.clip(gray * 255.0 * 1.15 + (1 - gray) * 35, 0, 255)
        out[:, :, 1] = np.clip(gray * 245.0, 0, 255)
        out[:, :, 2] = np.clip((1.0 - gray) * 240.0 + gray * 40, 0, 255)
        return out.astype(np.uint8)

    return frame_bgr


_VIG_CACHE = {}


def apply_vignette(frame_bgr: np.ndarray, strength: float = 0.42) -> np.ndarray:
    h, w = frame_bgr.shape[:2]
    key = (w, h, round(strength, 2))
    if key not in _VIG_CACHE:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xx - w * 0.5) / (w * 0.5)
        ny = (yy - h * 0.5) / (h * 0.5)
        r2 = nx * nx + ny * ny
        mask = np.clip(1.0 - strength * (r2 ** 1.25) * 0.55, 0.25, 1.0)
        _VIG_CACHE[key] = mask[:, :, None].astype(np.float32)
    mask = _VIG_CACHE[key]
    return np.clip(frame_bgr.astype(np.float32) * mask, 0, 255).astype(np.uint8)


def apply_vfx_layer(frame_bgr: np.ndarray, vfx_name: str, t: float, color_rgb=(255, 200, 60)) -> np.ndarray:
    """Renders procedural animated VFX layers directly onto frame_bgr."""
    h, w = frame_bgr.shape[:2]
    col_bgr = (int(color_rgb[2]), int(color_rgb[1]), int(color_rgb[0]))

    if vfx_name == "vignette":
        return apply_vignette(frame_bgr, 0.42)

    elif vfx_name == "floating_embers":
        # Glowing upward-drifting sparks/aura embers (Vid 1 / Vid 3 / Vid 7)
        layer = np.zeros_like(frame_bgr)
        rng = np.random.default_rng(101)
        n = 42
        base_x = rng.uniform(0, w, n)
        base_y = rng.uniform(0, h, n)
        speeds = rng.uniform(160, 420, n)
        radii = rng.uniform(3, 9, n)
        phases = rng.uniform(0, 2 * math.pi, n)
        for i in range(n):
            px = int((base_x[i] + math.sin(t * 2.2 + phases[i]) * 45) % w)
            py = int((base_y[i] - t * speeds[i]) % h)
            r = max(2, int(radii[i] * (0.7 + 0.4 * math.sin(t * 6.0 + phases[i]))))
            cv2.circle(layer, (px, py), r, col_bgr, -1, cv2.LINE_AA)
            cv2.circle(layer, (px, py), max(1, r // 2), (255, 255, 255), -1, cv2.LINE_AA)
        sm = cv2.resize(layer, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        gl = cv2.resize(cv2.GaussianBlur(sm, (11, 11), 3.8), (w, h), interpolation=cv2.INTER_LINEAR)
        return np.clip(frame_bgr.astype(np.int32) + gl.astype(np.int32) + layer.astype(np.int32), 0, 255).astype(np.uint8)

    elif vfx_name == "aura_ring":
        # Vid 3 Toji fiery pulsating energy halo ring centered behind character
        layer = np.zeros_like(frame_bgr)
        cx, cy = w // 2, int(h * 0.46)
        base_r = int(w * 0.36)
        pts = []
        n_pts = 72
        for i in range(n_pts):
            ang = 2.0 * math.pi * i / n_pts
            wobble = (
                22 * math.sin(ang * 7 + t * 8.0)
                + 14 * math.cos(ang * 13 - t * 11.0)
                + 8 * math.sin(t * 6.0)
            )
            rr = base_r + wobble
            pts.append([int(cx + rr * math.cos(ang)), int(cy + rr * math.sin(ang))])
        pts_arr = np.array([pts], dtype=np.int32)
        cv2.polylines(layer, pts_arr, True, col_bgr, 16, cv2.LINE_AA)
        cv2.polylines(layer, pts_arr, True, (255, 240, 220), 5, cv2.LINE_AA)
        sm = cv2.resize(layer, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        glow = cv2.resize(cv2.GaussianBlur(sm, (23, 23), 9.0), (w, h), interpolation=cv2.INTER_LINEAR)
        return np.clip(frame_bgr.astype(np.int32) + glow.astype(np.int32) + (layer.astype(np.int32) // 2), 0, 255).astype(np.uint8)

    elif vfx_name == "lightning_arcs":
        # Vid 1 King golden lightning arcs crackling across frame
        layer = np.zeros_like(frame_bgr)
        seed = int(t * 15) + 7  # Flickers crisply at 15Hz like hand-drawn anime lightning!
        rng = np.random.default_rng(seed)
        for _ in range(4):
            x = int(rng.uniform(w * 0.1, w * 0.9))
            y = int(rng.uniform(h * 0.05, h * 0.25))
            pts = [(x, y)]
            for step in range(9):
                x = int(np.clip(x + rng.uniform(-110, 110), 20, w - 20))
                y = int(y + rng.uniform(80, 190))
                pts.append((x, y))
                if y > h:
                    break
            arr = np.array([pts], dtype=np.int32)
            cv2.polylines(layer, arr, False, col_bgr, 10, cv2.LINE_AA)
            cv2.polylines(layer, arr, False, (255, 255, 245), 3, cv2.LINE_AA)
        sm = cv2.resize(layer, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        glow = cv2.resize(cv2.GaussianBlur(sm, (17, 17), 6.0), (w, h), interpolation=cv2.INTER_LINEAR)
        return np.clip(frame_bgr.astype(np.int32) + glow.astype(np.int32) + layer.astype(np.int32), 0, 255).astype(np.uint8)

    elif vfx_name == "fire_bottom":
        # Vid 3 Hanami/Jogo blazing bottom-edge fire glow
        layer = np.zeros((h // 4, w // 4, 3), dtype=np.float32)
        lh, lw = layer.shape[:2]
        yy, xx = np.mgrid[0:lh, 0:lw].astype(np.float32)
        ny = yy / lh  # 0 top -> 1 bottom
        nx = xx / lw
        flame = (
            np.sin(nx * 24.0 + t * 5.0) * 0.06
            + np.cos(nx * 41.0 - t * 9.0) * 0.04
            + np.sin((nx * 15.0 + ny * 8.0) - t * 11.0) * 0.05
        )
        h_mask = np.clip((ny - (0.64 + flame)) / 0.36, 0.0, 1.0) ** 1.4
        layer[:, :, 2] = np.clip(h_mask * 255.0 * 1.2, 0, 255)
        layer[:, :, 1] = np.clip((h_mask ** 1.8) * 210.0, 0, 255)
        layer[:, :, 0] = np.clip((h_mask ** 3.2) * 110.0, 0, 255)
        up = cv2.resize(layer.astype(np.uint8), (w, h), interpolation=cv2.INTER_LINEAR)
        return np.clip(frame_bgr.astype(np.int32) + up.astype(np.int32), 0, 255).astype(np.uint8)

    elif vfx_name == "blood_drip":
        # Vid 5 Shizuku intro glowing magenta/crimson vertical dripping streaks
        layer = np.zeros_like(frame_bgr)
        rng = np.random.default_rng(55)
        for i in range(11):
            bx = int((i + 0.5) * w / 11.0 + rng.uniform(-25, 25))
            speed = rng.uniform(110, 230)
            length = int(rng.uniform(220, 620) + (t * speed) % 520)
            thick = int(rng.uniform(12, 26))
            cv2.line(layer, (bx, 0), (bx, min(h, length)), col_bgr, thick, cv2.LINE_AA)
            cv2.circle(layer, (bx, min(h, length)), int(thick * 0.72), col_bgr, -1, cv2.LINE_AA)
            # Specular highlight strip
            cv2.line(layer, (bx - thick // 4, 0), (bx - thick // 4, min(h, max(10, length - 12))), (255, 220, 235), max(2, thick // 5), cv2.LINE_AA)
        alpha = (cv2.cvtColor(layer, cv2.COLOR_BGR2GRAY) > 5).astype(np.float32)[:, :, None] * 0.78
        return np.clip(frame_bgr.astype(np.float32) * (1.0 - alpha) + layer.astype(np.float32) * alpha, 0, 255).astype(np.uint8)

    return frame_bgr
