"""
Signature Animated Graphic Overlays extracted from frame-by-frame analysis of all 8 Shorts:
1. hud_lockon_reticle (Vid 1 Darkshine counter-rotating circular scanner + LOCK ON label)
2. speech_bubble_highlighter (Vid 2 yellow translucent highlighter wiping left->right across manga text!)
3. popup_cutout / meme_slide_up (Vid 1 Okame mask / Vegeta meme / Vid 5 Nen hexagon rotating up!)
4. cta_arrow (Vid 8 bouncing bold red arrow pointing to bottom-left Shorts related video link!)
5. stat_badge (Clean bold callout badge / top banner!)
"""
import os
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from config import FONTS_DIR
from core.easing import clamp01, ease_out_expo, ease_out_back, ease_in_out_cubic
from core.cutout import load_cutout, composite_bgra


class OverlayRenderer:
    def __init__(self):
        self._cutout_cache = {}
        self._font_cache = {}

    def _get_font(self, size: int, bold: bool = True):
        key = (size, bold)
        if key not in self._font_cache:
            fpath = os.path.join(FONTS_DIR, "Montserrat-Black.ttf" if bold else "Montserrat-Bold.ttf")
            self._font_cache[key] = ImageFont.truetype(fpath, size)
        return self._font_cache[key]

    def _get_popup(self, ov: dict, base_dir: str) -> np.ndarray:
        img_path = ov["image"]
        if not os.path.isabs(img_path) and os.path.exists(os.path.join(base_dir, img_path)):
            img_path = os.path.join(base_dir, img_path)
        key = (
            img_path,
            int(ov.get("height", 620)),
            bool(ov.get("auto_remove_bg", False)),
            int(ov.get("sticker_border_px", 0)),
            tuple(ov["aura_color"]) if ov.get("aura_color") else None,
        )
        if key not in self._cutout_cache:
            self._cutout_cache[key] = load_cutout(
                img_path,
                target_height=key[1],
                auto_remove_bg=key[2],
                sticker_border_px=key[3],
                aura_color=key[4],
                drop_shadow=bool(ov.get("drop_shadow", True)),
            )
        return self._cutout_cache[key]

    def render_hud_lockon(self, frame: np.ndarray, ov: dict, local_t: float) -> np.ndarray:
        """Vid 1 Darkshine counter-rotating segmented glowing HUD reticle + LOCK ON tag."""
        h, w = frame.shape[:2]
        start_t = float(ov.get("start", 0.0))
        end_t = float(ov.get("end", 999.0))
        if local_t < start_t or local_t > end_t:
            return frame

        dt = local_t - start_t
        enter = ease_out_back(clamp01(dt / 0.28), overshoot=1.2)
        # Optional smooth drift between target points (e.g. chest -> biceps -> abs!)
        points = ov.get("targets", [[0.50, 0.42], [0.46, 0.56]])
        if len(points) >= 2:
            seg_t = clamp01(dt / max(0.5, float(ov.get("scan_duration", 2.0))))
            u = ease_in_out_cubic(seg_t)
            tx = points[0][0] + (points[1][0] - points[0][0]) * u
            ty = points[0][1] + (points[1][1] - points[0][1]) * u
        else:
            tx, ty = points[0][0], points[0][1]

        cx = int(tx * w + math.sin(dt * 3.5) * 8)
        cy = int(ty * h + math.cos(dt * 2.8) * 8)
        r_outer = int(float(ov.get("radius", 240)) * enter)
        r_inner = int(r_outer * 0.72)

        col_rgb = ov.get("color", [255, 255, 255])
        col_bgr = (int(col_rgb[2]), int(col_rgb[1]), int(col_rgb[0]))

        layer = np.zeros_like(frame)
        shadow_mask = np.zeros((h, w), dtype=np.uint8)
        # Outer counter-rotating thick segmented arcs
        ang1 = dt * 65.0
        for base_a in (0, 120, 240):
            cv2.ellipse(shadow_mask, (cx, cy), (r_outer, r_outer), 0, ang1 + base_a, ang1 + base_a + 78, 255, 22, cv2.LINE_AA)
            cv2.ellipse(layer, (cx, cy), (r_outer, r_outer), 0, ang1 + base_a, ang1 + base_a + 78, col_bgr, 14, cv2.LINE_AA)
        # Inner opposite-rotating thin dashed ring
        ang2 = -dt * 95.0
        for base_a in (0, 90, 180, 270):
            cv2.ellipse(shadow_mask, (cx, cy), (r_inner, r_inner), 0, ang2 + base_a, ang2 + base_a + 52, 220, 11, cv2.LINE_AA)
            cv2.ellipse(layer, (cx, cy), (r_inner, r_inner), 0, ang2 + base_a, ang2 + base_a + 52, col_bgr, 5, cv2.LINE_AA)
        # Crosshair ticks
        tick_r0, tick_r1 = r_outer + 12, r_outer + 34
        for a_deg in (0, 90, 180, 270):
            rad = math.radians(a_deg + ang1 * 0.25)
            p0 = (int(cx + tick_r0 * math.cos(rad)), int(cy + tick_r0 * math.sin(rad)))
            p1 = (int(cx + tick_r1 * math.cos(rad)), int(cy + tick_r1 * math.sin(rad)))
            cv2.line(shadow_mask, p0, p1, 220, 10, cv2.LINE_AA)
            cv2.line(layer, p0, p1, col_bgr, 4, cv2.LINE_AA)

        # Label "LOCK ON" with crisp dark outline
        label = str(ov.get("label", "LOCK ON"))
        if label:
            lpos = (cx + int(r_outer * 0.45), cy + int(r_outer * 0.85))
            cv2.putText(shadow_mask, label, lpos, cv2.FONT_HERSHEY_SIMPLEX, 0.95, 255, 8, cv2.LINE_AA)
            cv2.putText(layer, label, lpos, cv2.FONT_HERSHEY_SIMPLEX, 0.95, col_bgr, 3, cv2.LINE_AA)

        # Apply subtle dark backing behind reticle so it pops even on blazing golden/white manga!
        sh_small = cv2.resize(shadow_mask, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        sh_blur = cv2.GaussianBlur(sh_small, (11, 11), 4.0)
        sh_full = cv2.resize(sh_blur, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
        base = frame.astype(np.float32) * (1.0 - sh_full[:, :, None] * 0.55)

        # Fast half-res bloom glow
        ly_small = cv2.resize(layer, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        gl_small = cv2.GaussianBlur(ly_small, (11, 11), 3.5)
        glow = cv2.resize(gl_small, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)
        return np.clip(base + layer.astype(np.float32) + glow * 0.5, 0, 255).astype(np.uint8)

    def render_highlighter(self, frame: np.ndarray, ov: dict, local_t: float) -> np.ndarray:
        """Vid 2 yellow translucent highlighter wiping left->right across a manga speech bubble!"""
        h, w = frame.shape[:2]
        start_t = float(ov.get("start", 0.0))
        end_t = float(ov.get("end", 999.0))
        if local_t < start_t or local_t > end_t:
            return frame

        wipe_dur = float(ov.get("wipe_duration", 0.35))
        prog = ease_out_expo(clamp01((local_t - start_t) / max(0.05, wipe_dur)))
        # Box specified in normalized coords [x, y, bw, bh]
        bx, by, bw, bh = ov.get("box", [0.25, 0.25, 0.50, 0.14])
        x0 = int(bx * w)
        y0 = int(by * h)
        x1 = int((bx + bw * prog) * w)
        y1 = int((by + bh) * h)
        x0, x1 = max(0, x0), min(w, x1)
        y0, y1 = max(0, y0), min(h, y1)
        if x1 <= x0 or y1 <= y0:
            return frame

        col_rgb = ov.get("color", [255, 232, 20])
        col_bgr = np.array([col_rgb[2], col_rgb[1], col_rgb[0]], dtype=np.float32)
        roi = frame[y0:y1, x0:x1].astype(np.float32)
        # Multiply-style highlighter blend keeps black manga ink razor sharp!
        mult = (roi / 255.0) * (col_bgr[None, None, :] / 255.0) * 255.0
        alpha = float(ov.get("opacity", 0.85))
        frame[y0:y1, x0:x1] = np.clip(roi * (1.0 - alpha) + mult * alpha, 0, 255).astype(np.uint8)
        return frame

    def render_popup_cutout(self, frame: np.ndarray, ov: dict, local_t: float, base_dir: str) -> np.ndarray:
        """
        Vid 1 Okame mask / Vegeta meme slide-up / Vid 5 Nen diagram spin-pop.
        Supports animations: slide_up, slide_left, slide_right, pop_scale, spin_pop.
        """
        h, w = frame.shape[:2]
        start_t = float(ov.get("start", 0.0))
        end_t = float(ov.get("end", 999.0))
        if local_t < start_t or local_t > end_t:
            return frame

        sprite = self._get_popup(ov, base_dir)
        dt = local_t - start_t
        enter_dur = float(ov.get("enter_duration", 0.28))
        anim = ov.get("animation", "slide_up")
        tx = float(ov.get("x", 0.50)) * w
        ty = float(ov.get("y", 0.78)) * h
        base_scale = float(ov.get("scale", 1.0))

        u = clamp01(dt / max(0.05, enter_dur))
        cx, cy = tx, ty
        sc = base_scale
        ang = float(ov.get("angle", 0.0))
        bx = by = 0.0

        if anim == "slide_up":
            e = ease_out_expo(u)
            cy = (h + sprite.shape[0] * 0.45) * (1.0 - e) + ty * e
            by = (1.0 - e) * 32.0
        elif anim == "slide_left":
            e = ease_out_expo(u)
            cx = (w + sprite.shape[1] * 0.45) * (1.0 - e) + tx * e
            bx = (1.0 - e) * 34.0
        elif anim == "slide_right":
            e = ease_out_expo(u)
            cx = (-sprite.shape[1] * 0.45) * (1.0 - e) + tx * e
            bx = (1.0 - e) * 34.0
        elif anim == "pop_scale":
            sc = base_scale * max(0.05, ease_out_back(u, overshoot=1.6))
        elif anim == "spin_pop":
            e = ease_out_back(u, overshoot=1.3)
            sc = base_scale * max(0.05, e)
            ang += (1.0 - ease_out_expo(u)) * -38.0

        # Subtle floating life after entrance
        if ov.get("float", True):
            cy += math.sin(dt * 3.2) * 8.0
            ang += math.sin(dt * 2.1) * 1.4

        return composite_bgra(frame, sprite, cx, cy, sc, sc, ang, opacity=1.0, blur_x=bx, blur_y=by)

    def render_cta_arrow(self, frame: np.ndarray, ov: dict, local_t: float) -> np.ndarray:
        """Vid 8 bouncing bold red-orange CTA arrow pointing to bottom-left Shorts link."""
        h, w = frame.shape[:2]
        start_t = float(ov.get("start", 0.0))
        end_t = float(ov.get("end", 999.0))
        if local_t < start_t or local_t > end_t:
            return frame

        dt = local_t - start_t
        enter = ease_out_back(clamp01(dt / 0.25), overshoot=1.4)
        bounce = math.sin(dt * 8.0) * 26.0
        cx = int(float(ov.get("x", 0.14)) * w)
        cy = int(float(ov.get("y", 0.78)) * h + bounce)
        size = int(float(ov.get("size", 210)) * enter)
        if size < 15:
            return frame

        col_rgb = ov.get("color", [235, 68, 36])
        col_bgr = (int(col_rgb[2]), int(col_rgb[1]), int(col_rgb[0]))
        shaft_w = max(8, int(size * 0.20))
        head_w = max(16, int(size * 0.44))
        top_y = cy - size // 2
        mid_y = cy + int(size * 0.14)
        bot_y = cy + size // 2

        pts = np.array([
            [cx - shaft_w // 2, top_y],
            [cx + shaft_w // 2, top_y],
            [cx + shaft_w // 2, mid_y],
            [cx + head_w, mid_y],
            [cx, bot_y],
            [cx - head_w, mid_y],
            [cx - shaft_w // 2, mid_y],
        ], dtype=np.int32)

        # Crisp dark outline + vivid red fill
        cv2.fillPoly(frame, [pts], col_bgr, cv2.LINE_AA)
        cv2.polylines(frame, [pts], True, (15, 10, 10), 6, cv2.LINE_AA)
        return frame

    def render_stat_badge(self, frame: np.ndarray, ov: dict, local_t: float) -> np.ndarray:
        """Crisp floating stat/title callout pill (e.g. 'CHAPTER 96', '1.5 SECONDS', 'POWER: 9999+')."""
        h, w = frame.shape[:2]
        start_t = float(ov.get("start", 0.0))
        end_t = float(ov.get("end", 999.0))
        if local_t < start_t or local_t > end_t:
            return frame

        text = str(ov.get("text", "")).upper()
        if not text:
            return frame
        dt = local_t - start_t
        sc = max(0.05, ease_out_back(clamp01(dt / 0.22), overshoot=1.5))

        font = self._get_font(int(ov.get("font_size", 54)), bold=True)
        # Measure text on tiny PIL canvas
        dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        d = ImageDraw.Draw(dummy)
        bbox = d.textbbox((0, 0), text, font=font, stroke_width=5)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        pad_x, pad_y = 36, 20
        bw, bh = tw + 2 * pad_x, th + 2 * pad_y

        pill = Image.new("RGBA", (bw + 20, bh + 20), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        bg_col = tuple(ov.get("bg_color", [18, 18, 22, 220]))
        border_col = tuple(ov.get("border_color", [252, 227, 3, 255]))
        txt_col = tuple(ov.get("text_color", [255, 255, 255, 255]))
        pd.rounded_rectangle([10, 10, bw + 10, bh + 10], radius=18, fill=bg_col, outline=border_col, width=5)
        pd.text((10 + pad_x - bbox[0], 10 + pad_y - bbox[1]), text, font=font, fill=txt_col, stroke_width=4, stroke_fill=(0, 0, 0, 255))

        arr = np.array(pill)
        bgra = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGRA)
        cx = float(ov.get("x", 0.50)) * w
        cy = float(ov.get("y", 0.16)) * h
        return composite_bgra(frame, bgra, cx, cy, sc, sc, 0.0, 1.0)

    def render_lower_third(self, frame: np.ndarray, ov: dict, local_t: float, banner: bool = False) -> np.ndarray:
        """
        Broadcast-style lower third (name/role) or chapter banner for long-form 16:9.
        Params: name/title/text, role/subtitle, start, end, x, y, accent_color.
        """
        h, w = frame.shape[:2]
        start_t = float(ov.get("start", 0.0))
        end_t = float(ov.get("end", 999.0))
        if local_t < start_t or local_t > end_t:
            return frame

        dt = local_t - start_t
        enter = ease_out_expo(clamp01(dt / 0.35))
        exit_u = clamp01((end_t - local_t) / 0.30) if end_t < 900 else 1.0
        alpha = min(clamp01(enter * 1.4), exit_u)
        if alpha <= 0.01:
            return frame

        s = h / 1080.0
        name = str(ov.get("name") or ov.get("title") or ov.get("text") or "").strip()
        role = str(ov.get("role") or ov.get("subtitle") or "").strip()
        if not name:
            return frame

        name_px = max(20, int(float(ov.get("font_size", 46 if not banner else 38)) * s))
        role_px = max(15, int(float(ov.get("subtitle_size", 30 if not banner else 26)) * s))
        f_name = self._get_font(name_px, bold=True)
        f_role = self._get_font(role_px, bold=False)

        dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        d = ImageDraw.Draw(dummy)
        nb = d.textbbox((0, 0), name, font=f_name)
        rb = d.textbbox((0, 0), role, font=f_role) if role else (0, 0, 0, 0)
        tw = max(nb[2] - nb[0], rb[2] - rb[0])
        th = (nb[3] - nb[1]) + ((rb[3] - rb[1]) + int(10 * s) if role else 0)

        pad_x = int(30 * s)
        pad_y = int(22 * s)
        bw = tw + pad_x * 2 + int(16 * s)
        bh = th + pad_y * 2
        x = float(ov.get("x", 0.06 if not banner else 0.05)) * w
        y = float(ov.get("y", 0.78 if not banner else 0.10)) * h
        x -= (1.0 - enter) * 70 * s

        accent_rgb = ov.get("accent_color", [252, 227, 3])
        accent = (int(accent_rgb[0]), int(accent_rgb[1]), int(accent_rgb[2]), 255)

        card = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(12 * s), fill=(12, 14, 20, int(220 * alpha)))
        cd.rectangle([0, 0, max(4, int(9 * s)), bh - 1], fill=accent)
        tx = pad_x + int(16 * s) - nb[0]
        ty = pad_y - nb[1]
        cd.text((tx, ty), name, font=f_name, fill=(255, 255, 255, int(255 * alpha)))
        if role:
            cd.text((pad_x + int(16 * s) - rb[0], ty + (nb[3] - nb[1]) + int(10 * s)), role,
                    font=f_role, fill=(210, 214, 224, int(240 * alpha)))

        arr = np.array(card)
        bgra = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGRA)
        return composite_bgra(frame, bgra, x + bw * 0.5, y + bh * 0.5, 1.0, 1.0, 0.0, opacity=1.0)

    def render_all(self, frame: np.ndarray, overlays: list, local_t: float, base_dir: str = ".") -> np.ndarray:
        for ov in overlays:
            otype = ov.get("type")
            if otype == "hud_lockon_reticle":
                frame = self.render_hud_lockon(frame, ov, local_t)
            elif otype == "speech_bubble_highlighter":
                frame = self.render_highlighter(frame, ov, local_t)
            elif otype in ("popup_cutout", "meme_slide_up"):
                frame = self.render_popup_cutout(frame, ov, local_t, base_dir)
            elif otype == "cta_arrow":
                frame = self.render_cta_arrow(frame, ov, local_t)
            elif otype == "stat_badge":
                frame = self.render_stat_badge(frame, ov, local_t)
            elif otype == "lower_third":
                frame = self.render_lower_third(frame, ov, local_t, banner=False)
            elif otype == "chapter_banner":
                frame = self.render_lower_third(frame, ov, local_t, banner=True)
        return frame
