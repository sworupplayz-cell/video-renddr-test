"""
Scene archetype renderers for long-form 16:9 video production.
Every scene guarantees continuous visual life (never a static dead frame) and
exports internal sub-beat SFX event timestamps (character swaps, panel slams, HUD locks).
"""
import os
import math
import subprocess
import json
from collections import OrderedDict
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

from config import FONTS_DIR
from core.easing import (
    clamp01,
    get_easing,
    ease_out_expo,
    ease_out_back,
    ease_in_out_cubic,
    camera_wiggle,
    trauma_shake,
)
from core.backgrounds import BackgroundCache
from core.cutout import load_cutout, composite_bgra
from core.grading import apply_color_grade, apply_vfx_layer
from core.overlays import OverlayRenderer


def _resolve(path: str, base_dir: str) -> str:
    if not path:
        return ""
    if os.path.isabs(path):
        return path
    cand = os.path.join(base_dir, path)
    return cand if os.path.exists(cand) else path


class _VideoClipStream:
    """
    Memory-bounded streaming decoder for long video clips.

    Long-form videos cannot cache every decoded frame in RAM (a 60s 1080p clip
    would need ~14 GB). This class keeps a single ffmpeg raw-video pipe open and
    reads frames sequentially, reopening with an input seek only when the
    renderer jumps backwards or to a different clip.
    """

    def __init__(self, path: str, start_s: float, speed: float, fps: int, tw: int, th: int):
        self.path = path
        self.start_s = float(start_s)
        self.speed = max(0.05, float(speed))
        self.fps = int(fps)
        self.tw = int(tw)
        self.th = int(th)
        self.frame_bytes = self.tw * self.th * 3
        self.proc = None
        self.next_idx = -1

    def _open_at(self, frame_idx: int):
        self.close()
        seek_s = self.start_s + (frame_idx / float(self.fps)) * self.speed
        vf = (
            f"setpts=PTS/{self.speed},"
            f"fps={self.fps},"
            f"scale='if(gt(a,{self.tw}/{self.th}),-2,{self.tw})':"
            f"'if(gt(a,{self.tw}/{self.th}),{self.th},-2)',"
            f"crop={self.tw}:{self.th}"
        )
        cmd = [
            "ffmpeg", "-v", "error",
            "-ss", f"{max(0.0, seek_s):.3f}",
            "-i", self.path,
            "-an", "-vf", vf,
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-",
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.next_idx = frame_idx

    def _read_exact(self, n: int) -> bytes:
        parts = []
        remaining = n
        while remaining > 0:
            chunk = self.proc.stdout.read(min(remaining, 1 << 20))
            if not chunk:
                break
            parts.append(chunk)
            remaining -= len(chunk)
        return b"".join(parts)

    def get(self, frame_idx: int) -> np.ndarray:
        if self.proc is None or frame_idx != self.next_idx:
            self._open_at(frame_idx)
        raw = self._read_exact(self.frame_bytes)
        if len(raw) < self.frame_bytes:
            self.close()
            return np.zeros((self.th, self.tw, 3), dtype=np.uint8)
        self.next_idx = frame_idx + 1
        return np.frombuffer(raw, dtype=np.uint8).reshape((self.th, self.tw, 3)).copy()

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdout.close()
            except Exception:
                pass
            try:
                self.proc.terminate()
                self.proc.wait(timeout=0.5)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
            self.proc = None
            self.next_idx = -1


class SceneRenderer:
    def __init__(self, width: int = 1920, height: int = 1080, fps: int = 30, base_dir: str = "."):
        self.w = width
        self.h = height
        self.fps = fps
        self.base_dir = base_dir
        self.bg_cache = BackgroundCache(width, height)
        self.overlay_renderer = OverlayRenderer()
        self._img_cache = {}
        self._cutout_cache = {}
        self._video_streams = OrderedDict()

    def _load_bgr(self, path: str) -> np.ndarray:
        rp = _resolve(path, self.base_dir)
        if rp not in self._img_cache:
            img = cv2.imread(rp, cv2.IMREAD_COLOR)
            if img is None:
                raise FileNotFoundError(f"Image not found: {rp}")
            self._img_cache[rp] = img
        return self._img_cache[rp]

    def _load_cutout_cached(self, cfg: dict) -> np.ndarray:
        rp = _resolve(cfg["image"], self.base_dir)
        default_h = int(self.h * float(cfg.get("height_ratio", 0.72)))
        key = (
            rp,
            int(cfg.get("height", default_h)),
            bool(cfg.get("auto_remove_bg", False)),
            int(cfg.get("bg_tolerance", 34)),
            int(cfg.get("sticker_border_px", 0)),
            tuple(cfg.get("sticker_color", [255, 255, 255])),
            tuple(cfg["aura_color"]) if cfg.get("aura_color") else None,
            int(cfg.get("aura_radius", 36)),
            float(cfg.get("aura_strength", 0.85)),
            bool(cfg.get("drop_shadow", True)),
        )
        if key not in self._cutout_cache:
            self._cutout_cache[key] = load_cutout(
                rp,
                target_height=key[1],
                auto_remove_bg=key[2],
                bg_tolerance=key[3],
                sticker_border_px=key[4],
                sticker_color=key[5],
                aura_color=key[6],
                aura_radius=key[7],
                aura_strength=key[8],
                drop_shadow=key[9],
            )
        return self._cutout_cache[key]

    def _get_video_frame(self, path: str, start_s: float, speed: float, frame_idx: int) -> np.ndarray:
        """
        Returns a single decoded video frame with bounded memory.

        Streams stay open per clip (max 4) so normal forward playback reads one
        frame at a time; long 16:9 clips no longer get fully decoded into RAM.
        """
        rp = _resolve(path, self.base_dir)
        tw, th = int(self.w * 1.12), int(self.h * 1.12)
        key = (rp, round(float(start_s), 3), round(float(speed), 3), tw, th)
        stream = self._video_streams.get(key)
        if stream is None:
            stream = _VideoClipStream(rp, start_s, speed, self.fps, tw, th)
            self._video_streams[key] = stream
            if len(self._video_streams) > 4:
                _, old = self._video_streams.popitem(last=False)
                old.close()
        self._video_streams.move_to_end(key)
        return stream.get(max(0, int(frame_idx)))

    def _camera_crop(
        self,
        img: np.ndarray,
        zoom: float,
        pan_x: float,
        pan_y: float,
        angle_deg: float = 0.0,
        dx_px: float = 0.0,
        dy_px: float = 0.0,
        border_mode=cv2.BORDER_REPLICATE,
    ) -> np.ndarray:
        """
        Maps an arbitrary-resolution manga/anime image through a virtual 2.5D camera
        onto (self.w, self.h).
        pan_x, pan_y in [0.0, 1.0]: 0.5=center, 0.0=left/top edge, 1.0=right/bottom edge.
        zoom >= 1.0: 1.0 means cover-fill the 1920x1080 viewport.
        """
        ih, iw = img.shape[:2]
        cover_scale = max(self.w / float(iw), self.h / float(ih))
        total_scale = cover_scale * max(0.4, zoom)

        # Effective visible source window size
        vis_w = self.w / total_scale
        vis_h = self.h / total_scale
        # Clamp pan center so we stay nicely inside image when zoom >= 1
        half_w, half_h = vis_w * 0.5, vis_h * 0.5
        if iw > vis_w:
            src_cx = half_w + clamp01(pan_x) * (iw - vis_w)
        else:
            src_cx = iw * 0.5 + (pan_x - 0.5) * iw * 0.35
        if ih > vis_h:
            src_cy = half_h + clamp01(pan_y) * (ih - vis_h)
        else:
            src_cy = ih * 0.5 + (pan_y - 0.5) * ih * 0.35

        # Affine matrix: src -> dst
        rad = math.radians(angle_deg)
        c = math.cos(rad) * total_scale
        s = math.sin(rad) * total_scale
        dst_cx = self.w * 0.5 + dx_px
        dst_cy = self.h * 0.5 + dy_px
        tx = dst_cx - (c * src_cx - s * src_cy)
        ty = dst_cy - (s * src_cx + c * src_cy)
        M = np.float32([[c, -s, tx], [s, c, ty]])
        return cv2.warpAffine(
            img,
            M,
            (self.w, self.h),
            flags=cv2.INTER_LINEAR,
            borderMode=border_mode,
        )

    def collect_scene_sfx(self, sc: dict, scene_start: float) -> list:
        """Returns list of (timestamp_s, sfx_name, gain_db) for internal scene beats."""
        events = []
        stype = sc["type"]
        dur = float(sc["duration"])

        if stype == "title_card":
            if sc.get("sfx", "whoosh_fast") not in (None, "none"):
                events.append((scene_start, sc.get("sfx", "whoosh_fast"), float(sc.get("sfx_gain_db", -6.0))))

        elif stype == "character_whip_swap":
            chars = sc.get("characters", [])
            n = len(chars)
            if n >= 2:
                # Calculate swap times
                weights = [float(ch.get("weight", 1.0)) for ch in chars]
                tot = sum(weights)
                acc = 0.0
                for i in range(n - 1):
                    acc += dur * (weights[i] / tot)
                    events.append((scene_start + acc - 0.04, "whoosh_fast", -5.0))

        elif stype == "manga_paper_stack":
            for p in sc.get("panels", []):
                pt = float(p.get("enter_at", 0.0))
                if pt > 0.05:
                    events.append((scene_start + pt, p.get("sfx", "pop_subtle"), -4.5))

        elif stype == "meme_reaction_cutaway":
            events.append((scene_start, sc.get("sfx", "pop_subtle"), -3.5))

        # Overlay SFX
        for ov in sc.get("overlays", []):
            otype = ov.get("type")
            st = float(ov.get("start", 0.0))
            if otype == "hud_lockon_reticle":
                events.append((scene_start + st, "hud_lock", -6.0))
            elif otype in ("popup_cutout", "meme_slide_up"):
                events.append((scene_start + st, ov.get("sfx", "pop_subtle"), -4.5))
            elif otype == "stat_badge":
                events.append((scene_start + st, ov.get("sfx", "pop_subtle"), -6.0))

        # Explicit scene impact hits
        for hit in sc.get("impact_hits", []):
            events.append((scene_start + float(hit.get("at", 0.0)), hit.get("sfx", "impact_boom"), float(hit.get("gain_db", -3.0))))

        return events

    def render_frame(self, sc: dict, local_t: float, global_t: float) -> np.ndarray:
        """Renders a single 1920x1080 BGR frame for scene `sc` at local time `local_t`."""
        stype = sc["type"]
        dur = max(0.05, float(sc["duration"]))
        u = clamp01(local_t / dur)

        if stype == "title_card":
            frame = self._render_title_card(sc, local_t, global_t, u)
        elif stype == "hero_cutout_burst":
            frame = self._render_hero_cutout_burst(sc, local_t, global_t, u)
        elif stype == "character_whip_swap":
            frame = self._render_character_whip_swap(sc, local_t, global_t, dur)
        elif stype == "manga_camera_glide":
            frame = self._render_manga_camera_glide(sc, local_t, global_t, u)
        elif stype == "manga_paper_stack":
            frame = self._render_manga_paper_stack(sc, local_t, global_t)
        elif stype == "manga_strip_scroll":
            frame = self._render_manga_strip_scroll(sc, local_t, global_t, u)
        elif stype == "anime_clip_punch":
            frame = self._render_anime_clip_punch(sc, local_t, global_t, u)
        elif stype == "hud_diagram_explainer":
            frame = self._render_hud_diagram(sc, local_t, global_t, u)
        elif stype == "meme_reaction_cutaway":
            frame = self._render_meme_cutaway(sc, local_t, global_t, u)
        else:
            frame = np.zeros((self.h, self.w, 3), dtype=np.uint8)

        # Apply optional color grade
        grade = sc.get("grade", "none")
        if grade and grade != "none":
            frame = apply_color_grade(frame, grade)

        # Apply optional atmospheric VFX layers (embers, lightning, fire, blood drip, vignette)
        for vfx in sc.get("vfx", []):
            if isinstance(vfx, dict):
                frame = apply_vfx_layer(frame, vfx["type"], global_t, tuple(vfx.get("color", [255, 200, 60])))
            else:
                frame = apply_vfx_layer(frame, str(vfx), global_t)

        # Apply optional scene overlays (HUD lock-on, speech highlighter, popup meme/chart, CTA arrow)
        if sc.get("overlays"):
            frame = self.overlay_renderer.render_all(frame, sc["overlays"], local_t, self.base_dir)

        # Apply optional impact hit flashes & trauma shake
        for hit in sc.get("impact_hits", []):
            ht = local_t - float(hit.get("at", 0.0))
            if 0.0 <= ht <= 0.35:
                sdx, sdy, sang = trauma_shake(ht, 0.30, float(hit.get("shake_px", 26.0)))
                M = cv2.getRotationMatrix2D((self.w * 0.5, self.h * 0.5), sang, 1.03)
                M[0, 2] += sdx
                M[1, 2] += sdy
                frame = cv2.warpAffine(frame, M, (self.w, self.h), borderMode=cv2.BORDER_REFLECT_101)
                if ht < 0.08:
                    flash_a = (1.0 - ht / 0.08) * float(hit.get("flash_alpha", 0.65))
                    fcol = hit.get("flash_color", [255, 255, 255])
                    fc = np.array([fcol[2], fcol[1], fcol[0]], dtype=np.float32)
                    frame = np.clip(frame.astype(np.float32) * (1.0 - flash_a) + fc * flash_a, 0, 255).astype(np.uint8)

        return frame

    # ------------------------------------------------------------------
    # SCENE 0: title_card (long-form intro / chapter / end card)
    # ------------------------------------------------------------------
    def _render_title_card(self, sc: dict, local_t: float, global_t: float, u: float) -> np.ndarray:
        """
        Clean 16:9 title card for intros, chapter breaks, and end screens.
        Params: title, subtitle, kicker, footer, align (left/center),
                accent_color, title_size, background.
        """
        bg_cfg = sc.get("background", {"type": "solid_dark", "palette": "dark_void"})
        frame = self.bg_cache.render(bg_cfg, global_t, self.base_dir)
        s = self.h / 1080.0
        w, h = self.w, self.h

        title = str(sc.get("title", "UNTITLED")).strip()
        subtitle = str(sc.get("subtitle", "")).strip()
        kicker = str(sc.get("kicker", "")).strip().upper()
        footer = str(sc.get("footer", "")).strip()
        align = sc.get("align", "left")
        accent_rgb = sc.get("accent_color", [252, 227, 3])
        accent = (int(accent_rgb[0]), int(accent_rgb[1]), int(accent_rgb[2]), 255)

        # Readability gradient: darken left (or center) behind text
        grad = np.zeros((h, w), dtype=np.float32)
        if align == "center":
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            d = np.sqrt(((xx - w * 0.5) / (w * 0.55)) ** 2 + ((yy - h * 0.5) / (h * 0.62)) ** 2)
            grad = np.clip(1.0 - d, 0.0, 1.0) * 0.58
        else:
            line = np.clip(1.0 - np.linspace(0, 1, w, dtype=np.float32) / 0.85, 0.0, 1.0) * 0.66
            grad = np.repeat(line[None, :], h, axis=0)
        frame = np.clip(frame.astype(np.float32) * (1.0 - grad[:, :, None]), 0, 255).astype(np.uint8)

        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        title_px = max(34, int(float(sc.get("title_size", 96)) * s))
        sub_px = max(20, int(float(sc.get("subtitle_size", 42)) * s))
        kicker_px = max(14, int(float(sc.get("kicker_size", 28)) * s))
        footer_px = max(12, int(float(sc.get("footer_size", 24)) * s))
        f_title = ImageFont.truetype(os.path.join(FONTS_DIR, "Montserrat-Black.ttf"), title_px)
        f_sub = ImageFont.truetype(os.path.join(FONTS_DIR, "Montserrat-Bold.ttf"), sub_px)
        f_kicker = ImageFont.truetype(os.path.join(FONTS_DIR, "Montserrat-Bold.ttf"), kicker_px)
        f_footer = ImageFont.truetype(os.path.join(FONTS_DIR, "Montserrat-Bold.ttf"), footer_px)

        max_text_w = int(w * (0.84 if align == "center" else 0.78))

        def wrap(text, font):
            words = text.split()
            if not words:
                return []
            lines, cur = [], words[0]
            for word in words[1:]:
                trial = cur + " " + word
                bb = draw.textbbox((0, 0), trial, font=font)
                if bb[2] - bb[0] <= max_text_w:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = word
            lines.append(cur)
            return lines

        title_lines = wrap(title, f_title)
        sub_lines = wrap(subtitle, f_sub) if subtitle else []

        line_h = int(title_px * 1.12)
        sub_line_h = int(sub_px * 1.25)
        block_h = len(title_lines) * line_h + (len(sub_lines) * sub_line_h + int(18 * s) if sub_lines else 0)
        if kicker:
            block_h += int(kicker_px * 1.8)
        y_center = float(sc.get("y", 0.46)) * h
        y = y_center - block_h * 0.5

        def x_for(text_w):
            return (w - text_w) * 0.5 if align == "center" else w * 0.08

        # Animated accent rule
        rule_u = ease_out_expo(clamp01(local_t / 0.55))
        rule_w = int(max_text_w * 0.24 * rule_u)
        rule_y = int(y - 22 * s)
        if align == "center":
            rx0 = int((w - rule_w) * 0.5)
        else:
            rx0 = int(w * 0.08)
        draw.rectangle([rx0, rule_y, rx0 + rule_w, rule_y + max(3, int(8 * s))], fill=accent)

        # Kicker
        if kicker:
            ku = ease_out_expo(clamp01((local_t - 0.05) / 0.45))
            kb = draw.textbbox((0, 0), kicker, font=f_kicker)
            kx = x_for(kb[2] - kb[0])
            draw.text((kx, y + (1.0 - ku) * 18 * s), kicker, font=f_kicker, fill=accent)
            y += int(kicker_px * 1.8)

        # Title lines
        for li, line in enumerate(title_lines):
            tu = ease_out_expo(clamp01((local_t - 0.10 - li * 0.06) / 0.55))
            bb = draw.textbbox((0, 0), line, font=f_title)
            tx = x_for(bb[2] - bb[0])
            ty = y + li * line_h + (1.0 - tu) * 34 * s
            alpha = int(255 * clamp01(tu * 1.4))
            draw.text((tx, ty), line, font=f_title, fill=(255, 255, 255, alpha),
                      stroke_width=max(1, int(2 * s)), stroke_fill=(0, 0, 0, alpha))

        y += len(title_lines) * line_h

        # Subtitle
        if sub_lines:
            y += int(18 * s)
            for li, line in enumerate(sub_lines):
                su = ease_out_expo(clamp01((local_t - 0.28 - li * 0.05) / 0.55))
                bb = draw.textbbox((0, 0), line, font=f_sub)
                tx = x_for(bb[2] - bb[0])
                ty = y + li * sub_line_h + (1.0 - su) * 22 * s
                draw.text((tx, ty), line, font=f_sub, fill=(225, 228, 238, int(255 * clamp01(su * 1.4))))

        # Footer (channel / series tag)
        if footer:
            fb = draw.textbbox((0, 0), footer, font=f_footer)
            fx = (w - (fb[2] - fb[0])) * 0.5 if align == "center" else w * 0.08
            draw.text((fx, h * 0.90), footer, font=f_footer, fill=(200, 200, 210, 220))

        ov = np.array(overlay)
        alpha = ov[:, :, 3:4].astype(np.float32) / 255.0
        out = frame.astype(np.float32) * (1.0 - alpha) + ov[:, :, [2, 1, 0]].astype(np.float32) * alpha
        return np.clip(out, 0, 255).astype(np.uint8)

    # ------------------------------------------------------------------
    # SCENE 1: hero_cutout_burst (Vid 1/3/5/7/8 signature layered cutout)
    # ------------------------------------------------------------------
    def _render_hero_cutout_burst(self, sc: dict, local_t: float, global_t: float, u: float) -> np.ndarray:
        bg_cfg = sc.get("background", {"type": "radial_speedlines", "palette": "crimson_fury"})
        frame = self.bg_cache.render(bg_cfg, global_t, self.base_dir)

        # Optional behind-character energy ring (like Vid 3 Toji red fire halo!)
        if sc.get("behind_vfx"):
            for bv in sc["behind_vfx"]:
                if isinstance(bv, dict):
                    frame = apply_vfx_layer(frame, bv["type"], global_t, tuple(bv.get("color", [255, 80, 30])))
                else:
                    frame = apply_vfx_layer(frame, str(bv), global_t, (255, 80, 30))

        # Render foreground character PNG cutout
        if sc.get("image"):
            sprite = self._load_cutout_cached(sc)
            enter_anim = sc.get("enter_animation", "zoom_settle")
            enter_dur = float(sc.get("enter_duration", 0.25))
            eu = clamp01(local_t / max(0.05, enter_dur))

            # Continuous slow dramatic push-in + organic float so character feels alive!
            scale_from = float(sc.get("scale_start", 1.0))
            scale_to = float(sc.get("scale_end", 1.09))
            scale = scale_from + (scale_to - scale_from) * ease_in_out_cubic(u)

            cx = float(sc.get("x", 0.50)) * self.w
            cy = float(sc.get("y", 0.54)) * self.h
            ang = float(sc.get("angle", 0.0))
            bx = by = 0.0

            if enter_anim == "pop_scale":
                scale *= max(0.05, ease_out_back(eu, overshoot=1.5))
            elif enter_anim == "slide_up":
                e = ease_out_expo(eu)
                cy = (self.h + sprite.shape[0] * 0.4) * (1.0 - e) + cy * e
                by = (1.0 - e) * 36.0
            elif enter_anim == "whip_in_right":
                e = ease_out_expo(eu)
                cx = (self.w + sprite.shape[1] * 0.45) * (1.0 - e) + cx * e
                bx = (1.0 - e) * 42.0
            elif enter_anim == "zoom_settle":
                scale *= 1.14 - 0.14 * ease_out_expo(eu)

            # Organic camera breathing & wiggle
            wx, wy, wang = camera_wiggle(global_t, amp_px=float(sc.get("wiggle_px", 10.0)), freq=1.05, rot_deg=0.7)
            composite_bgra(frame, sprite, cx + wx, cy + wy, scale, scale, ang + wang, opacity=1.0, blur_x=bx, blur_y=by)

        return frame

    # ------------------------------------------------------------------
    # SCENE 2: character_whip_swap (Vid 3 rapid Toji->Hanami->Jogo->Mahito!)
    # ------------------------------------------------------------------
    def _render_character_whip_swap(self, sc: dict, local_t: float, global_t: float, dur: float) -> np.ndarray:
        bg_cfg = sc.get("background", {"type": "radial_speedlines", "palette": "crimson_fury"})
        frame = self.bg_cache.render(bg_cfg, global_t, self.base_dir)

        chars = sc.get("characters", [])
        n = len(chars)
        if n == 0:
            return frame

        weights = [float(ch.get("weight", 1.0)) for ch in chars]
        tot = sum(weights)
        bounds = [0.0]
        for w in weights:
            bounds.append(bounds[-1] + dur * (w / tot))

        # Find active character index
        idx = n - 1
        for i in range(n):
            if local_t < bounds[i + 1]:
                idx = i
                break

        seg_start = bounds[idx]
        seg_end = bounds[idx + 1]
        seg_t = local_t - seg_start
        seg_dur = max(0.1, seg_end - seg_start)
        swap_dur = float(sc.get("swap_duration", 0.16))  # Ultra-snappy ~5 frames like Vid 3!

        # Helper to draw a character cutout with whip offset + heavy motion blur
        def draw_char(c_idx: int, x_off_px: float, scale_mult: float, blur_x: float, t_in_seg: float):
            ch = chars[c_idx]
            merged = {
                "image": ch["image"],
                "height": ch.get("height", sc.get("height", int(self.h * 0.72))),
                "auto_remove_bg": ch.get("auto_remove_bg", sc.get("auto_remove_bg", False)),
                "sticker_border_px": ch.get("sticker_border_px", sc.get("sticker_border_px", 0)),
                "sticker_color": ch.get("sticker_color", sc.get("sticker_color", [255, 255, 255])),
                "aura_color": ch.get("aura_color", sc.get("aura_color")),
                "drop_shadow": ch.get("drop_shadow", True),
            }
            sprite = self._load_cutout_cached(merged)
            wx, wy, wang = camera_wiggle(global_t + c_idx * 1.7, amp_px=8.0, freq=1.2, rot_deg=0.6)
            cx = float(ch.get("x", 0.50)) * self.w + x_off_px + wx
            cy = float(ch.get("y", 0.54)) * self.h + wy
            base_s = float(ch.get("scale", 1.0)) * (1.0 + 0.05 * clamp01(t_in_seg / seg_dur))
            composite_bgra(frame, sprite, cx, cy, base_s * scale_mult, base_s * scale_mult, wang, 1.0, blur_x=blur_x)

        # Outgoing whip from previous character if we just crossed a swap boundary
        if idx > 0 and seg_t < swap_dur * 0.55:
            p = seg_t / (swap_dur * 0.55)
            # Previous character whips rapidly off left with heavy directional blur (starts already displaced from anticipation!)
            draw_char(idx - 1, -self.w * (0.48 + 0.95 * p), 1.16 + 0.22 * p, blur_x=62.0 * (0.65 + 0.35 * p), t_in_seg=seg_dur)

        # Incoming whip for current character
        if idx > 0 and seg_t < swap_dur:
            p = ease_out_expo(clamp01(seg_t / swap_dur))
            x_off = self.w * 0.98 * (1.0 - p)
            sc_m = 1.0 + 0.30 * (1.0 - p)  # Signature scale punch-in like Vid 3!
            bx = 64.0 * (1.0 - p)
            draw_char(idx, x_off, sc_m, blur_x=bx, t_in_seg=seg_t)
        elif idx < n - 1 and (seg_end - local_t) < swap_dur * 0.45:
            # Anticipation whip-out right before next character
            p = 1.0 - (seg_end - local_t) / (swap_dur * 0.45)
            draw_char(idx, -self.w * 0.48 * (p ** 1.6), 1.0 + 0.16 * p, blur_x=48.0 * p, t_in_seg=seg_t)
        else:
            # Gentle zoom settle on first character entrance
            if idx == 0 and seg_t < 0.20:
                sc_m = 1.12 - 0.12 * ease_out_expo(seg_t / 0.20)
            else:
                sc_m = 1.0
            draw_char(idx, 0.0, sc_m, blur_x=0.0, t_in_seg=seg_t)

        return frame

    # ------------------------------------------------------------------
    # SCENE 3: manga_camera_glide (Vid 1/2/6/8 virtual 2.5D manga camera)
    # ------------------------------------------------------------------
    def _render_manga_camera_glide(self, sc: dict, local_t: float, global_t: float, u: float) -> np.ndarray:
        img = self._load_bgr(sc["image"])
        ease_fn = get_easing(sc.get("easing", "ease_in_out_cubic"))
        eu = ease_fn(u)

        z0 = float(sc.get("zoom_start", 1.05))
        z1 = float(sc.get("zoom_end", 1.24))
        px0 = float(sc.get("pan_x_start", 0.50))
        px1 = float(sc.get("pan_x_end", 0.50))
        py0 = float(sc.get("pan_y_start", 0.48))
        py1 = float(sc.get("pan_y_end", 0.52))
        r0 = float(sc.get("rot_start", 0.0))
        r1 = float(sc.get("rot_end", 0.0))

        zoom = z0 + (z1 - z0) * eu
        pan_x = px0 + (px1 - px0) * eu
        pan_y = py0 + (py1 - py0) * eu
        rot = r0 + (r1 - r0) * eu

        # Subtle micro-wiggle so manga feels alive like After Effects 3D camera
        wx, wy, wang = camera_wiggle(global_t, amp_px=float(sc.get("wiggle_px", 5.5)), freq=0.95, rot_deg=0.35)
        return self._camera_crop(img, zoom, pan_x, pan_y, rot + wang, wx, wy)

    # ------------------------------------------------------------------
    # SCENE 4: manga_paper_stack (Vid 7 crumpled paper + staggered panel pop-ins)
    # ------------------------------------------------------------------
    def _render_manga_paper_stack(self, sc: dict, local_t: float, global_t: float) -> np.ndarray:
        bg_cfg = sc.get("background", {"type": "crumpled_paper"})
        frame = self.bg_cache.render(bg_cfg, global_t, self.base_dir)

        for pi, p in enumerate(sc.get("panels", [])):
            enter_at = float(p.get("enter_at", 0.0))
            if local_t < enter_at:
                continue
            dt = local_t - enter_at
            enter_dur = float(p.get("enter_duration", 0.24))
            eu = clamp01(dt / max(0.05, enter_dur))

            raw = self._load_bgr(p["image"])
            pw_target = int(float(p.get("width_ratio", 0.92)) * self.w)
            ph_target = int(raw.shape[0] * (pw_target / float(raw.shape[1])))
            max_h = int(float(p.get("max_height_ratio", 0.46)) * self.h)
            if ph_target > max_h:
                ph_target = max_h
                pw_target = int(raw.shape[1] * (ph_target / float(raw.shape[0])))

            resized = cv2.resize(raw, (pw_target, ph_target), interpolation=cv2.INTER_AREA)
            # Crisp black manga border + soft drop shadow via BGRA wrapper
            border = int(p.get("border_px", 8))
            pad = 30
            card = np.zeros((ph_target + 2 * border + 2 * pad, pw_target + 2 * border + 2 * pad, 4), dtype=np.uint8)
            # Shadow rect
            sh = np.zeros((card.shape[0], card.shape[1]), dtype=np.uint8)
            sh[pad + 10:pad + ph_target + 2 * border + 10, pad + 8:pad + pw_target + 2 * border + 8] = 175
            sh = cv2.GaussianBlur(sh, (33, 33), 12.0)
            card[:, :, 3] = sh
            # Solid black border + panel pixels
            x0, y0 = pad, pad
            x1, y1 = pad + pw_target + 2 * border, pad + ph_target + 2 * border
            card[y0:y1, x0:x1, :3] = 12
            card[y0:y1, x0:x1, 3] = 255
            card[y0 + border:y1 - border, x0 + border:x1 - border, :3] = resized

            tx = float(p.get("x", 0.50)) * self.w
            ty = float(p.get("y", 0.28 + pi * 0.42)) * self.h
            anim = p.get("animation", "slam_down" if pi == 0 else "slide_up")
            cx, cy = tx, ty
            sc_m = 1.0 + 0.025 * math.sin(dt * 1.6 + pi)
            ang = float(p.get("angle", 0.0))
            bx = by = 0.0

            if anim == "slam_down":
                e = ease_out_expo(eu)
                cy = (-ph_target * 0.6) * (1.0 - e) + ty * e
                by = (1.0 - e) * 38.0
            elif anim == "slide_up":
                e = ease_out_expo(eu)
                cy = (self.h + ph_target * 0.6) * (1.0 - e) + ty * e
                by = (1.0 - e) * 38.0
            elif anim == "slide_left":
                e = ease_out_expo(eu)
                cx = (self.w + pw_target * 0.6) * (1.0 - e) + tx * e
                bx = (1.0 - e) * 38.0
            elif anim == "pop_scale":
                sc_m *= max(0.05, ease_out_back(eu, overshoot=1.4))

            wx, wy, wang = camera_wiggle(global_t + pi * 2.1, amp_px=4.0, freq=0.9, rot_deg=0.3)
            composite_bgra(frame, card, cx + wx, cy + wy, sc_m, sc_m, ang + wang, 1.0, blur_x=bx, blur_y=by)

        return frame

    # ------------------------------------------------------------------
    # SCENE 5: manga_strip_scroll (Vid 5 Phantom Troupe / Vid 6 wall strip)
    # ------------------------------------------------------------------
    def _render_manga_strip_scroll(self, sc: dict, local_t: float, global_t: float, u: float) -> np.ndarray:
        img = self._load_bgr(sc["image"])
        direction = sc.get("direction", "left")  # left, right, up, down
        ease_fn = get_easing(sc.get("easing", "linear"))
        eu = ease_fn(u)
        zoom = float(sc.get("zoom", 1.15))

        if direction == "left":
            px, py = 0.05 + 0.90 * eu, 0.50
        elif direction == "right":
            px, py = 0.95 - 0.90 * eu, 0.50
        elif direction == "up":
            px, py = 0.50, 0.05 + 0.90 * eu
        else:
            px, py = 0.50, 0.95 - 0.90 * eu

        # Optional blurred strip background behind crisp horizontal ribbon (Vid 6 42-46s!)
        if sc.get("ribbon_mode", False):
            bg = self.bg_cache.render_blurred_image(_resolve(sc["image"], self.base_dir), global_t, blur_sigma=24.0, darken=0.85)
            ribbon_h = int(float(sc.get("ribbon_height_ratio", 0.34)) * self.h)
            ih, iw = img.shape[:2]
            scale = ribbon_h / float(ih)
            nw = max(self.w + 20, int(iw * scale))
            strip = cv2.resize(img, (nw, ribbon_h), interpolation=cv2.INTER_AREA)
            x0 = int(clamp01(px) * max(0, nw - self.w))
            crop = strip[:, x0:x0 + self.w]
            y0 = (self.h - ribbon_h) // 2
            # Crisp dark border lines above & below ribbon
            bg[max(0, y0 - 8):y0, :] = 15
            bg[y0 + ribbon_h:min(self.h, y0 + ribbon_h + 8), :] = 15
            bg[y0:y0 + ribbon_h, :crop.shape[1]] = crop
            return bg

        wx, wy, wang = camera_wiggle(global_t, amp_px=4.5, freq=1.0, rot_deg=0.25)
        return self._camera_crop(img, zoom, px, py, wang, wx, wy)

    # ------------------------------------------------------------------
    # SCENE 6: anime_clip_punch (Vid 5/6/8 vertical dynamic video clip)
    # ------------------------------------------------------------------
    def _render_anime_clip_punch(self, sc: dict, local_t: float, global_t: float, u: float) -> np.ndarray:
        dur = float(sc["duration"])
        clip_start = float(sc.get("clip_start", 0.0))
        speed = float(sc.get("speed", 1.0))
        fidx = max(0, int(local_t * self.fps))
        src = self._get_video_frame(sc["video"], clip_start, speed, fidx)

        # Subtle continuous push-in so even dialogue shots feel kinetic!
        z0 = float(sc.get("zoom_start", 1.02))
        z1 = float(sc.get("zoom_end", 1.11))
        zoom = z0 + (z1 - z0) * u
        wx, wy, wang = camera_wiggle(global_t, amp_px=float(sc.get("wiggle_px", 5.0)), freq=1.0, rot_deg=0.3)
        return self._camera_crop(src, zoom, 0.50, 0.50, wang, wx, wy)

    # ------------------------------------------------------------------
    # SCENE 7: hud_diagram_explainer (Vid 4 dark stat/arrow diagram!)
    # ------------------------------------------------------------------
    def _render_hud_diagram(self, sc: dict, local_t: float, global_t: float, u: float) -> np.ndarray:
        bg_cfg = sc.get("background", {"type": "solid_dark", "palette": "dark_void"})
        frame = self.bg_cache.render(bg_cfg, global_t, self.base_dir)

        s = self.h / 1080.0
        pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil)
        f_title = ImageFont.truetype(os.path.join(FONTS_DIR, "Montserrat-Black.ttf"), max(24, int(68 * s)))
        f_big = ImageFont.truetype(os.path.join(FONTS_DIR, "Montserrat-Black.ttf"), max(32, int(96 * s)))
        f_sub = ImageFont.truetype(os.path.join(FONTS_DIR, "Montserrat-Bold.ttf"), max(18, int(44 * s)))

        title = str(sc.get("title", "ANALYSIS")).upper()
        left_label = str(sc.get("left_label", "POINT A")).upper()
        right_label = str(sc.get("right_label", "POINT B")).upper()
        big_stat = str(sc.get("stat_text", "1.5 SECONDS")).upper()
        accent = tuple(sc.get("accent_color", [252, 227, 3]))

        # Subtle sci-fi grid lines
        grid = max(40, int(90 * s))
        for gx in range(0, self.w, grid):
            draw.line([(gx, 0), (gx, self.h)], fill=(36, 36, 48), width=1)
        for gy in range(0, self.h, grid):
            draw.line([(0, gy), (self.w, gy)], fill=(36, 36, 48), width=1)

        # Title top
        tb = draw.textbbox((0, 0), title, font=f_title)
        draw.text(((self.w - (tb[2] - tb[0])) // 2, int(self.h * 0.16)), title, font=f_title, fill=(255, 255, 255))

        # Animated connecting arrow line between left & right nodes
        lx, rx, ny = int(self.w * 0.16), int(self.w * 0.84), int(self.h * 0.50)
        node_r = max(12, int(26 * s))
        prog = ease_out_expo(clamp01(local_t / max(0.35, float(sc.get("reveal_duration", 0.7)))))
        cur_rx = int(lx + (rx - lx) * prog)
        draw.ellipse([lx - node_r, ny - node_r, lx + node_r, ny + node_r], fill=accent, outline=(255, 255, 255), width=max(2, int(5 * s)))
        if prog > 0.05:
            draw.line([(lx + int(28 * s), ny), (cur_rx, ny)], fill=accent, width=max(3, int(10 * s)))
        if prog > 0.85:
            draw.ellipse([rx - node_r, ny - node_r, rx + node_r, ny + node_r], fill=accent, outline=(255, 255, 255), width=max(2, int(5 * s)))

        # Node labels
        lb = draw.textbbox((0, 0), left_label, font=f_sub)
        rb = draw.textbbox((0, 0), right_label, font=f_sub)
        draw.text((lx - (lb[2] - lb[0]) // 2, ny + int(56 * s)), left_label, font=f_sub, fill=(235, 235, 245))
        draw.text((rx - (rb[2] - rb[0]) // 2, ny + int(56 * s)), right_label, font=f_sub, fill=(235, 235, 245))

        # Slam-in big stat below
        stat_at = float(sc.get("stat_reveal_at", 0.55))
        if local_t >= stat_at:
            su = clamp01((local_t - stat_at) / 0.22)
            sb = draw.textbbox((0, 0), big_stat, font=f_big)
            sw_txt = sb[2] - sb[0]
            draw.text(((self.w - sw_txt) // 2, int(self.h * 0.72) - int((1.0 - ease_out_back(su)) * 40 * s)), big_stat, font=f_big, fill=accent, stroke_width=max(2, int(6 * s)), stroke_fill=(0, 0, 0))

        return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)

    # ------------------------------------------------------------------
    # SCENE 8: meme_reaction_cutaway (Vid 3 "YES" penguin punchline cutaway!)
    # ------------------------------------------------------------------
    def _render_meme_cutaway(self, sc: dict, local_t: float, global_t: float, u: float) -> np.ndarray:
        bg_cfg = sc.get("background", {"type": "wave_stripes", "palette": "shizuku_pink"})
        frame = self.bg_cache.render(bg_cfg, global_t, self.base_dir)
        if sc.get("image"):
            sprite = self._load_cutout_cached({
                "image": sc["image"],
                "height": sc.get("height", int(self.h * 0.62)),
                "auto_remove_bg": sc.get("auto_remove_bg", False),
                "sticker_border_px": sc.get("sticker_border_px", 14),
                "sticker_color": [255, 255, 255],
                "drop_shadow": True,
            })
            sc_pop = max(0.05, ease_out_back(clamp01(local_t / 0.20), overshoot=1.8)) * (1.0 + 0.04 * math.sin(local_t * 10.0))
            ang = math.sin(local_t * 14.0) * 2.5
            composite_bgra(frame, sprite, self.w * 0.5, self.h * 0.50, sc_pop, sc_pop, ang, 1.0)
        return frame
