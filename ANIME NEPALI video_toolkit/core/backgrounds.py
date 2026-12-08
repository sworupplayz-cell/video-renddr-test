"""
High-speed procedural animated backgrounds matched to the Anime Anxiety visual language:
- radial_speedlines (Vid 1 crimson, Vid 3 Toji/Mahito/Jogo burst, Vid 7 purple)
- rotating_sunburst (classic comic rays rotating behind character cutouts)
- energy_vortex (Vid 5 Blinky swirling purple portal!)
- wave_stripes (Vid 5 Shizuku pink/cyan animated wave stripes!)
- starry_nebula (Vid 8 Gojo starry cosmic backdrop!)
- crumpled_paper (Vid 7 manga paper texture backdrop!)
- blurred_image (Vid 1/6/7 defocused duplicate manga/image backdrop!)
- solid_dark (Vid 4 clean diagram / intense dark glow!)
"""
import os
import math
import numpy as np
import cv2
from config import BG_PALETTES, TEXTURES_DIR


class BackgroundCache:
    """Precomputes coordinate grids & cached static textures for ultra-fast 1920x1080 rendering."""

    def __init__(self, width: int = 1920, height: int = 1080):
        self.w = width
        self.h = height
        # Render procedural patterns at half-res (540x960) and upscale smoothly with bilinear/linear
        # — 4x faster and actually looks smoother/cleaner for glowing radial/vortex backgrounds!
        self.sw = width // 2
        self.sh = height // 2
        yy, xx = np.mgrid[0:self.sh, 0:self.sw].astype(np.float32)
        cx, cy = self.sw * 0.5, self.sh * 0.5
        dx = (xx - cx) / (self.sw * 0.5)
        dy = (yy - cy) / (self.sw * 0.5)  # isotropic aspect so circles stay round!
        self.r = np.sqrt(dx * dx + dy * dy)
        self.theta = np.arctan2(dy, dx)  # [-pi, pi]
        self.xx_norm = xx / self.sw
        self.yy_norm = yy / self.sh

        # Precompute subtle starfield seeds
        rng = np.random.default_rng(42)
        n_stars = 260
        self.star_x = rng.uniform(0, width, n_stars)
        self.star_y = rng.uniform(0, height, n_stars)
        self.star_r = rng.uniform(1.2, 4.2, n_stars)
        self.star_phase = rng.uniform(0, 2 * math.pi, n_stars)
        self.star_speed = rng.uniform(1.5, 4.5, n_stars)

        self._paper_cache = None
        self._blurred_cache = {}

    def _palette_bgr(self, palette):
        if isinstance(palette, str):
            p = BG_PALETTES.get(palette, BG_PALETTES["crimson_fury"])
        elif isinstance(palette, dict):
            p = palette
        else:
            p = BG_PALETTES["crimson_fury"]
        # Convert RGB -> BGR float32 arrays
        return {k: np.array([v[2], v[1], v[0]], dtype=np.float32) for k, v in p.items()}

    def render_radial_speedlines(self, t: float, palette="crimson_fury", speed: float = 1.0, rays: int = 26) -> np.ndarray:
        """Vid 1 / Vid 3 / Vid 7 signature pulsating anime speedlines + bright radial core halo."""
        pal = self._palette_bgr(palette)
        r = self.r
        th = self.theta

        # Base radial gradient: bright center -> saturated mid -> dark outer edges
        w_center = np.exp(-(r * r) * 1.45)
        w_outer = np.clip((r - 0.55) / 1.35, 0.0, 1.0)
        base = (
            pal["mid"][None, None, :] * (1.0 - w_outer[:, :, None])
            + pal["outer"][None, None, :] * w_outer[:, :, None]
        )
        base = base * (1.0 - w_center[:, :, None]) + pal["center"][None, None, :] * w_center[:, :, None]

        # Multi-frequency sharp anime rays pulsing/rotating subtly
        rot = t * 0.28 * speed
        pulse = 1.0 + 0.08 * math.sin(t * 7.5 * speed)
        s1 = np.sin(th * rays + rot * 2.0)
        s2 = np.sin(th * (rays * 1.5) - rot * 3.1 + 1.2)
        s3 = np.sin(th * (rays * 2.5) + math.floor(t * 12 * speed) * 0.35)
        streak = np.clip((s1 * 0.5 + s2 * 0.35 + s3 * 0.25), 0.0, 1.0) ** 2.4
        # Speedlines intensify outward from center and pulse inward
        radial_mask = np.clip((r * pulse - 0.12) / 0.85, 0.0, 1.0)
        ray_alpha = np.clip(streak * radial_mask * 0.78, 0.0, 0.88)

        # Crisp dark contrast streaks between rays (like Vid 3 red/blue speedlines!)
        dark_streak = np.clip((-s1 * 0.55 - s2 * 0.45), 0.0, 1.0) ** 2.0 * radial_mask * 0.45
        out = base * (1.0 - dark_streak[:, :, None]) + pal["outer"][None, None, :] * dark_streak[:, :, None]
        out = out * (1.0 - ray_alpha[:, :, None]) + pal["rays"][None, None, :] * ray_alpha[:, :, None]

        # Pulsing center glow bloom
        bloom = np.exp(-(r * r) * (2.6 - 0.35 * math.sin(t * 5.0))) * 0.55
        out = np.clip(out + pal["center"][None, None, :] * bloom[:, :, None], 0, 255).astype(np.uint8)
        return cv2.resize(out, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

    def render_rotating_sunburst(self, t: float, palette="electric_blue", speed: float = 1.0, rays: int = 18) -> np.ndarray:
        """Vid 3 Mahito blue comic sunburst — clean alternating high-contrast rotating wedges."""
        pal = self._palette_bgr(palette)
        rot = t * 0.42 * speed
        wedges = np.sin(self.theta * rays + rot)
        # Sharp anti-aliased comic wedge mask
        mask = np.clip(wedges * 6.0 + 0.5, 0.0, 1.0)
        # Subtle radial darkening toward outer corners
        vig = np.clip(1.0 - 0.25 * (self.r - 0.4), 0.65, 1.05)
        col_a = pal["mid"][None, None, :] * vig[:, :, None]
        col_b = pal["rays"][None, None, :] * 0.96
        # Center flash glow
        center_glow = np.exp(-(self.r * self.r) * 2.2) * 0.5
        out = col_a * (1.0 - mask[:, :, None]) + col_b * mask[:, :, None]
        out = np.clip(out + pal["center"][None, None, :] * center_glow[:, :, None], 0, 255).astype(np.uint8)
        return cv2.resize(out, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

    def render_energy_vortex(self, t: float, palette="cursed_purple", speed: float = 1.0) -> np.ndarray:
        """Vid 5 Blinky swirling glowing energy vortex portal."""
        pal = self._palette_bgr(palette)
        r = self.r
        swirl_angle = self.theta + 4.8 * np.log(r + 0.18) - t * 3.6 * speed
        arms = 0.5 + 0.5 * np.sin(swirl_angle * 4.0)
        rings = 0.5 + 0.5 * np.sin(r * 16.0 - t * 6.5 * speed)
        energy = (arms * 0.68 + rings * 0.32) ** 1.4
        core = np.exp(-(r * r) * 3.5)

        out = (
            pal["outer"][None, None, :] * (1.0 - energy[:, :, None])
            + pal["mid"][None, None, :] * energy[:, :, None]
        )
        highlight = (energy ** 3.0) * 0.75 + core * 0.9
        out = np.clip(out + pal["center"][None, None, :] * highlight[:, :, None], 0, 255).astype(np.uint8)
        return cv2.resize(out, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

    def render_wave_stripes(self, t: float, palette="shizuku_pink", speed: float = 1.0) -> np.ndarray:
        """Vid 5 Shizuku bold wavy pink/cyan pop-art stripes + subtle geometric accents."""
        pal = self._palette_bgr(palette)
        x = self.xx_norm
        y = self.yy_norm
        wave = np.sin((x * 3.2 + y * 0.65 + np.sin(y * 5.0 + t * 1.4 * speed) * 0.14 - t * 0.35 * speed) * 2.0 * math.pi)
        stripe_mask = np.clip(wave * 5.0 + 0.5, 0.0, 1.0)
        out = pal["mid"][None, None, :] * (1.0 - stripe_mask[:, :, None]) + pal["outer"][None, None, :] * stripe_mask[:, :, None]
        # Soft vertical gradient sheen
        sheen = (1.0 - y)[:, :, None] * 0.18
        out = np.clip(out + pal["center"][None, None, :] * sheen, 0, 255).astype(np.uint8)
        return cv2.resize(out, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

    def render_starry_nebula(self, t: float, palette="cursed_purple", speed: float = 1.0) -> np.ndarray:
        """Vid 8 Gojo cosmic purple starry night with twinkling stars and subtle drift."""
        pal = self._palette_bgr(palette)
        x = self.xx_norm
        y = self.yy_norm
        neb = (
            0.5
            + 0.3 * np.sin(x * 4.5 + t * 0.4 * speed) * np.cos(y * 3.8 - t * 0.3 * speed)
            + 0.2 * np.sin((x + y) * 6.0 + t * 0.6 * speed)
        )
        neb = np.clip(neb, 0.0, 1.0)
        base = pal["outer"][None, None, :] * (1.0 - neb[:, :, None] * 0.65) + pal["mid"][None, None, :] * (neb[:, :, None] * 0.65)
        frame = cv2.resize(np.clip(base, 0, 255).astype(np.uint8), (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        # Draw drifting twinkling stars
        dy = (t * 28.0 * speed) % self.h
        for i in range(len(self.star_x)):
            sx = int(self.star_x[i]) % self.w
            sy = int((self.star_y[i] - dy) % self.h)
            twinkle = 0.45 + 0.55 * math.sin(t * self.star_speed[i] + self.star_phase[i])
            rad = max(1, int(self.star_r[i] * (0.7 + 0.5 * twinkle)))
            bright = int(170 + 85 * twinkle)
            cv2.circle(frame, (sx, sy), rad, (bright, int(bright * 0.92), bright), -1, cv2.LINE_AA)
        return frame

    def render_crumpled_paper(self, t: float, speed: float = 1.0) -> np.ndarray:
        """Vid 7 crumpled manga paper texture with gentle micro-breathing drift."""
        if self._paper_cache is None:
            p_path = os.path.join(TEXTURES_DIR, "crumpled_paper.jpg")
            target_w, target_h = int(self.w * 1.08), int(self.h * 1.08)
            if os.path.exists(p_path):
                img = cv2.imread(p_path)
                ih, iw = img.shape[:2]
                # Cover-fit the texture (never stretch portrait paper across 16:9).
                scale = max(target_w / float(iw), target_h / float(ih))
                nw, nh = max(target_w, int(iw * scale)), max(target_h, int(ih * scale))
                resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
                x0 = max(0, (nw - target_w) // 2)
                y0 = max(0, (nh - target_h) // 2)
                self._paper_cache = resized[y0:y0 + target_h, x0:x0 + target_w].copy()
            else:
                # Fallback procedural paper texture
                rng = np.random.default_rng(7)
                n1 = rng.normal(232, 16, (240, 135)).astype(np.float32)
                n2 = cv2.resize(n1, (target_w, target_h), interpolation=cv2.INTER_CUBIC)
                n3 = rng.normal(0, 4.5, n2.shape).astype(np.float32)
                p = np.clip(n2 + n3, 185, 248).astype(np.uint8)
                self._paper_cache = cv2.merge([p - 4, p - 2, p])
        ph, pw = self._paper_cache.shape[:2]
        ox = int((pw - self.w) * 0.5 + math.sin(t * 0.9 * speed) * 14)
        oy = int((ph - self.h) * 0.5 + math.cos(t * 0.7 * speed) * 14)
        ox = max(0, min(pw - self.w, ox))
        oy = max(0, min(ph - self.h, oy))
        return self._paper_cache[oy:oy + self.h, ox:ox + self.w].copy()

    def render_blurred_image(self, image_path: str, t: float, blur_sigma: float = 22.0, darken: float = 0.75) -> np.ndarray:
        """Vid 1 / Vid 6 / Vid 7 defocused manga/anime background layer with gentle zoom drift."""
        key = (image_path, blur_sigma, darken)
        if key not in self._blurred_cache:
            img = cv2.imread(image_path)
            if img is None:
                return np.full((self.h, self.w, 3), 20, dtype=np.uint8)
            ih, iw = img.shape[:2]
            scale = max(self.w * 1.15 / iw, self.h * 1.15 / ih)
            nw, nh = int(iw * scale), int(ih * scale)
            resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
            k = int(blur_sigma * 2) | 1
            blurred = cv2.GaussianBlur(resized, (k, k), blur_sigma)
            blurred = np.clip(blurred.astype(np.float32) * darken, 0, 255).astype(np.uint8)
            self._blurred_cache[key] = blurred

        base = self._blurred_cache[key]
        bh, bw = base.shape[:2]
        # Gentle parallax zoom-pan
        zoom = 1.0 + 0.04 * math.sin(t * 0.8)
        cw, ch = int(self.w / zoom), int(self.h / zoom)
        cx = int(bw * 0.5 + math.sin(t * 0.6) * (bw - cw) * 0.15)
        cy = int(bh * 0.5 + math.cos(t * 0.5) * (bh - ch) * 0.15)
        x0 = max(0, min(bw - cw, cx - cw // 2))
        y0 = max(0, min(bh - ch, cy - ch // 2))
        crop = base[y0:y0 + ch, x0:x0 + cw]
        return cv2.resize(crop, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

    def render_solid_dark(self, t: float, palette="dark_void") -> np.ndarray:
        pal = self._palette_bgr(palette)
        pulse = 1.0 + 0.12 * math.sin(t * 2.2)
        glow = np.exp(-(self.r * self.r) * 1.2) * 0.55 * pulse
        out = pal["outer"][None, None, :] + (pal["center"] - pal["outer"])[None, None, :] * glow[:, :, None]
        out = np.clip(out, 0, 255).astype(np.uint8)
        return cv2.resize(out, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

    def render(self, bg_cfg: dict, t: float, base_dir: str = ".") -> np.ndarray:
        btype = bg_cfg.get("type", "radial_speedlines")
        pal = bg_cfg.get("palette", "crimson_fury")
        speed = float(bg_cfg.get("speed", 1.0))

        if btype == "radial_speedlines":
            return self.render_radial_speedlines(t, pal, speed, int(bg_cfg.get("rays", 26)))
        elif btype == "rotating_sunburst":
            return self.render_rotating_sunburst(t, pal, speed, int(bg_cfg.get("rays", 18)))
        elif btype == "energy_vortex":
            return self.render_energy_vortex(t, pal, speed)
        elif btype == "wave_stripes":
            return self.render_wave_stripes(t, pal, speed)
        elif btype == "starry_nebula":
            return self.render_starry_nebula(t, pal, speed)
        elif btype == "crumpled_paper":
            return self.render_crumpled_paper(t, speed)
        elif btype == "blurred_image":
            img = bg_cfg.get("image", "")
            if img and not os.path.isabs(img) and os.path.exists(os.path.join(base_dir, img)):
                img = os.path.join(base_dir, img)
            return self.render_blurred_image(img, t, float(bg_cfg.get("blur_sigma", 20.0)), float(bg_cfg.get("darken", 0.78)))
        else:
            return self.render_solid_dark(t, pal)
