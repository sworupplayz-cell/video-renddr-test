"""
Editorial Chess Documentary Renderer — 1920x1080 @ 30fps.
Aesthetic: Warm analog documentary (matte charcoal, cream paper, walnut/gold/crimson accents).
Strictly NO neon glows, NO sci-fi HUDs, NO generic AI aesthetics.
Every frame is a pure deterministic function of frame_idx for seamless parallel chunking.
"""
import argparse
import json
import math
import os
import re
import subprocess
import time
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from script_manifest import BASE_DIR, HIGHLIGHT_WORDS
from timeline import FPS, build_timeline, source_time, spoken_time

W, H = 1920, 1080
REPO_ROOT = os.path.dirname(BASE_DIR)
FONT_DIR = os.path.join(REPO_ROOT, "ANIME NEPALI video_toolkit", "assets", "fonts")
TEX_PAPER = os.path.join(REPO_ROOT, "ANIME NEPALI video_toolkit", "assets", "textures", "crumpled_paper.jpg")
CLIPS_DIR = os.path.join(BASE_DIR, "clips")
STILLS_DIR = os.path.join(BASE_DIR, "stills")

# ── Palette (Warm Analog Chess Documentary) ───────────────────────────────────
CHARCOAL = (18, 20, 23)       # #121417 matte dark backdrop
CHARCOAL_2 = (28, 31, 36)     # elevated card surface
CREAM = (242, 237, 228)       # #F2EDE4 warm editorial paper
CREAM_RULE = (212, 204, 190)  # subtle ledger gridlines
INK = (20, 22, 25)            # #141619 crisp text on cream
IVORY = (245, 241, 234)       # #F5F1EA crisp text on dark
SLATE = (106, 114, 124)       # secondary metadata
SLATE_LIGHT = (165, 170, 176)
CRIMSON = (194, 59, 50)       # #C23B32 gaps, odds against
EMERALD = (35, 107, 75)       # #236B4B 2500 threshold, yes
GOLD = (206, 158, 56)         # #CE9E38 peak, highlighted 1-in-281
GOLD_BRIGHT = (232, 186, 78)  # readable gold caption emphasis on dark

ACCENT_MAP = {
    "crimson": CRIMSON,
    "emerald": EMERALD,
    "gold": GOLD,
    "ink": INK,
    "ivory": IVORY,
}


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def ease_out_back(x: float) -> float:
    x = max(0.0, min(1.0, x))
    c1 = 1.15  # restrained editorial settle, NOT cartoon rubber bounce
    c3 = c1 + 1.0
    return 1.0 + c3 * (x - 1.0) ** 3 + c1 * (x - 1.0) ** 2


class FontBank:
    def __init__(self):
        self._cache = {}
        self.paths = {
            "black": os.path.join(FONT_DIR, "Montserrat-Black.ttf"),
            "xbold": os.path.join(FONT_DIR, "Montserrat-ExtraBold.ttf"),
            "bold": os.path.join(FONT_DIR, "Montserrat-Bold.ttf"),
            "italic": os.path.join(FONT_DIR, "Montserrat-BlackItalic.ttf"),
            "editorial": os.path.join(FONT_DIR, "Oswald-Variable.ttf"),
        }

    def get(self, weight: str, size: int) -> ImageFont.FreeTypeFont:
        key = (weight, int(size))
        if key not in self._cache:
            self._cache[key] = ImageFont.truetype(self.paths[weight], int(size))
            if weight == "editorial":
                self._cache[key].set_variation_by_name("SemiBold")
        return self._cache[key]


class MediaCache:
    """Fast deterministic frame reader for clips (ffmpeg probe + lazy frame decoding) & graded stills."""

    def __init__(self):
        self.clip_durs = {}
        self.stills = {}
        self._readers = {}
        self._reader_clock = 0

        # Pre-build reusable textures
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        nx = (xx - W * 0.5) / (W * 0.52)
        ny = (yy - H * 0.5) / (H * 0.55)
        r2 = nx * nx + ny * ny
        self.vig_mask = np.clip(1.0 - 0.28 * np.maximum(0.0, r2 - 0.25), 0.62, 1.0).astype(np.float32)[:, :, None]

        # Subtle grain tile (fast rolling)
        rng = np.random.default_rng(7)
        self.grain_tile = rng.normal(0.0, 2.8, (H, W)).astype(np.float32)

        # Warm editorial cream paper base
        cream_arr = np.full((H, W, 3), CREAM, dtype=np.float32)
        if os.path.exists(TEX_PAPER):
            tp = Image.open(TEX_PAPER).convert("L").resize((W, H), Image.Resampling.BILINEAR)
            tp_arr = (np.array(tp, dtype=np.float32) - 180.0) * 0.14
            cream_arr = np.clip(cream_arr + tp_arr[:, :, None], 0, 255)
        # Subtle warm radial edge falloff on paper
        p_vig = np.clip(1.0 - 0.06 * np.maximum(0.0, r2 - 0.35), 0.90, 1.0).astype(np.float32)[:, :, None]
        self.paper_bg = np.clip(cream_arr * p_vig, 0, 255).astype(np.uint8)

        # Subtle matte charcoal base
        dark_arr = np.full((H, W, 3), CHARCOAL, dtype=np.float32)
        lift = np.clip(1.0 - 0.35 * r2, 0.55, 1.0).astype(np.float32)[:, :, None]
        self.dark_bg = np.clip(dark_arr * (0.85 + 0.30 * lift), 0, 255).astype(np.uint8)

    def get_clip_dur(self, name: str) -> float:
        if name not in self.clip_durs:
            p = os.path.join(CLIPS_DIR, name)
            out = subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", p],
                text=True,
            ).strip()
            self.clip_durs[name] = max(0.5, float(out))
        return self.clip_durs[name]

    def _close_clip(self, name):
        reader = self._readers.pop(name, None)
        if reader:
            proc = reader["proc"]
            proc.stdout.close()
            proc.kill()
            proc.wait()

    def get_clip_frame(self, name: str, t_src: float) -> Image.Image:
        dur = self.get_clip_dur(name)
        target = int(round(max(0.0, min(dur - 0.05, t_src)) * FPS))
        reader = self._readers.get(name)
        if reader is not None and (target < reader["idx"] or target > reader["idx"] + 18):
            self._close_clip(name)
            reader = None
        if reader is None:
            if len(self._readers) >= 2:
                oldest = min(self._readers, key=lambda key: self._readers[key]["used"])
                self._close_clip(oldest)
            cmd = ["ffmpeg", "-v", "error", "-ss", f"{target / FPS:.4f}",
                   "-i", os.path.join(CLIPS_DIR, name), "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{W}x{H}", "-r", str(FPS), "-"]
            reader = {"proc": subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 3 * 2),
                      "idx": target - 1, "frame": None, "used": 0}
            self._readers[name] = reader
        self._reader_clock += 1
        reader["used"] = self._reader_clock
        while reader["idx"] < target:
            raw = reader["proc"].stdout.read(W * H * 3)
            if len(raw) != W * H * 3:
                break
            reader["frame"] = np.frombuffer(raw, dtype=np.uint8).reshape((H, W, 3)).copy()
            reader["idx"] += 1
        if reader["frame"] is None:
            return Image.fromarray(self.dark_bg.copy())
        return Image.fromarray(reader["frame"].copy())

    def get_still(self, name: str) -> Image.Image:
        if name not in self.stills:
            p = os.path.join(STILLS_DIR, name)
            self.stills[name] = Image.open(p).convert("RGB")
        return self.stills[name]

    def close(self):
        for name in list(self._readers):
            self._close_clip(name)

    def grade_film(self, im: Image.Image, frame_idx: int, sat: float = 0.94,
                   darken: float = 1.0, grain: bool = True) -> Image.Image:
        """Warm-neutral documentary film grade + soft vignette + organic grain."""
        arr = np.array(im, dtype=np.float32)
        # Gentle contrast S-curve & subtle shadow lift (analog film feel)
        norm = arr / 255.0
        curved = norm * norm * (3.0 - 2.0 * norm)
        arr = (0.58 * norm + 0.42 * curved) * 255.0
        # Slight saturation control
        lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])[:, :, None]
        arr = lum + (arr - lum) * sat
        # Subtle warm highlights / neutral shadows
        hi = np.clip((lum - 140.0) / 115.0, 0.0, 1.0)
        lo = np.clip((110.0 - lum) / 110.0, 0.0, 1.0)
        arr[:, :, 0] += hi[:, :, 0] * 5.0 - lo[:, :, 0] * 2.5
        arr[:, :, 2] += lo[:, :, 0] * 3.0 - hi[:, :, 0] * 4.5
        # Vignette + optional darkening for text legibility
        if arr.shape[0] == H and arr.shape[1] == W:
            arr = arr * self.vig_mask * darken
            if grain:
                shift_y = (frame_idx * 73) % H
                shift_x = (frame_idx * 137) % W
                g = np.roll(np.roll(self.grain_tile, shift_y, axis=0), shift_x, axis=1)
                arr += g[:, :, None]
        else:
            arr = arr * darken
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def cover_crop(im: Image.Image, target_w: int, target_h: int, zoom: float = 1.0) -> Image.Image:
    sw, sh = im.size
    target_ar = target_w / float(target_h)
    src_ar = sw / float(sh)
    if src_ar > target_ar:
        crop_h = sh / zoom
        crop_w = crop_h * target_ar
    else:
        crop_w = sw / zoom
        crop_h = crop_w / target_ar
    x0 = (sw - crop_w) * 0.5
    y0 = (sh - crop_h) * 0.5
    return im.crop((int(x0), int(y0), int(x0 + crop_w), int(y0 + crop_h))).resize(
        (target_w, target_h), Image.Resampling.BILINEAR
    )


def ken_burns_zoom(im: Image.Image, progress: float, z0: float = 1.0, z1: float = 1.06) -> Image.Image:
    z = z0 + (z1 - z0) * ease_in_out_cubic(progress)
    return cover_crop(im, W, H, zoom=z)


def draw_rounded_shadow_rect(base: Image.Image, box, radius: int, fill, shadow_alpha: int = 90,
                             shadow_offset=(0, 10), blur=18, outline=None, outline_w=0):
    x0, y0, x1, y1 = [int(v) for v in box]
    pad = blur + 24
    ov = Image.new("RGBA", (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle(
        [pad + shadow_offset[0], pad + shadow_offset[1],
         pad + (x1 - x0) + shadow_offset[0], pad + (y1 - y0) + shadow_offset[1]],
        radius=radius, fill=(0, 0, 0, shadow_alpha),
    )
    ov = ov.filter(ImageFilter.GaussianBlur(blur))
    d2 = ImageDraw.Draw(ov)
    d2.rounded_rectangle([pad, pad, pad + (x1 - x0), pad + (y1 - y0)], radius=radius, fill=fill,
                         outline=outline, width=outline_w)
    base.paste(ov, (x0 - pad, y0 - pad), ov)


class EditorialRenderer:
    def __init__(self, cues_payload: dict):
        self.fonts = FontBank()
        self.media = MediaCache()
        self.cues = cues_payload.get("cues", [])
        self.highlights = set(HIGHLIGHT_WORDS)
        self._static_cache = {}
        self._dot_grid_coords = self._build_dot_coords()

    def _build_dot_coords(self):
        # 20 columns x 14 rows = 280 + 1 centered solitary highlight = 281 IMs
        cols, rows = 20, 14
        dx, dy = 66, 37
        x_start = W * 0.5 - (cols - 1) * dx * 0.5
        y_start = 228
        pts = []
        for r in range(rows):
            for c in range(cols):
                pts.append((x_start + c * dx, y_start + r * dy))
        # The 281st dot — solitary spotlight right below the grid center
        pts.append((W * 0.5, y_start + rows * dy + 22))
        return pts

    def _chapter_pill(self, im: Image.Image, chapter: str, on_cream: bool = False):
        if not chapter:
            return
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f = self.fonts.get("bold", 20)
        bb = d.textbbox((0, 0), chapter, font=f)
        tw = bb[2] - bb[0]
        x, y = 64, 48
        if on_cream:
            d.rectangle([x, y + 6, x + 28, y + 10], fill=CRIMSON + (255,))
            d.text((x + 40, y - 4), chapter, font=f, fill=INK + (210,))
        else:
            d.rounded_rectangle([x - 14, y - 10, x + tw + 56, y + 32], radius=6, fill=(14, 16, 19, 175))
            d.rectangle([x, y + 9, x + 26, y + 13], fill=GOLD_BRIGHT + (255,))
            d.text((x + 38, y - 2), chapter, font=f, fill=IVORY + (235,))
        im.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"))

    def _corner_badge(self, im: Image.Image, eyebrow: str, value: str, local_t: float):
        a = ease_out_cubic(local_t / 0.35)
        slide = int((1.0 - a) * 28)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f_eye = self.fonts.get("bold", 18)
        f_val = self.fonts.get("black", 38)
        tw = max(d.textbbox((0, 0), eyebrow, font=f_eye)[2], d.textbbox((0, 0), value, font=f_val)[2])
        x0 = 64 - slide
        y0 = 780
        bw = tw + 58
        bh = 94
        alpha_bg = int(218 * a)
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=8, fill=(16, 18, 22, alpha_bg))
        d.rectangle([x0, y0 + 14, x0 + 6, y0 + bh - 14], fill=GOLD_BRIGHT + (int(255 * a),))
        d.text((x0 + 26, y0 + 14), eyebrow, font=f_eye, fill=SLATE_LIGHT + (int(255 * a),))
        d.text((x0 + 26, y0 + 38), value, font=f_val, fill=IVORY + (int(255 * a),))
        im.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"))

    def _paper_frame(self) -> Image.Image:
        return Image.fromarray(self.media.paper_bg.copy())

    def _dark_frame(self) -> Image.Image:
        return Image.fromarray(self.media.dark_bg.copy())

    def _add_paper_ledger_grid(self, im: Image.Image, spacing: int = 80, alpha: int = 120):
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for gx in range(spacing, W, spacing):
            d.line([(gx, 0), (gx, H)], fill=CREAM_RULE + (alpha,), width=1)
        for gy in range(spacing, H, spacing):
            d.line([(0, gy), (W, gy)], fill=CREAM_RULE + (alpha,), width=1)
        im.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"))

    def _draw_center_text(self, d: ImageDraw.ImageDraw, cx: float, y: float, text: str, font, fill):
        bb = d.textbbox((0, 0), text, font=font)
        tw = bb[2] - bb[0]
        d.text((cx - tw * 0.5, y), text, font=font, fill=fill)

    def _draw_editorial_header(self, d: ImageDraw.ImageDraw, eyebrow: str, title: str,
                               on_cream: bool = True, y: int = 104):
        f_eye = self.fonts.get("bold", 22)
        f_tit = self.fonts.get("black", 58)
        ec = CRIMSON if on_cream else GOLD_BRIGHT
        tc = INK if on_cream else IVORY
        self._draw_center_text(d, W * 0.5, y, eyebrow, f_eye, ec)
        self._draw_center_text(d, W * 0.5, y + 32, title, f_tit, tc)

    # ── Shot renderers ────────────────────────────────────────────────────────
    def _render_clip(self, shot: dict, local_t: float, dur: float, frame_idx: int) -> Image.Image:
        src_name = shot["src"]
        src_dur = self.media.get_clip_dur(src_name)
        if dur <= src_dur - 0.08:
            t_src = local_t
        else:
            # Smooth gentle documentary slow-motion to fill exact shot length
            t_src = (local_t / max(0.01, dur)) * max(0.05, src_dur - 0.08)
        im = self.media.get_clip_frame(src_name, t_src)
        z0, z1 = shot.get("ken", (1.00, 1.05))
        im = ken_burns_zoom(im, local_t / max(0.01, dur), z0, z1)
        im = self.media.grade_film(im, frame_idx, sat=0.95)
        if "badge" in shot:
            self._corner_badge(im, shot["badge"][0], shot["badge"][1], local_t)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=False)
        return im

    def _render_photo(self, shot: dict, local_t: float, dur: float, frame_idx: int) -> Image.Image:
        raw = self.media.get_still(shot["src"])
        z0, z1 = shot.get("ken", (1.00, 1.06))
        im = ken_burns_zoom(raw, local_t / max(0.01, dur), z0, z1)
        im = self.media.grade_film(im, frame_idx, sat=0.92)
        if "badge" in shot:
            self._corner_badge(im, shot["badge"][0], shot["badge"][1], local_t)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=False)
        return im

    def _render_photo_card(self, shot: dict, local_t: float, dur: float, frame_idx: int) -> Image.Image:
        """Warm cream editorial magazine frame for smaller/featured photos."""
        im = self._paper_frame()
        self._add_paper_ledger_grid(im, spacing=90, alpha=85)
        p = ease_out_cubic(local_t / 0.50)
        raw = self.media.get_still(shot["src"])
        pw, ph = 940, 626
        photo = cover_crop(raw, pw, ph, zoom=1.00 + 0.045 * (local_t / max(0.01, dur)))
        photo = self.media.grade_film(photo, frame_idx, sat=0.95, grain=False)
        px = int((W - pw) * 0.5)
        py = int(162 + (1.0 - p) * 26)
        # Paper mat + crisp drop shadow
        draw_rounded_shadow_rect(im, [px - 22, py - 22, px + pw + 22, py + ph + 22], radius=8,
                                 fill=(252, 249, 244, 255), shadow_alpha=75, blur=24, outline=CREAM_RULE + (255,), outline_w=2)
        im.paste(photo, (px, py))
        d = ImageDraw.Draw(im)
        self._draw_center_text(d, W * 0.5, 96, shot.get("kicker", ""), self.fonts.get("bold", 22), CRIMSON)
        self._draw_center_text(d, W * 0.5, py + ph + 44, shot.get("headline", ""), self.fonts.get("black", 48), INK)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=True)
        return im

    def _render_photo_split(self, shot: dict, local_t: float, dur: float, frame_idx: int) -> Image.Image:
        im = self._dark_frame()
        p = ease_out_cubic(local_t / 0.45)
        raw = self.media.get_still(shot["src"])
        pw, ph = 660, 720
        photo = cover_crop(raw, pw, ph, zoom=1.00 + 0.04 * (local_t / max(0.01, dur)))
        photo = self.media.grade_film(photo, frame_idx, sat=0.95, grain=False)
        px = int(150 - (1.0 - p) * 32)
        py = 148
        draw_rounded_shadow_rect(im, [px - 10, py - 10, px + pw + 10, py + ph + 10], radius=10,
                                 fill=(36, 39, 45, 255), shadow_alpha=120, blur=26)
        im.paste(photo, (px, py))
        d = ImageDraw.Draw(im)
        accent = ACCENT_MAP.get(shot.get("accent", "gold"), GOLD_BRIGHT)
        tx = 920
        d.rectangle([tx, 340, tx + 90, 347], fill=accent)
        d.text((tx, 368), shot.get("eyebrow", ""), font=self.fonts.get("bold", 26), fill=SLATE_LIGHT)
        d.text((tx, 412), shot.get("big", ""), font=self.fonts.get("black", 148), fill=IVORY)
        d.text((tx, 588), shot.get("sub", ""), font=self.fonts.get("xbold", 30), fill=accent)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=False)
        return im

    def _render_title_hook(self, shot: dict, local_t: float, dur: float, frame_idx: int) -> Image.Image:
        src_dur = self.media.get_clip_dur(shot["src"])
        t_src = (local_t / max(0.01, dur)) * max(0.05, src_dur - 0.1)
        bg = self.media.get_clip_frame(shot["src"], t_src)
        bg = ken_burns_zoom(bg, local_t / max(0.01, dur), 1.02, 1.10)
        bg = self.media.grade_film(bg, frame_idx, sat=0.55, darken=0.40)
        bg = bg.filter(ImageFilter.GaussianBlur(1.5))
        d = ImageDraw.Draw(bg)
        p = ease_out_cubic(local_t / 0.55)
        lw = int(160 * p)
        cx = W * 0.5
        d.rectangle([cx - lw, 355, cx + lw, 361], fill=GOLD_BRIGHT)
        self._draw_center_text(d, cx, 392, shot["line1"], self.fonts.get("xbold", 64), IVORY)
        self._draw_center_text(d, cx, 474, shot["line2"], self.fonts.get("black", 92), IVORY)
        self._draw_center_text(d, cx, 616, "THE MATHEMATICS OF THE 2500 GAP", self.fonts.get("bold", 26), GOLD_BRIGHT)
        d.rectangle([cx - lw, 676, cx + lw, 681], fill=(245, 241, 234))
        return bg

    def _render_gm_requirements(self, shot: dict, local_t: float, dur: float, timeline_t: float) -> Image.Image:
        im = self._paper_frame()
        self._add_paper_ledger_grid(im, spacing=80, alpha=90)
        d = ImageDraw.Draw(im)
        self._draw_editorial_header(d, "FIDE TITLE REGULATIONS", "TWO SEPARATE HURDLES", on_cream=True, y=96)

        phase = shot["phase"]
        # Use absolute narration time, not scene-entry time (the scene starts
        # earlier, and cross-dissolves may pre-roll it). Land on 2500 during
        # the spoken "rating of 2500" cue, then keep it visible.
        start = shot.get("counter_start", shot["start"])
        end = shot.get("counter_end", start + 1.45)
        p_bar = ease_in_out_cubic((timeline_t - start) / max(0.01, end - start))
        p_norm = ease_out_cubic(local_t / 0.50) if phase == "norms" else 0.0

        # Card 1: Rating 2500
        c1 = [130, 275, 920, 775]
        draw_rounded_shadow_rect(im, c1, radius=14, fill=(252, 249, 244, 255),
                                 shadow_alpha=55, blur=20, outline=CREAM_RULE + (255,), outline_w=2)
        d = ImageDraw.Draw(im)
        d.text((185, 315), "REQUIREMENT 01", font=self.fonts.get("bold", 22), fill=CRIMSON)
        d.text((185, 355), "FIDE CLASSICAL", font=self.fonts.get("xbold", 34), fill=INK)
        val_now = int(round(2500 * p_bar))
        d.text((185, 412), str(val_now), font=self.fonts.get("black", 136), fill=EMERALD)
        # Progress bar
        bx0, by0, bx1, by1 = 185, 595, 865, 642
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=10, fill=(228, 222, 210))
        fill_w = int((bx1 - bx0) * p_bar)
        if fill_w > 0:
            d.rounded_rectangle([bx0, by0, bx0 + fill_w, by1], radius=min(10, fill_w // 2), fill=EMERALD)
        d.text((185, 668), "Published classical standard rating", font=self.fonts.get("bold", 24), fill=SLATE)
        d.text((185, 704), "Blitz & Rapid ratings do NOT count", font=self.fonts.get("bold", 22), fill=SLATE)

        # Card 2: 3 GM Norms
        c2 = [1000, 275, 1790, 775]
        draw_rounded_shadow_rect(im, c2, radius=14, fill=(252, 249, 244, 255),
                                 shadow_alpha=55, blur=20, outline=CREAM_RULE + (255,), outline_w=2)
        d = ImageDraw.Draw(im)
        d.text((1055, 315), "REQUIREMENT 02", font=self.fonts.get("bold", 22), fill=CRIMSON)
        d.text((1055, 355), "TOURNAMENT NORMS", font=self.fonts.get("xbold", 34), fill=INK)
        for i in range(3):
            cx = 1175 + i * 215
            cy = 530
            rad = 80
            active = p_norm > i * 0.28
            col = GOLD if active else (216, 210, 198)
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=col, outline=INK if active else SLATE_LIGHT, width=4)
            self._draw_center_text(d, cx, cy - 26, f"#{i + 1}", self.fonts.get("black", 46), INK if active else SLATE)
        d.text((1055, 668), "3 separate qualifying tournaments", font=self.fonts.get("bold", 24), fill=SLATE)
        d.text((1055, 704), "2600+ TPR · Internationally diverse field", font=self.fonts.get("bold", 22), fill=SLATE)

        self._chapter_pill(im, shot.get("chapter", ""), on_cream=True)
        return im

    def _render_profile_card(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        im = self._dark_frame()
        p = ease_out_cubic(local_t / 0.50)
        # Cutout portrait smoothly feathered onto left side of matte dark card
        raw = self.media.get_still(shot["src"])
        ph = 690
        pw = int(raw.width * ph / raw.height)
        portrait = raw.resize((pw, ph), Image.Resampling.LANCZOS)
        # Make pure black fade cleanly into charcoal card + feathered right edge
        pa = np.array(portrait, dtype=np.float32)
        bg = np.full_like(pa, CHARCOAL)
        lum = pa.mean(axis=2, keepdims=True)
        mask = np.clip((lum - 8.0) / 18.0, 0.0, 1.0)
        edge_x = np.linspace(1.0, 0.0, min(90, pw), dtype=np.float32)
        mask[:, -len(edge_x):, 0] *= edge_x[None, :]
        comp = np.clip(bg * (1.0 - mask) + pa * mask, 0, 255).astype(np.uint8)
        im.paste(Image.fromarray(comp), (int(56 - (1.0 - p) * 28), 210))

        # Right side clean FIDE dossier table
        tx = 920
        d = ImageDraw.Draw(im)
        d.rectangle([tx, 195, tx + 96, 202], fill=GOLD_BRIGHT)
        d.text((tx, 220), "FIDE PROFILE · ID 2039877", font=self.fonts.get("bold", 24), fill=SLATE_LIGHT)
        d.text((tx, 260), "LEVY ROZMAN", font=self.fonts.get("black", 76), fill=IVORY)
        d.text((tx, 355), "UNITED STATES  ·  B. 1995  ·  IM (2018)", font=self.fonts.get("bold", 24), fill=GOLD_BRIGHT)

        rows = [
            ("STANDARD (DEC 2026)", "2318", CRIMSON),
            ("RAPID RATING", "2319", IVORY),
            ("BLITZ RATING", "2354", IVORY),
            ("ALL-TIME PEAK (AUG 2018)", "2421", GOLD_BRIGHT),
            ("GM REQUIREMENT", "2500", EMERALD),
        ]
        y = 438
        for i, (lbl, val, vc) in enumerate(rows):
            rp = ease_out_cubic((local_t - i * 0.14) / 0.38)
            if rp <= 0.01:
                continue
            d.line([(tx, y + 66), (1790, y + 66)], fill=(48, 52, 58), width=2)
            d.text((tx, y + 18), lbl, font=self.fonts.get("bold", 25), fill=SLATE_LIGHT)
            f_v = self.fonts.get("black", 46)
            vw = d.textbbox((0, 0), val, font=f_v)[2]
            d.text((1786 - vw, y + 4), val, font=f_v, fill=vc)
            y += 78

        self._chapter_pill(im, shot.get("chapter", ""), on_cream=False)
        return im

    def _render_rating_scale(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        """Crisp animated horizontal FIDE Elo ruler (2200 -> 2550)."""
        im = self._paper_frame()
        self._add_paper_ledger_grid(im, spacing=80, alpha=85)
        d = ImageDraw.Draw(im)
        phase = shot["phase"]

        titles = {
            "gap_182": ("DECEMBER 2026 FIDE RATING", "182 POINTS TO GRANDMASTER"),
            "peak_2421": ("HISTORICAL PEAK · AUGUST 2018", "PEAK RATING: 2421 (AGE 22)"),
            "gap_79": ("EVEN AT HIS ABSOLUTE PEAK", "STILL 79 POINTS SHORT"),
        }
        ey, ti = titles[phase]
        self._draw_editorial_header(d, ey, ti, on_cream=True, y=100)

        x0, x1 = 180, 1740
        ay = 560
        lo, hi = 2200, 2550

        def rx(val: float) -> float:
            return x0 + (val - lo) / float(hi - lo) * (x1 - x0)

        # Ruler track
        d.rounded_rectangle([x0, ay - 8, x1, ay + 8], radius=8, fill=(214, 206, 192))
        for tick in range(2200, 2551, 50):
            tx = rx(tick)
            d.line([(tx, ay - 22), (tx, ay + 22)], fill=SLATE, width=3)
            self._draw_center_text(d, tx, ay + 36, str(tick), self.fonts.get("bold", 26), SLATE)

        x_2318 = rx(2318)
        x_2421 = rx(2421)
        x_2500 = rx(2500)

        # 2500 GM target vertical pillar
        d.line([(x_2500, 290), (x_2500, ay + 28)], fill=EMERALD, width=6)
        d.rounded_rectangle([x_2500 - 110, 240, x_2500 + 110, 306], radius=8, fill=EMERALD)
        self._draw_center_text(d, x_2500, 254, "GM · 2500", self.fonts.get("black", 32), IVORY)

        # Current 2318 marker
        p_a = ease_out_cubic(local_t / 0.85) if phase == "gap_182" else 1.0
        d.ellipse([x_2318 - 18, ay - 18, x_2318 + 18, ay + 18], fill=INK, outline=CREAM, width=5)
        self._draw_center_text(d, x_2318, ay + 96, "2318", self.fonts.get("black", 52), INK)
        self._draw_center_text(d, x_2318, ay + 156, "DEC 2026", self.fonts.get("bold", 22), SLATE)

        # Expanding +182 bracket
        if phase == "gap_182":
            bx_end = x_2318 + (x_2500 - x_2318) * p_a
            d.rounded_rectangle([x_2318, ay - 14, bx_end, ay + 14], radius=6, fill=CRIMSON)
            d.line([(x_2318, 420), (x_2318, ay - 30)], fill=CRIMSON, width=3)
            d.line([(x_2318, 420), (bx_end, 420)], fill=CRIMSON, width=5)
            if p_a > 0.45:
                self._draw_center_text(d, (x_2318 + x_2500) * 0.5, 344, "+182 PTS", self.fonts.get("black", 68), CRIMSON)
        else:
            # Muted 182 background span
            d.rounded_rectangle([x_2318, ay - 10, x_2500, ay + 10], radius=5, fill=(214, 178, 173))
            p_pk = ease_out_cubic(local_t / 0.75) if phase == "peak_2421" else 1.0
            # Peak 2421 marker drops in
            drop_y = int(ay - (1.0 - p_pk) * 140)
            d.ellipse([x_2421 - 20, drop_y - 20, x_2421 + 20, drop_y + 20], fill=GOLD, outline=INK, width=4)
            self._draw_center_text(d, x_2421, ay + 96, "2421", self.fonts.get("black", 52), GOLD)
            self._draw_center_text(d, x_2421, ay + 156, "PEAK · 2018", self.fonts.get("bold", 22), SLATE)
            if phase == "gap_79":
                pg = ease_out_cubic(local_t / 0.70)
                ge = x_2421 + (x_2500 - x_2421) * pg
                d.rounded_rectangle([x_2421, ay - 14, ge, ay + 14], radius=6, fill=CRIMSON)
                d.line([(x_2421, 415), (x_2421, ay - 30)], fill=CRIMSON, width=4)
                d.line([(x_2421, 415), (ge, 415)], fill=CRIMSON, width=6)
                self._draw_center_text(d, (x_2421 + x_2500) * 0.5, 336, "79 PTS SHORT", self.fonts.get("black", 54), CRIMSON)

        self._chapter_pill(im, shot.get("chapter", ""), on_cream=True)
        return im

    def _render_math_projection(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        """Clean linear projection chart (2026->2046, 2300->2540)."""
        im = self._paper_frame()
        self._add_paper_ledger_grid(im, spacing=80, alpha=70)
        d = ImageDraw.Draw(im)
        phase = shot["phase"]
        self._draw_editorial_header(d, "LINEAR RATING CALCULATOR", "HOW LONG TO REACH 2500?", on_cream=True, y=88)

        # Plot box
        gx0, gy0, gx1, gy1 = 230, 260, 1730, 790
        draw_rounded_shadow_rect(im, [gx0 - 40, gy0 - 25, gx1 + 40, gy1 + 58], radius=14,
                                 fill=(252, 249, 244, 255), shadow_alpha=45, blur=18,
                                 outline=CREAM_RULE + (255,), outline_w=2)
        d = ImageDraw.Draw(im)

        yr_min, yr_max = 2026, 2046
        r_min, r_max = 2300, 2530

        def px(yr): return gx0 + (yr - yr_min) / float(yr_max - yr_min) * (gx1 - gx0)
        def py(rt): return gy1 - (rt - r_min) / float(r_max - r_min) * (gy1 - gy0)

        # Grid & labels
        for rt in (2300, 2350, 2400, 2450, 2500):
            yy = py(rt)
            col = EMERALD if rt == 2500 else CREAM_RULE
            w = 4 if rt == 2500 else 2
            d.line([(gx0, yy), (gx1, yy)], fill=col, width=w)
            d.text((gx0 - 94, yy - 16), str(rt), font=self.fonts.get("bold", 24), fill=EMERALD if rt == 2500 else SLATE)
        d.text((gx0 + 18, py(2500) - 38), "GM TARGET · 2500", font=self.fonts.get("black", 22), fill=EMERALD)

        for yr in range(2026, 2047, 4):
            xx = px(yr)
            d.line([(xx, gy0), (xx, gy1)], fill=(232, 226, 215), width=2)
            self._draw_center_text(d, xx, gy1 + 14, str(yr), self.fonts.get("bold", 23), SLATE)

        # Fast line (+20/yr -> 9.1 yrs -> 2035.1)
        p_fast = ease_out_cubic(local_t / 1.8) if phase == "fast_draw" else 1.0
        end_yr_f = 2026 + 9.1 * p_fast
        d.line([(px(2026), py(2318)), (px(end_yr_f), py(2318 + 20 * 9.1 * p_fast))], fill=GOLD, width=10)
        d.ellipse([px(2026) - 11, py(2318) - 11, px(2026) + 11, py(2318) + 11], fill=INK)
        if p_fast > 0.90:
            ex, ey = px(2035.1), py(2500)
            d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill=GOLD, outline=INK, width=4)
            d.rounded_rectangle([ex - 125, ey - 98, ex + 125, ey - 28], radius=8, fill=INK)
            self._draw_center_text(d, ex, ey - 82, "+20/YR · 9.1 YRS", self.fonts.get("xbold", 24), GOLD_BRIGHT)

        # Slow line (+10/yr -> 18.2 yrs -> 2044.2)
        if phase == "slow_done":
            p_slow = ease_out_cubic(local_t / 1.6)
            end_yr_s = 2026 + 18.2 * p_slow
            d.line([(px(2026), py(2318)), (px(end_yr_s), py(2318 + 10 * 18.2 * p_slow))], fill=CRIMSON, width=10)
            if p_slow > 0.85:
                ex, ey = px(2044.2), py(2500)
                d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill=CRIMSON, outline=INK, width=4)
                d.rounded_rectangle([ex - 135, ey - 98, ex + 135, ey - 28], radius=8, fill=CRIMSON)
                self._draw_center_text(d, ex, ey - 82, "+10/YR · 18.2 YRS", self.fonts.get("xbold", 24), IVORY)

        self._draw_center_text(d, W * 0.5, gy1 + 78,
                               "Simple arithmetic scenario — assumes uninterrupted annual rating gains",
                               self.fonts.get("bold", 22), SLATE)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=True)
        return im

    def _render_norms_checklist(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        im = self._paper_frame()
        self._add_paper_ledger_grid(im, spacing=80, alpha=85)
        d = ImageDraw.Draw(im)
        self._draw_editorial_header(d, "THE SECOND INDEPENDENT HURDLE", "THREE GRANDMASTER NORMS", on_cream=True, y=96)

        cards = [
            ("NORM 01", "2600+ TPR", "Qualifying 9+ rd event"),
            ("NORM 02", "2600+ TPR", "Separate event #2"),
            ("NORM 03", "2600+ TPR", "Separate event #3"),
        ]
        for i, (t1, t2, t3) in enumerate(cards):
            x0 = 175 + i * 545
            y0 = 290
            draw_rounded_shadow_rect(im, [x0, y0, x0 + 480, y0 + 455], radius=14,
                                     fill=(252, 249, 244, 255), shadow_alpha=55, blur=20,
                                     outline=CREAM_RULE + (255,), outline_w=2)
            d = ImageDraw.Draw(im)
            cx = x0 + 240
            d.ellipse([cx - 72, y0 + 52, cx + 72, y0 + 196], fill=(238, 233, 222), outline=SLATE_LIGHT, width=4)
            self._draw_center_text(d, cx, y0 + 96, "—", self.fonts.get("black", 52), SLATE)
            self._draw_center_text(d, cx, y0 + 236, t1, self.fonts.get("black", 42), INK)
            self._draw_center_text(d, cx, y0 + 300, t2, self.fonts.get("xbold", 28), CRIMSON)
            self._draw_center_text(d, cx, y0 + 356, t3, self.fonts.get("bold", 23), SLATE)

        if shot["phase"] == "stamped":
            sp = ease_out_back(local_t / 0.28)
            stamp = Image.new("RGBA", (860, 170), (0, 0, 0, 0))
            sd = ImageDraw.Draw(stamp)
            sd.rounded_rectangle([12, 12, 848, 158], radius=12, fill=(242, 237, 228, 235), outline=CRIMSON + (255,), width=11)
            self._draw_center_text(sd, 430, 42, "2500  ≠  AUTOMATIC GM", self.fonts.get("black", 54), CRIMSON + (255,))
            sc = 1.18 - 0.18 * sp
            stamp = stamp.resize((int(860 * sc), int(170 * sc)), Image.Resampling.LANCZOS).rotate(6, expand=True, resample=Image.Resampling.BICUBIC)
            im.paste(stamp, (int((W - stamp.width) * 0.5), int((H - stamp.height) * 0.5 - 20)), stamp)

        self._chapter_pill(im, shot.get("chapter", ""), on_cream=True)
        return im

    def _render_cohort_funnel(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        im = self._dark_frame()
        d = ImageDraw.Draw(im)
        self._draw_editorial_header(d, "CHESS.COM COHORT ANALYSIS (CITED IN SCRIPT)", "COMPARABLE PLAYERS", on_cream=False, y=110)

        steps = [
            ("281", "INTERNATIONAL MASTERS", True),
            ("28–32", "YEARS OLD", shot["phase"] in ("age", "elo")),
            ("2280–2370", "CLASSICAL RATING", shot["phase"] == "elo"),
            ("5 YRS", "FOLLOW-UP WINDOW", shot["phase"] == "elo"),
        ]
        for i, (big, sub, on) in enumerate(steps):
            x0 = 155 + i * 410
            y0 = 325
            bw, bh = 375, 385
            fill = (28, 32, 38, 255) if on else (20, 22, 26, 200)
            outl = GOLD_BRIGHT + (220,) if on else (52, 56, 62, 180)
            draw_rounded_shadow_rect(im, [x0, y0, x0 + bw, y0 + bh], radius=14, fill=fill,
                                     shadow_alpha=100, blur=20, outline=outl, outline_w=3 if on else 1)
            d = ImageDraw.Draw(im)
            cx = x0 + bw * 0.5
            self._draw_center_text(d, cx, y0 + 100, big, self.fonts.get("black", 62 if len(big) <= 5 else 50),
                                   IVORY if on else (75, 80, 88))
            self._draw_center_text(d, cx, y0 + 215, sub, self.fonts.get("bold", 22),
                                   GOLD_BRIGHT if on else (70, 75, 82))
            if on:
                d.rectangle([cx - 34, y0 + 265, cx + 34, y0 + 271], fill=GOLD_BRIGHT)

        self._draw_center_text(d, W * 0.5, 800,
                               "*Figure supplied in user script; original Chess.com cohort source unverified.",
                               self.fonts.get("bold", 21), SLATE_LIGHT)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=False)
        return im

    def _render_dot_grid_281(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        """SIGNATURE SHOT: 281 dots (280 muted charcoal + 1 lone warm gold circle)."""
        im = self._dark_frame()
        d = ImageDraw.Draw(im)
        phase = shot["phase"]
        if phase == "fill":
            self._draw_editorial_header(d, "281 INTERNATIONAL MASTERS · 5-YEAR WINDOW", "HOW MANY BECAME GM?", on_cream=False, y=82)
            p = ease_out_cubic(local_t / max(0.8, dur * 0.65))
            shown = int(round(281 * p))
            for i, (cx, cy) in enumerate(self._dot_grid_coords):
                if i >= shown:
                    break
                r = 12
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(92, 100, 112))
            self._draw_center_text(d, W * 0.5, 878, f"{shown} / 281 PLAYERS", self.fonts.get("black", 30), SLATE_LIGHT)
        else:
            self._draw_editorial_header(d, "281 SIMILAR INTERNATIONAL MASTERS*", "JUST ONE.", on_cream=False, y=82)
            p = ease_out_cubic(local_t / 0.45)
            for i, (cx, cy) in enumerate(self._dot_grid_coords):
                if i < 280:
                    r = 11
                    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(56, 61, 68))
                else:
                    # Single glowing warm gold dot with gentle concentric ring (clean, NOT neon!)
                    ring_r = int(24 + 28 * ((local_t * 0.9) % 1.0))
                    ring_a = int(170 * (1.0 - ((local_t * 0.9) % 1.0)))
                    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    od = ImageDraw.Draw(ov)
                    od.ellipse([cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r],
                               outline=GOLD_BRIGHT + (ring_a,), width=4)
                    r = int(14 + 6 * p)
                    od.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD_BRIGHT + (255,), outline=IVORY + (255,), width=3)
                    im.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"))
                    d = ImageDraw.Draw(im)
            self._draw_center_text(d, W * 0.5, 878, "1 OUT OF 281  ·  280 DID NOT*", self.fonts.get("xbold", 26), GOLD_BRIGHT)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=False)
        return im

    def _render_big_stat_slam(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        im = self._dark_frame()
        d = ImageDraw.Draw(im)
        p = ease_out_back(local_t / 0.34)
        sc = 0.92 + 0.08 * p
        accent = ACCENT_MAP.get(shot.get("accent", "gold"), GOLD_BRIGHT)
        val = shot["value"]
        fsize = int(228 * sc)
        f_big = self.fonts.get("black", fsize)
        bb = d.textbbox((0, 0), val, font=f_big)
        while (bb[2] - bb[0]) > 1580 and fsize > 80:
            fsize -= 12
            f_big = self.fonts.get("black", fsize)
            bb = d.textbbox((0, 0), val, font=f_big)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        cx = W * 0.5
        rw = int(130 * ease_out_cubic(local_t / 0.45))
        d.rectangle([cx - rw, 290, cx + rw, 297], fill=accent)
        d.text((cx - tw * 0.5, 455 - th * 0.5 - bb[1]), val, font=f_big, fill=IVORY)
        self._draw_center_text(d, cx, 616, shot["label"], self.fonts.get("xbold", 38), accent)
        if shot.get("sub"):
            self._draw_center_text(d, cx, 682, shot["sub"], self.fonts.get("bold", 24), SLATE_LIGHT)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=False)
        return im

    def _render_nuance_split(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        im = self._paper_frame()
        self._add_paper_ledger_grid(im, spacing=80, alpha=85)
        d = ImageDraw.Draw(im)
        self._draw_editorial_header(d, "STATISTICAL CONTEXT", "POPULATION  ≠  INDIVIDUAL", on_cream=True, y=96)

        draw_rounded_shadow_rect(im, [150, 290, 915, 790], radius=14, fill=(252, 249, 244, 255),
                                 shadow_alpha=50, blur=20, outline=CREAM_RULE + (255,), outline_w=2)
        draw_rounded_shadow_rect(im, [1005, 290, 1770, 790], radius=14, fill=CHARCOAL_2 + (255,),
                                 shadow_alpha=75, blur=22, outline=GOLD + (200,), outline_w=2)
        d = ImageDraw.Draw(im)
        d.text((210, 340), "COHORT BASELINE", font=self.fonts.get("bold", 22), fill=SLATE)
        d.text((210, 382), "281 PLAYERS", font=self.fonts.get("black", 50), fill=INK)
        for i, line in enumerate(["• Historical group average", "• Ages 28–32 snapshot", "• Broad Elo band 2280–2370", "• Cannot predict one person"]):
            d.text((210, 480 + i * 62), line, font=self.fonts.get("bold", 28), fill=INK)

        d.text((1065, 340), "ONE INDIVIDUAL", font=self.fonts.get("bold", 22), fill=GOLD_BRIGHT)
        d.text((1065, 382), "LEVY ROZMAN", font=self.fonts.get("black", 50), fill=IVORY)
        for i, line in enumerate(["• World-class coaching access", "• Full-time chess career", "• Peak rating 2421 (2018)", "• Unique motivation & time"]):
            d.text((1065, 480 + i * 62), line, font=self.fonts.get("bold", 28), fill=IVORY)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=True)
        return im

    def _render_interview_quote(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        im = self._paper_frame()
        self._add_paper_ledger_grid(im, spacing=90, alpha=60)
        p = ease_out_cubic(local_t / 0.50)
        y_off = int((1.0 - p) * 26)
        card = [180, 175 + y_off, 1740, 815 + y_off]
        draw_rounded_shadow_rect(im, card, radius=10, fill=(254, 252, 247, 255),
                                 shadow_alpha=68, blur=26, outline=CREAM_RULE + (255,), outline_w=2)
        d = ImageDraw.Draw(im)
        # Editorial newspaper masthead
        d.rectangle([260, 245 + y_off, 1660, 251 + y_off], fill=INK)
        d.text((260, 266 + y_off), "EL MUNDO  ·  INTERVIEW", font=self.fonts.get("black", 26), fill=INK)
        dt = "OCTOBER 20, 2026"
        dtw = d.textbbox((0, 0), dt, font=self.fonts.get("bold", 24))[2]
        d.text((1660 - dtw, 268 + y_off), dt, font=self.fonts.get("bold", 24), fill=CRIMSON)
        d.line([(260, 312 + y_off), (1660, 312 + y_off)], fill=CREAM_RULE, width=2)

        d.text((254, 344 + y_off), "“", font=self.fonts.get("black", 104), fill=GOLD)
        qf = self.fonts.get("black", 62)
        qtxt = "I probably will never be a GM."
        while d.textbbox((0, 0), qtxt, font=qf)[2] > 1280 and qf.size > 36:
            qf = self.fonts.get("black", qf.size - 4)
        d.text((344, 378 + y_off), qtxt, font=qf, fill=INK)
        d.text((344, 492 + y_off), "Young people have a lot of energy…", font=self.fonts.get("bold", 38), fill=SLATE)
        d.text((344, 548 + y_off), "How can I compete against them?", font=self.fonts.get("bold", 38), fill=SLATE)
        d.rectangle([344, 636 + y_off, 444, 642 + y_off], fill=CRIMSON)
        d.text((344, 660 + y_off), "— IM LEVY ROZMAN", font=self.fonts.get("xbold", 30), fill=INK)
        d.text((344, 706 + y_off), "Source: El Mundo, Oct 20, 2026", font=self.fonts.get("bold", 21), fill=SLATE)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=True)
        return im

    def _render_verdict_scorecard(self, shot: dict, local_t: float, dur: float) -> Image.Image:
        im = self._dark_frame()
        d = ImageDraw.Draw(im)
        self._draw_editorial_header(d, "MATHEMATICAL ASSESSMENT", "FINAL VERDICT", on_cream=False, y=82)
        phase = shot["phase"]
        rows = [
            ("MATHEMATICALLY POSSIBLE?", "YES", EMERALD, True),
            ("RATING GAP REMAINING", "+182 PTS", CRIMSON, phase in ("factors", "final")),
            ("GM NORMS REQUIRED", "NORM TOTAL", CRIMSON, phase in ("factors", "final")),
            ("PERSONAL PROBABILITY", "UNKNOWN", GOLD_BRIGHT, phase in ("factors", "final")),
        ]
        y = 262
        for lbl, val, vc, show in rows:
            draw_rounded_shadow_rect(im, [260, y, 1660, y + 102], radius=10,
                                     fill=(27, 30, 35, 255) if show else (20, 22, 26, 180),
                                     shadow_alpha=65, blur=14,
                                     outline=(52, 56, 62, 255) if show else (34, 37, 42, 180), outline_w=2)
            d = ImageDraw.Draw(im)
            d.text((312, y + 32), lbl, font=self.fonts.get("bold", 30), fill=IVORY if show else (70, 75, 82))
            if show:
                fv = self.fonts.get("black", 46)
                vw = d.textbbox((0, 0), val, font=fv)[2]
                d.text((1608 - vw, y + 22), val, font=fv, fill=vc)
            y += 120

        if phase == "final":
            p = ease_out_back(local_t / 0.30)
            sc = 0.94 + 0.06 * p
            bw, bh = int(1240 * sc), int(96 * sc)
            x0, y0 = (W - bw) // 2, 765
            draw_rounded_shadow_rect(im, [x0, y0, x0 + bw, y0 + bh], radius=10,
                                     fill=CRIMSON + (255,), shadow_alpha=120, blur=20)
            d = ImageDraw.Draw(im)
            self._draw_center_text(d, W * 0.5, y0 + 24, "DIFFICULT PATH · NO PRECISE ODDS",
                                   self.fonts.get("black", int(42 * sc)), IVORY)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=False)
        return im

    def _render_outro_irony(self, shot: dict, local_t: float, dur: float, frame_idx: int) -> Image.Image:
        im = self._paper_frame()
        self._add_paper_ledger_grid(im, spacing=90, alpha=70)
        raw = self.media.get_still(shot["src"])
        pw, ph = 640, 427
        photo = cover_crop(raw, pw, ph, zoom=1.00 + 0.05 * (local_t / max(0.01, dur)))
        photo = self.media.grade_film(photo, frame_idx, sat=0.95, grain=False)
        px, py = 140, 270
        draw_rounded_shadow_rect(im, [px - 18, py - 18, px + pw + 18, py + ph + 18], radius=8,
                                 fill=(252, 249, 244, 255), shadow_alpha=70, blur=22, outline=CREAM_RULE + (255,), outline_w=2)
        im.paste(photo, (px, py))
        d = ImageDraw.Draw(im)
        tx = 870
        d.text((tx, 250), "THE IRONY", font=self.fonts.get("bold", 24), fill=CRIMSON)
        d.text((tx, 294), "8.2M+", font=self.fonts.get("black", 118), fill=INK)
        d.text((tx, 424), "YOUTUBE SUBSCRIBERS", font=self.fonts.get("xbold", 30), fill=SLATE)
        d.rectangle([tx, 488, tx + 640, 492], fill=CREAM_RULE)
        d.text((tx, 520), "STILL AN INTERNATIONAL MASTER", font=self.fonts.get("black", 38), fill=(158, 108, 18))
        d.text((tx, 582), "One of chess's greatest teachers", font=self.fonts.get("bold", 30), fill=INK)
        d.text((tx, 624), "may never hold its highest title.", font=self.fonts.get("bold", 30), fill=INK)
        self._chapter_pill(im, shot.get("chapter", ""), on_cream=True)
        return im

    def _draw_editorial_motif(self, im, title, local_t, t):
        """Small, subject-specific motion in otherwise empty explainer shots."""
        # Preserve room for headlines at the top and subtitles at the bottom.
        d = ImageDraw.Draw(im)
        cx, cy = W//2, 555 + int(5 * math.sin(local_t * .8))
        entrance = ease_out_cubic(local_t / .65)
        col = tuple(int(v * (.55 + .45*entrance)) for v in (185, 156, 100))
        dim = (93, 101, 104)
        if title in ("THE ROAD TO GRANDMASTER", "A THOUGHT EXPERIMENT", "UNCERTAINTY", "NOT A PREDICTION"):
            # Question mark stays a question: it is not a personal probability.
            f = self.fonts.get("bold", 450 + round(12*entrance))
            self._draw_center_text(d, cx, cy-300, "?", f, col)
            d.arc([cx-240,cy-220,cx+240,cy+220], 40, 140, fill=dim, width=3)
            d.arc([cx-240,cy-220,cx+240,cy+220], 220, 320, fill=dim, width=3)
        elif title in ("FIDE REQUIREMENTS", "THE EVIDENCE", "NO VERIFIED DATASET", "SOURCE UNVERIFIED", "COHORT UNCONFIRMED"):
            # An abstract document, not a purported screenshot or verified source.
            x0,y0 = cx-200,cy-180
            d.rounded_rectangle([x0,y0,x0+400,y0+360], radius=5, outline=dim, width=5)
            for i,w in enumerate((245,285,195,265)):
                reveal = ease_out_cubic((local_t-.15-i*.12)/.6)
                d.line([(x0+55,y0+88+i*52),(x0+55+int(w*reveal),y0+88+i*52)],fill=col if i==0 else dim,width=5)
            if title in ("NO VERIFIED DATASET", "SOURCE UNVERIFIED", "COHORT UNCONFIRMED"):
                self._draw_center_text(d,cx+200,cy+30,"?",self.fonts.get("bold",125),col)
        elif title == "GM PERFORMANCE":
            # A modest board diagram evokes tournament play without inventing results.
            size=360; x0=cx-size//2; y0=cy-size//2
            for row in range(4):
                for column in range(4):
                    x=x0+column*90; y=y0+row*90
                    d.rectangle([x,y,x+89,y+89],fill=(62,69,68) if (row+column)%2 else (109,105,90))
            d.rectangle([x0,y0,x0+size,y0+size],outline=col,width=3)
        elif title == "2500 ≠ AUTOMATIC GM":
            # Norms are additional requirements; do not suggest earned norms.
            for i in range(3):
                xx=cx+(i-1)*260
                d.ellipse([xx-70,cy-70,xx+70,cy+70],outline=col,width=5)
                self._draw_center_text(d,xx,cy-50,str(i+1),self.fonts.get("bold",85),col)

    def _draw_norm_pop(self, im, cx, cy, elapsed, gold):
        """Soft staggered entrance, with no placeholder before its spoken cue."""
        if elapsed <= 0:
            return
        p = ease_out_cubic(min(1.0, elapsed / .46))
        size = max(1, round(170 * (.65 + .35 * p)))
        symbol = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
        draw = ImageDraw.Draw(symbol)
        color = (*gold, round(255 * p))
        draw.ellipse((20, 20, 160, 160), outline=color, width=7)
        draw.line([(58, 90), (82, 115), (126, 63)], fill=color, width=10, joint="curve")
        symbol = symbol.resize((size, size), Image.Resampling.LANCZOS)
        im.paste(symbol, (round(cx-size/2), round(cy-size/2)), symbol)

    def _render_dark_explainer(self, shot: dict, local_t: float, dur: float, frame_idx: int, t: float) -> Image.Image:
        """Consistent dark explainer frame; short text, restrained motion."""
        bg = (15, 22, 33)
        panel = (23, 32, 44)
        gold = (214, 176, 100)
        white = (240, 238, 229)
        muted = (139, 151, 163)
        red = (184, 70, 68)
        vis = shot["visual"]
        has_media = vis in ("photo", "clip", "subscribers")
        enter = ease_out_cubic(local_t / .7)
        xoff = int((1-enter)*24)
        if has_media or vis == "quote" or shot.get("backdrop"):
            if vis == "clip" or shot.get("backdrop"):
                clip = shot.get("backdrop") or shot["src"]
                source_dur = self.media.get_clip_dur(clip)
                start = min(shot.get("offset", 0.0), max(0.0, source_dur - .2))
                # Play at source speed. Loop with a short blend rather than
                # stretching a short clip across the whole scene.
                loop_dur = max(.1, source_dur - .10)
                src_t = (start + local_t) % loop_dur
                key = ("clip-first", clip)
                if key not in self._static_cache:
                    self._static_cache[key] = self.media.get_clip_frame(clip, 0).copy()
                img = self.media.get_clip_frame(clip, src_t)
                if loop_dur > .35 and src_t > loop_dur - .18:
                    alpha = (src_t - (loop_dur - .18)) / .18
                    img = Image.blend(img, self._static_cache[key], alpha)
            else:
                img = self.media.get_still("levy_suit_skeptical.jpg" if vis == "quote" else shot["src"])
            zoom = 1.015 + 0.035 * min(1.0, local_t/max(.1,dur))
            if vis == "photo" and shot["src"] == "tournament_hall.jpg":
                # The source has a large empty ceiling. Frame the players and
                # boards rather than centering the camera on that dead space.
                sw, sh = img.size
                crop_w = sw / (1.22 + .02 * min(1.0, local_t / max(.1, dur)))
                crop_h = crop_w * H / W
                x0 = (sw-crop_w)/2
                y0 = max(0, sh-crop_h)
                img = img.crop((int(x0), int(y0), int(x0+crop_w), int(y0+crop_h))).resize((W,H), Image.Resampling.LANCZOS)
            else:
                img = cover_crop(img, W, H, zoom=zoom)
            img = self.media.grade_film(img, frame_idx, sat=.78, darken=.85, grain=False)
            # Directional shadow for readable editorial type, not a separate card.
            arr = np.asarray(img, dtype=np.float32)
            shade = np.linspace(.18, .38, W, dtype=np.float32)[None,:,None] if shot.get("backdrop") else np.linspace(.28, .82, W, dtype=np.float32)[None,:,None]
            im = Image.fromarray(np.clip(arr * shade, 0, 255).astype(np.uint8))
        else:
            # Dark, quiet texture based on a real tournament still; no animated UI chrome.
            img = cover_crop(self.media.get_still("tournament_hall.jpg"), W, H,
                             zoom=1.02 + .025*min(1.0,local_t/max(.1,dur)))
            arr = np.asarray(img, dtype=np.float32)
            tint = np.array(bg, dtype=np.float32)[None,None,:]
            im = Image.fromarray(np.clip(arr*.10 + tint*.80,0,255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        title = shot["title"]
        # Condensed editorial headings with open tracking and a restrained gold
        # accent. Keep titles centered and avoid a heavy outlined template look.
        maxw = 1450
        size = 82 if has_media else 88
        tracking = 2.5
        while size > 30:
            font = self.fonts.get("editorial", size)
            widths = [d.textlength(ch, font=font) for ch in title]
            total_width = sum(widths) + max(0, len(title)-1)*tracking
            if total_width <= maxw:
                break
            size -= 4
        x = (W-total_width)/2
        y = 195
        if vis not in ("quote", "outro"):
            entrance_t = (t-84 if vis == "norms" and t >= 84 else
                          t-172 if vis == "verdict" else local_t)
            alpha = round(255*ease_out_cubic(max(0, entrance_t)/.45))
            title_layer = Image.new("RGBA", (W,H), (0,0,0,0))
            td = ImageDraw.Draw(title_layer)
            y += round(10*(1-alpha/255))
            accent_start = title.rfind(" ")+1
            for i, ch in enumerate(title):
                color = (red if vis == "warning" else gold) if i >= accent_start else white
                td.text((x,y), ch, font=font, fill=(*color,alpha), stroke_width=1, stroke_fill=(10,14,20,alpha))
                x += widths[i]+tracking
            im.paste(title_layer, (0,0), title_layer)
            d = ImageDraw.Draw(im)
        # Moving visual element is independent of the title and updates within 5s.
        p = ease_in_out_cubic(local_t / min(2.4, max(.6,dur*.65)))
        if vis in ("counter", "bar", "gap", "gap79", "graph", "projection"):
            x0,x1,y0=290,1630,650
            d.rounded_rectangle([x0,y0,x1,y0+24], radius=12, fill=(48,57,67))
            if vis == "counter":
                # Source subtitle cue: narration begins at 22.118s; 2500 is
                # reached during the spoken rating number, not at scene entry.
                p = ease_in_out_cubic((t-spoken_time(24.238))/(spoken_time(26.2)-spoken_time(24.238)))
                value=str(round(2500*p))
            elif vis == "bar": value="2600"
            elif vis == "gap": value="+" + str(round(182*p))
            elif vis == "gap79": value=str(round(79*p))
            elif vis == "projection": value=shot.get("value", "")
            else: value=str(round(2421*p)) if "PEAK" in title else ("+10" if "+10" in title else "+20")
            if vis == "gap":
                start_fraction, end_fraction = 2318/2500, (2318+182*p)/2500
            elif vis == "gap79":
                start_fraction, end_fraction = 2421/2500, (2421+79*p)/2500
            elif vis == "graph" and "PEAK" in title:
                start_fraction, end_fraction = 0, (2421/2500)*p
            else:
                start_fraction, end_fraction = 0, p
            if end_fraction > start_fraction:
                d.rounded_rectangle([x0+int((x1-x0)*start_fraction),y0,x0+max(2,int((x1-x0)*end_fraction)),y0+24], radius=8, fill=gold)
            f=self.fonts.get("bold", 168)
            self._draw_center_text(d,W/2,370,value,f,white)
            if vis in ("gap", "gap79") or (vis == "graph" and "PEAK" in title):
                label_start = "2318" if vis == "gap" else ("2421" if vis == "gap79" else "0")
                d.text((x0, 700), label_start, font=self.fonts.get("bold", 38), fill=muted)
                label = "2500 REQUIRED"
                faxis = self.fonts.get("bold", 38)
                d.text((x1-d.textlength(label,font=faxis),700), label, font=faxis, fill=muted)
                if vis == "graph":
                    mx=x0+int((x1-x0)*end_fraction)
                    d.ellipse([mx-15,y0-15,mx+15,y0+39],fill=white)
            if vis == "counter":
                # Start only as the narrator reaches "three qualifying GM norms".
                for i in range(3):
                    self._draw_norm_pop(im, 780 + i*180, 755, t-(28.05+i*.38), gold)
        elif vis in ("norms", "cohort"):
            if vis == "norms":
                # Reuse the same smooth stagger each time norms are discussed.
                # Absolute source time keeps consecutive shots continuous.
                starts = (88.65, 89.05, 89.45) if t >= 84 else (42.68, 43.08, 43.48)
                for i, start in enumerate(starts):
                    self._draw_norm_pop(im, 660+i*300, 550, t-start, gold)
                d = ImageDraw.Draw(im)
                if t >= 84:
                    self._draw_center_text(d,W/2,685,"REQUIRED · ILLUSTRATIVE",self.fonts.get("bold",30),muted)
            else:
                for i in range(50):
                    x=390+(i%10)*125; y=395+(i//10)*75
                    col=gold if i < round(50*p) else (55,65,75)
                    d.ellipse([x-9,y-9,x+9,y+9],fill=col)
        elif vis == "photo" and title in ("2380 AVERAGE", "PERFORMANCE · FIELD · RULES"):
            # Compact, narration-led labels add context without covering the
            # subtitles or filling the scene with unrelated decoration.
            if title == "2380 AVERAGE":
                labels = (("EVENT", 36.01), ("TITLED PLAYERS", 36.85), ("FEDERATIONS", 38.30))
            else:
                labels = (("PERFORMANCE", 98.47), ("EVENT CONDITIONS", 99.32), ("OPPONENT MIX", 100.50))
            layer = Image.new("RGBA", (W,H), (0,0,0,0))
            ld = ImageDraw.Draw(layer)
            for i, (label, cue_time) in enumerate(labels):
                reveal = ease_out_cubic(max(0.0, (t-cue_time)/.38))
                if reveal <= 0:
                    continue
                cx = 500 + i * 460
                yy = 410 + int(12*(1-reveal))
                a = round(225 * reveal)
                ld.rounded_rectangle((cx-200, yy, cx+200, yy+102), radius=9,
                                     fill=(12,18,26,round(190*reveal)),
                                     outline=(214,176,100,round(145*reveal)), width=2)
                ld.rectangle((cx-170, yy+23, cx-162, yy+79), fill=(214,176,100,a))
                f = self.fonts.get("bold", 26)
                tw = ld.textlength(label, font=f)
                ld.text((cx-tw/2+8, yy+34), label, font=f, fill=(245,243,234,a))
            im.paste(layer, (0,0), layer)
            d = ImageDraw.Draw(im)
        elif title in ("WILL LEVY BE A GM?", "INTERNATIONAL MASTER", "FIDE RATING",
                       "A PLAYER’S PATH", "TRAINING · TIME · HEALTH", "EL MUNDO · OCT 2026",
                       "YOUNGER PLAYERS", "MORE THAN A TITLE"):
            # Brief, context-specific visual beats occupy the middle/lower
            # part of live footage without obscuring subtitles. Absolute source
            # cue times keep each label behind the narration, not ahead of it.
            beats = {
                "WILL LEVY BE A GM?": ((2.63,"GOTHAMCHESS"), (5.17,"CHESS EDUCATION")),
                "INTERNATIONAL MASTER": ((11.03,"THE GRANDMASTER QUESTION"),),
                "FIDE RATING": ((44.84,"DECEMBER 2026"), (47.42,"STANDARD · 2318")),
                "A PLAYER’S PATH": ((135.29,"BEYOND THE RATING"), (137.41,"TRAINING")),
                "TRAINING · TIME · HEALTH": ((139.35,"TOURNAMENTS"), (140.20,"TIME"), (141.13,"HEALTH")),
                "EL MUNDO · OCT 2026": ((155.19,"THE INTERVIEW"), (158.09,"GRANDMASTER GOAL"), (159.47,"HE SAID NO")),
                "YOUNGER PLAYERS": ((167.12,"PLAYING AT HIS BEST"), (168.88,"THE GM GOAL")),
                "MORE THAN A TITLE": ((202.72,"CHESS"), (204.40,"COMMUNITY"), (205.75,"LEGACY")),
            }[title]
            active = [(start,label) for start,label in beats if t >= start]
            if active:
                layer = Image.new("RGBA", (W,H), (0,0,0,0))
                ld = ImageDraw.Draw(layer)
                count = len(beats)
                span = min(1100, count * 340 + (count-1)*20)
                width = (span-(count-1)*20)/count
                left = (W-span)/2
                for i, (start, label) in enumerate(beats):
                    reveal = ease_out_cubic(max(0., min(1., (t-start)/.42)))
                    if reveal <= 0:
                        continue
                    x0 = left+i*(width+20)
                    y0 = 650+round(14*(1-reveal))
                    a = round(230*reveal)
                    ld.rounded_rectangle((int(x0), y0, int(x0+width), y0+84), radius=8,
                                         fill=(12,18,26,round(200*reveal)),
                                         outline=(214,176,100,round(160*reveal)), width=2)
                    ld.rectangle((int(x0+18),y0+20,int(x0+24),y0+64),fill=(214,176,100,a))
                    f = self.fonts.get("bold", 23)
                    tw = ld.textlength(label, font=f)
                    ld.text((x0+(width-tw)/2+5,y0+28), label, font=f, fill=(245,243,234,a))
                im.paste(layer,(0,0),layer)
                d = ImageDraw.Draw(im)
        elif vis == "verdict":
            rows=[("POSSIBLE", "YES"), ("RATING GAP", "+182"), ("NORMS", "REQUIRED"), ("PROBABILITY", "UNKNOWN")]
            for i,(label,value) in enumerate(rows):
                yy=360+i*105
                active=t >= spoken_time([175.598, 181.8, 186.778, 190.778][i])
                d.line([(420, yy+74), (1500, yy+74)], fill=(70,77,82), width=2)
                d.text((465,yy+19),label,font=self.fonts.get("xbold",30),fill=white if active else muted)
                f=self.fonts.get("bold",34)
                d.text((1450-d.textlength(value,font=f),yy+17),value,font=f,fill=gold if active else muted)
        elif vis == "quote":
            f = self.fonts.get("editorial",110)
            text = "“TOO OLD”"
            d.text(((W-d.textlength(text,font=f))/2,390), text, font=f, fill=white, stroke_width=3, stroke_fill=(10,14,20))
            self._draw_center_text(d,W/2,550,"LEVY ROZMAN · INTERVIEW",self.fonts.get("bold",28),gold)
        elif vis in ("warning", "graphic"):
            self._draw_editorial_motif(im, title, local_t, t)
            d = ImageDraw.Draw(im)
            if 119 <= t < 131:
                self._draw_center_text(d,W/2,390,"1 IN 281",self.fonts.get("bold",100),muted)
                d.line([(720,470),(720+int(480*p),470)],fill=red,width=9)
        elif vis == "subscribers":
            n = 8.5*ease_out_cubic(local_t/3)
            self._draw_center_text(d,W/2,485,f"{n:.1f}M+",self.fonts.get("bold",125),gold)
            self._draw_center_text(d,W/2,665,"SUBSCRIBERS · NOV 2026",self.fonts.get("bold",28),white)
        elif vis == "outro":
            self._draw_center_text(d,W/2,210,"THE GAME IS BIGGER",self.fonts.get("editorial",82),gold)
            self._draw_center_text(d,W/2,380,"SUBSCRIBE  /  WATCH NEXT",self.fonts.get("bold",48),white)
            self._draw_center_text(d,W/2,580,"SOURCES",self.fonts.get("bold",32),gold)
            self._draw_center_text(d,W/2,635,"FIDE ratings & title regulations  ·  El Mundo interview",self.fonts.get("bold",28),white)
            self._draw_center_text(d,W/2,685,"The Observer, 14 Nov 2026",self.fonts.get("bold",27),muted)
        return im

    def render_shot(self, shot: dict, t: float, frame_idx: int) -> Image.Image:
        local_t = max(0.0, t - shot["start"])
        dur = max(0.1, shot["end"] - shot["start"])
        # Update facts on the same graphic at the spoken beat, without a shot change.
        for phase_time, phase_name in shot.get("phase_changes", []):
            if t >= phase_time:
                shot = dict(shot, phase=phase_name)
                local_t = t - phase_time
        k = shot["kind"]
        if k == "dark":
            return self._render_dark_explainer(shot, local_t, dur, frame_idx, source_time(t))
        if k == "clip":
            return self._render_clip(shot, local_t, dur, frame_idx)
        if k == "photo":
            return self._render_photo(shot, local_t, dur, frame_idx)
        if k == "photo_card":
            return self._render_photo_card(shot, local_t, dur, frame_idx)
        if k == "photo_split":
            return self._render_photo_split(shot, local_t, dur, frame_idx)
        if k == "title_hook":
            return self._render_title_hook(shot, local_t, dur, frame_idx)
        if k == "gm_requirements":
            return self._render_gm_requirements(shot, local_t, dur, t)
        if k == "profile_card":
            return self._render_profile_card(shot, local_t, dur)
        if k == "rating_scale":
            return self._render_rating_scale(shot, local_t, dur)
        if k == "math_projection":
            return self._render_math_projection(shot, local_t, dur)
        if k == "norms_checklist":
            return self._render_norms_checklist(shot, local_t, dur)
        if k == "cohort_funnel":
            return self._render_cohort_funnel(shot, local_t, dur)
        if k == "dot_grid_281":
            return self._render_dot_grid_281(shot, local_t, dur)
        if k == "big_stat_slam":
            return self._render_big_stat_slam(shot, local_t, dur)
        if k == "nuance_split":
            return self._render_nuance_split(shot, local_t, dur)
        if k == "interview_quote":
            return self._render_interview_quote(shot, local_t, dur)
        if k == "verdict_scorecard":
            return self._render_verdict_scorecard(shot, local_t, dur)
        if k == "outro_irony":
            return self._render_outro_irony(shot, local_t, dur, frame_idx)
        return self._dark_frame()

    def _draw_subtitles(self, im: Image.Image, t: float):
        cue = None
        for c in self.cues:
            if c["start"] <= t <= c["end"]:
                cue = c
                break
        if cue is None:
            return im
        words = cue["text"].split()
        if not words:
            return im

        # Split neatly into <=2 balanced lines if wide
        f = self.fonts.get("xbold", 29)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        full_w = d.textbbox((0, 0), cue["text"], font=f)[2]
        if full_w <= 1320 or len(words) < 4:
            lines = [words]
        else:
            mid = len(words) // 2
            lines = [words[:mid], words[mid:]]

        line_ws = [d.textbbox((0, 0), " ".join(ln), font=f)[2] for ln in lines]
        max_lw = max(line_ws)
        lh = 38
        pad_x, pad_y = 26, 12
        box_h = len(lines) * lh + pad_y * 2
        box_w = max_lw + pad_x * 2
        bx0 = int((W - box_w) * 0.5)
        by0 = int(1024 - box_h)

        # Clean matte charcoal rounded pill (zero neon outline, zero cartoon bounce!)
        fade_in = min(1.0, (t - cue["start"]) / 0.08)
        fade_out = min(1.0, (cue["end"] - t) / 0.08)
        a = max(0.0, min(1.0, min(fade_in, fade_out)))
        d.rounded_rectangle([bx0, by0, bx0 + box_w, by0 + box_h], radius=12,
                            fill=(14, 16, 19, int(198 * a)))
        space_w = d.textbbox((0, 0), " ", font=f)[2] + 2
        for li, ln in enumerate(lines):
            # Measure exact line width with word spacing
            ws = [d.textbbox((0, 0), w, font=f)[2] for w in ln]
            total_lw = sum(ws) + space_w * (len(ln) - 1)
            cx = (W - total_lw) * 0.5
            cy = by0 + pad_y + li * lh + 2
            for w, ww in zip(ln, ws):
                clean = re.sub(r"[^a-z0-9.%]", "", w.lower())
                col = GOLD_BRIGHT if clean in self.highlights else IVORY
                d.text((cx, cy), w, font=f, fill=col + (int(255 * a),))
                cx += ww + space_w
        return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

    def render_frame(self, shots: list, frame_idx: int, total_dur: float) -> Image.Image:
        t = frame_idx / float(FPS)
        # Find active shot
        cur_idx = len(shots) - 1
        for i, sh in enumerate(shots):
            if sh["start"] <= t < sh["end"]:
                cur_idx = i
                break
        sh = shots[cur_idx]
        # Dissolve after the edit boundary, so incoming graphics never lead speech.
        im = self.render_shot(sh, t, frame_idx)
        if cur_idx > 0:
            prev = shots[cur_idx-1]
            # Leave repeated verdict updates continuous and avoid unnecessary flashes.
            same_verdict = sh.get("visual") == prev.get("visual") and sh.get("visual") in ("verdict", "norms")
            blend_dur = min(.22, (sh["end"]-sh["start"])*.15)
            elapsed = t - sh["start"]
            if not same_verdict and 0 <= elapsed < blend_dur:
                old = self.render_shot(prev, max(prev["start"], prev["end"] - 1/FPS), frame_idx)
                im = Image.blend(old, im, ease_in_out_cubic(elapsed / blend_dur))

        # Introduce the real Levy portrait as his name is spoken (about 0.27s).
        # Center it below the heading, reaching the subtitle area.
        if .27 <= t < 3.02:
            key = "intro-levy-cutout"
            if key not in self._static_cache:
                portrait = Image.open(os.path.join(STILLS_DIR, "levy_forward_clean.png")).convert("RGBA")
                portrait = portrait.crop(portrait.getchannel("A").getbbox())
                portrait.thumbnail((480, 690), Image.Resampling.LANCZOS)
                self._static_cache[key] = portrait
            portrait = self._static_cache[key]
            entrance = ease_out_back((t-.27)/.48)
            exit_fade = min(1.0, max(0.0, (3.02-t)/.30))
            scale = max(.01, .84 + .16*entrance)
            frame = portrait.resize((max(1,round(portrait.width*scale)), max(1,round(portrait.height*scale))), Image.Resampling.LANCZOS)
            if exit_fade < 1:
                frame.putalpha(frame.getchannel("A").point(lambda a: round(a*exit_fade)))
            im.paste(frame, (W//2-round(frame.width/2), 990-frame.height+round(70*(1-entrance))), frame)

        # Outro fade to black
        if sh.get("fade_out"):
            fo = float(sh["fade_out"])
            rem = sh["end"] - t
            if rem < fo:
                alpha = max(0.0, min(1.0, rem / fo))
                im = Image.blend(Image.new("RGB", (W, H), (10, 11, 13)), im, alpha)

        # Clean subtitles on top
        if not (sh.get("fade_out") and sh["end"] - t < 1.1):
            im = self._draw_subtitles(im, t)
        return im

    def close(self):
        self.media.close()


def render_chunk(cues_path: str, start_frame: int, end_frame: int, out_mp4: str,
                 crf: int = 21, preset: str = "fast"):
    t0 = time.time()
    _, shots, total_dur = build_timeline(use_ffprobe=True)
    with open(cues_path, "r", encoding="utf-8") as f:
        cues_payload = json.load(f)

    renderer = EditorialRenderer(cues_payload)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an",
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-maxrate", "3000k", "-bufsize", "6000k",
        "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
        "-g", "60", "-keyint_min", "60", "-sc_threshold", "0",
        "-movflags", "+faststart",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = end_frame - start_frame
    try:
        for i, fidx in enumerate(range(start_frame, end_frame)):
            im = renderer.render_frame(shots, fidx, total_dur)
            proc.stdin.write(im.tobytes())
            if (i + 1) % 150 == 0 or i + 1 == total:
                dt = time.time() - t0
                fps_eff = (i + 1) / max(0.01, dt)
                print(f"[RENDER] {i+1}/{total} frames ({fps_eff:.1f} fps) elapsed={dt:.1f}s", flush=True)
    finally:
        proc.stdin.close()
        rc = proc.wait()
        renderer.close()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with code {rc}")
    print(f"[RENDER] Wrote {out_mp4} ({os.path.getsize(out_mp4)/1e6:.2f} MB) in {time.time()-t0:.1f}s")


def print_plan(chunks: int):
    _, shots, total_dur = build_timeline(use_ffprobe=True)
    total_frames = int(round(total_dur * FPS))
    base, rem = divmod(total_frames, chunks)
    inc = []
    cur = 0
    for i in range(chunks):
        cnt = base + (1 if i < rem else 0)
        inc.append({"index": i, "start": cur, "end": cur + cnt})
        cur += cnt
    plan = {
        "total_duration": round(total_dur, 4),
        "total_frames": total_frames,
        "shots": len(shots),
        "include": inc,
    }
    print("RENDER_PLAN=" + json.dumps(plan))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--print-plan", action="store_true")
    ap.add_argument("--chunks", type=int, default=8)
    ap.add_argument("--cues", default="")
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--end-frame", type=int, default=0)
    ap.add_argument("--out", default="")
    ap.add_argument("--crf", type=int, default=21)
    ap.add_argument("--preset", default="fast")
    args = ap.parse_args()
    if args.print_plan:
        print_plan(args.chunks)
    else:
        render_chunk(args.cues, args.start_frame, args.end_frame, args.out, crf=args.crf, preset=args.preset)
