"""
Pixel-Perfect Anime Anxiety Caption Engine:
Reproduces BOTH frame-by-frame observed caption animations:
1. `anime_anxiety_classic` (Vid 1/2/3/5/8):
   - Montserrat Black, #FCE303, crisp black stroke + drop shadow, dead-center Y=50%
   - Signature horizontal squash-and-stretch + directional horizontal motion blur pop-in!
     (scaleX 1.38 -> 1.0, scaleY 0.85 -> 1.0, blurX 18px -> 0 over 115ms)
2. `anime_anxiety_caps` (Vid 6/7):
   - Montserrat Black ALL CAPS, #FDE901, thick black stroke + shadow
   - Snappy spring scale pop-in (0.85 -> 1.07 -> 1.00 over 105ms)

Also includes `auto_chunk_script_to_cues()` to turn any plain script + audio duration (or WAV energy)
into tightly synced 1-3 word viral caption cues automatically!
"""
import os
import re
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from config import CAPTION_PRESETS
from core.easing import clamp01, ease_out_expo, spring_pop
from core.cutout import composite_bgra


class CaptionRenderer:
    def __init__(self, preset_name: str = "landscape_yellow", width: int = 1920, height: int = 1080, overrides: dict = None):
        cfg = dict(CAPTION_PRESETS.get(preset_name, CAPTION_PRESETS["landscape_yellow"]))
        if overrides:
            cfg.update(overrides)
        self.cfg = cfg
        self.w = width
        self.h = height
        self._sprite_cache = {}
        self._font_cache = {}

    def _get_font(self, size: int):
        if size not in self._font_cache:
            self._font_cache[size] = ImageFont.truetype(self.cfg["font_file"], size)
        return self._font_cache[size]

    def _render_text_sprite(self, raw_text: str, accent_color=None) -> np.ndarray:
        """Renders crisp anti-aliased BGRA glyph sprite with stroke + soft drop shadow (cached!)."""
        text = raw_text.upper() if self.cfg.get("uppercase", False) else raw_text
        col = tuple(accent_color) if accent_color else tuple(self.cfg["text_color"])
        key = (text, col)
        if key in self._sprite_cache:
            return self._sprite_cache[key]

        max_w = int(self.w * self.cfg.get("max_width_ratio", 0.86))
        font_size = int(self.cfg["font_size"])
        stroke_w = int(self.cfg["stroke_width"])

        # Auto-fit font size down slightly if a single super-long word exceeds max_w
        dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dummy)
        while font_size > 46:
            font = self._get_font(font_size)
            bbox = dd.textbbox((0, 0), text, font=font, stroke_width=stroke_w)
            if (bbox[2] - bbox[0]) <= max_w:
                break
            font_size -= 4
        font = self._get_font(font_size)
        bbox = dd.textbbox((0, 0), text, font=font, stroke_width=stroke_w)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]

        pad = max(36, int(self.cfg.get("shadow_blur", 12)) * 2 + stroke_w + 14)
        cw = tw + 2 * pad
        ch = th + 2 * pad
        tx = pad - bbox[0]
        ty = pad - bbox[1]

        # Layer 1: Soft drop shadow
        sh_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh_img)
        sx, sy = self.cfg.get("shadow_offset", (0, 7))
        sh_col = tuple(self.cfg.get("shadow_color", (0, 0, 0, 200)))
        sd.text(
            (tx + sx, ty + sy),
            text,
            font=font,
            fill=sh_col,
            stroke_width=stroke_w + 2,
            stroke_fill=sh_col,
        )
        sh_blur = float(self.cfg.get("shadow_blur", 12))
        if sh_blur > 0.5:
            sh_img = sh_img.filter(ImageFilter.GaussianBlur(radius=sh_blur * 0.55))

        # Layer 2: Crisp stroke + bright yellow fill
        fg_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fg_img)
        st_col = tuple(self.cfg["stroke_color"]) + (255,)
        fill_col = col + (255,)
        fd.text((tx, ty), text, font=font, fill=fill_col, stroke_width=stroke_w, stroke_fill=st_col)

        combined = Image.alpha_composite(sh_img, fg_img)
        bgra = cv2.cvtColor(np.array(combined), cv2.COLOR_RGBA2BGRA)
        self._sprite_cache[key] = bgra
        return bgra

    def render_on_frame(self, frame_bgr: np.ndarray, cues: list, global_t: float) -> np.ndarray:
        """Finds active caption cue at `global_t` and composites it with exact signature animation."""
        active = None
        for c in cues:
            if float(c["start"]) <= global_t < float(c["end"]):
                active = c
                break
        if active is None:
            return frame_bgr

        text = str(active.get("text", "")).strip()
        if not text:
            return frame_bgr

        sprite = self._render_text_sprite(text, active.get("color"))
        dt = global_t - float(active["start"])
        anim_dur = float(self.cfg.get("anim_duration", 0.115))
        u = clamp01(dt / max(0.03, anim_dur))
        anim_type = active.get("anim_type", self.cfg.get("anim_type", "horizontal_stretch_blur"))

        cx = float(active.get("x", 0.50)) * self.w
        cy = float(active.get("y", self.cfg.get("y_ratio", 0.50))) * self.h
        sc_x = sc_y = 1.0
        bx = 0.0
        opacity = 1.0

        if anim_type == "horizontal_stretch_blur":
            # Exact Vid 1 / Vid 3 / Vid 5 frame-by-frame squash-stretch + directional blur!
            e = ease_out_expo(u)
            sc_x = 1.38 - 0.38 * e
            sc_y = 0.85 + 0.15 * e
            bx = (1.0 - e) * 24.0
            opacity = clamp01(0.45 + 0.55 * e)
        elif anim_type == "spring_scale_pop":
            # Exact Vid 6 / Vid 7 crisp pop overshoot!
            s = spring_pop(u, start=0.84, peak=1.07)
            sc_x = sc_y = s
            opacity = clamp01(0.60 + 0.40 * u)
        elif anim_type == "fade_up":
            # Long-form lower-third captions: gentle fade + 18px upward drift.
            e = ease_out_expo(u)
            sc_x = sc_y = 0.985 + 0.015 * e
            cy += (1.0 - e) * 18.0
            opacity = clamp01(e * 1.2)

        return composite_bgra(frame_bgr, sprite, cx, cy, sc_x, sc_y, 0.0, opacity=opacity, blur_x=bx)


def auto_chunk_script(script_text: str, max_words: int = 6, max_chars: int = 42) -> list:
    """
    Splits a spoken script into caption phrases for 16:9 long-form videos,
    respecting clause boundaries, punctuation pauses, and emphasis words.
    """
    clean = re.sub(r"\s+", " ", script_text.strip())
    if not clean:
        return []
    tokens = clean.split(" ")
    chunks = []
    cur = []

    for tok in tokens:
        cand = cur + [tok]
        cand_str = " ".join(cand)
        # Keep short connectors with next word unless we hit punctuation or length cap
        must_split = False
        if cur and (len(cand) > max_words or len(cand_str) > max_chars):
            must_split = True
        if cur and cur[-1][-1] in ".!?,;:—":
            must_split = True

        if must_split:
            chunks.append(" ".join(cur))
            cur = [tok]
        else:
            cur = cand

    if cur:
        chunks.append(" ".join(cur))
    return chunks


def align_chunks_to_audio(chunks: list, total_duration: float, wav_path: str = None, start_offset: float = 0.0) -> list:
    """
    Distributes caption chunks across spoken audio proportionally by syllable/character weight,
    and if `wav_path` is provided, automatically detects speech start/end & energy pauses so
    captions stay tightly locked to the narrator's voice!
    """
    if not chunks:
        return []

    speech_start = start_offset
    speech_end = total_duration

    if wav_path and os.path.exists(wav_path):
        try:
            import librosa
            y, sr = librosa.load(wav_path, sr=16000)
            dur = len(y) / float(sr)
            rms = librosa.feature.rms(y=y, frame_length=640, hop_length=160)[0]
            rms_db = 20.0 * np.log10(rms + 1e-8)
            thresh = float(np.percentile(rms_db, 85)) - 26.0
            active_idx = np.where(rms_db > thresh)[0]
            if len(active_idx) > 4:
                speech_start = max(0.0, float(active_idx[0]) * 160 / sr - 0.03)
                speech_end = min(total_duration, float(active_idx[-1]) * 160 / sr + 0.08)
        except Exception:
            pass

    active_dur = max(0.4, speech_end - speech_start)
    # Weight each chunk by phonetic length + punctuation pause bonus
    weights = []
    for ch in chunks:
        letters = len(re.sub(r"[^A-Za-z0-9]", "", ch))
        pause_bonus = 2.8 if ch[-1] in ".!?" else (1.4 if ch[-1] in ",;:" else 0.0)
        weights.append(max(2.5, letters * 0.85 + len(ch.split()) * 1.6 + pause_bonus))

    tot_w = sum(weights)
    cues = []
    t = speech_start
    for ch, w in zip(chunks, weights):
        cdur = active_dur * (w / tot_w)
        # Strip trailing comma/period if desired? Keep punctuation like Vid 1/3/5 do for natural rhythm!
        cues.append({
            "text": ch,
            "start": round(t, 3),
            "end": round(t + cdur, 3),
        })
        t += cdur
    if cues:
        cues[-1]["end"] = round(min(total_duration, max(cues[-1]["end"], speech_end)), 3)
    return cues
