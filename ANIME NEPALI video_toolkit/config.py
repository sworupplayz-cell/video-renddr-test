"""
Canonical style constants & presets for long-form 16:9 video production.

Originally reverse-engineered from 8 Anime Anxiety Shorts; now retuned for
1920x1080 widescreen videos of any length (multi-minute / long-form).
"""
import os

TOOLKIT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(TOOLKIT_DIR, "assets")
FONTS_DIR = os.path.join(ASSETS_DIR, "fonts")
SFX_DIR = os.path.join(ASSETS_DIR, "sfx")
BGM_DIR = os.path.join(ASSETS_DIR, "bgm")
TEXTURES_DIR = os.path.join(ASSETS_DIR, "textures")

# Video output master defaults (1920x1080 16:9 Widescreen, long-form friendly)
DEFAULT_WIDTH = 1920
DEFAULT_HEIGHT = 1080
DEFAULT_FPS = 30  # Supports 24/30/60 fps; 30 is the long-form default
DEFAULT_ASPECT_RATIO = "16:9"
DEFAULT_CAPTION_PRESET = "landscape_yellow"

# Typography presets matched pixel-for-pixel from reference Shorts
CAPTION_PRESETS = {
    # Vid 1, 2, 3, 5, 8 — Primary signature look
    "anime_anxiety_classic": {
        "font_file": os.path.join(FONTS_DIR, "Montserrat-Black.ttf"),
        "font_size": 84,
        "text_color": (252, 227, 3),       # #FCE303 measured median across V1/V3/V5
        "stroke_color": (0, 0, 0),
        "stroke_width": 8,
        "shadow_color": (0, 0, 0, 200),
        "shadow_offset": (0, 7),
        "shadow_blur": 12,
        "uppercase": False,
        "y_ratio": 0.50,                   # Dead center — safe from Shorts UI
        "max_width_ratio": 0.86,
        "anim_type": "horizontal_stretch_blur",  # Signature squash/stretch + horiz blur pop
        "anim_duration": 0.115,            # ~3-4 frames @ 30fps / 7 frames @ 60fps
        "max_words_per_cue": 3,
    },
    # Vid 6 & Vid 7 — High-impact ALL-CAPS punch look
    "anime_anxiety_caps": {
        "font_file": os.path.join(FONTS_DIR, "Montserrat-Black.ttf"),
        "font_size": 88,
        "text_color": (253, 233, 1),       # #FDE901 measured from V6/V7
        "stroke_color": (0, 0, 0),
        "stroke_width": 10,
        "shadow_color": (0, 0, 0, 220),
        "shadow_offset": (0, 8),
        "shadow_blur": 10,
        "uppercase": True,
        "y_ratio": 0.50,
        "max_width_ratio": 0.88,
        "anim_type": "spring_scale_pop",   # 0.86 -> 1.07 -> 1.00 spring pop
        "anim_duration": 0.105,
        "max_words_per_cue": 2,
    },
    # Vid 4 — Bold white italic hook/classic punch style
    "anime_anxiety_italic_hook": {
        "font_file": os.path.join(FONTS_DIR, "Montserrat-BlackItalic.ttf"),
        "font_size": 92,
        "text_color": (255, 255, 255),
        "stroke_color": (0, 0, 0),
        "stroke_width": 10,
        "shadow_color": (0, 0, 0, 210),
        "shadow_offset": (0, 8),
        "shadow_blur": 12,
        "uppercase": True,
        "y_ratio": 0.50,
        "max_width_ratio": 0.86,
        "anim_type": "spring_scale_pop",
        "anim_duration": 0.11,
        "max_words_per_cue": 3,
    },
    # ---- Long-form 16:9 landscape caption presets (bottom-third, phrase-level) ----
    "landscape_yellow": {
        "font_file": os.path.join(FONTS_DIR, "Montserrat-Black.ttf"),
        "font_size": 72,
        "text_color": (252, 227, 3),       # Signature yellow on widescreen
        "stroke_color": (0, 0, 0),
        "stroke_width": 7,
        "shadow_color": (0, 0, 0, 210),
        "shadow_offset": (0, 6),
        "shadow_blur": 12,
        "uppercase": False,
        "y_ratio": 0.86,                   # Lower-third, clear of 16:9 player UI
        "max_width_ratio": 0.88,
        "anim_type": "spring_scale_pop",
        "anim_duration": 0.16,
        "max_words_per_cue": 6,
        "max_chars_per_cue": 42,
    },
    "landscape_clean": {
        "font_file": os.path.join(FONTS_DIR, "Montserrat-Bold.ttf"),
        "font_size": 58,
        "text_color": (255, 255, 255),
        "stroke_color": (0, 0, 0),
        "stroke_width": 5,
        "shadow_color": (0, 0, 0, 220),
        "shadow_offset": (0, 4),
        "shadow_blur": 10,
        "uppercase": False,
        "y_ratio": 0.87,
        "max_width_ratio": 0.90,
        "anim_type": "fade_up",
        "anim_duration": 0.22,
        "max_words_per_cue": 8,
        "max_chars_per_cue": 52,
    },
    "landscape_caps": {
        "font_file": os.path.join(FONTS_DIR, "Montserrat-Black.ttf"),
        "font_size": 76,
        "text_color": (253, 233, 1),
        "stroke_color": (0, 0, 0),
        "stroke_width": 8,
        "shadow_color": (0, 0, 0, 220),
        "shadow_offset": (0, 6),
        "shadow_blur": 10,
        "uppercase": True,
        "y_ratio": 0.86,
        "max_width_ratio": 0.88,
        "anim_type": "spring_scale_pop",
        "anim_duration": 0.14,
        "max_words_per_cue": 5,
        "max_chars_per_cue": 36,
    },
}

# Signature Animated Background Color Palettes (BGR / RGB tuples in RGB here)
BG_PALETTES = {
    "crimson_fury": {
        "center": (255, 195, 175),
        "mid": (215, 18, 28),
        "outer": (78, 4, 10),
        "rays": (255, 235, 230),
    },
    "electric_blue": {
        "center": (230, 245, 255),
        "mid": (28, 92, 230),
        "outer": (8, 22, 95),
        "rays": (255, 255, 255),
    },
    "cursed_purple": {
        "center": (245, 200, 255),
        "mid": (132, 24, 210),
        "outer": (28, 5, 58),
        "rays": (235, 145, 255),
    },
    "shizuku_pink": {
        "center": (255, 140, 175),
        "mid": (238, 78, 128),
        "outer": (195, 45, 92),
        "rays": (255, 185, 210),
    },
    "cyber_cyan": {
        "center": (160, 245, 255),
        "mid": (28, 175, 220),
        "outer": (12, 85, 145),
        "rays": (200, 255, 255),
    },
    "golden_power": {
        "center": (255, 250, 215),
        "mid": (245, 185, 20),
        "outer": (105, 55, 5),
        "rays": (255, 245, 170),
    },
    "inferno_orange": {
        "center": (255, 225, 140),
        "mid": (235, 78, 12),
        "outer": (62, 10, 4),
        "rays": (255, 195, 90),
    },
    "dark_void": {
        "center": (65, 25, 48),
        "mid": (22, 10, 24),
        "outer": (6, 4, 9),
        "rays": (165, 40, 95),
    },
}

# Audio mastering targets matched from reference forensics
AUDIO_CONFIG = {
    "sample_rate": 44100,
    "target_lufs": -14.0,       # YouTube loudness target (works for short + long form)
    "true_peak_db": -1.0,
    "bgm_base_db": -16.0,       # BGM level when voice is silent
    "bgm_ducked_db": -22.5,     # ~12-14 dB below active voice peak
    "sfx_default_db": -6.0,     # Crisp punchy SFX on cuts/pops
    "trim_voice_silence": True,
    "max_pause_ms": 250,        # Long-form natural narration: tighten pauses > 250ms
    "keep_pause_ms": 120,       # Preserve natural breaths between sentences
}

# Valid enums for strict validation
VALID_SCENE_TYPES = {
    "title_card",               # Long-form intro / chapter / end card
    "hero_cutout_burst",
    "character_whip_swap",
    "manga_camera_glide",
    "manga_paper_stack",
    "manga_strip_scroll",
    "anime_clip_punch",
    "hud_diagram_explainer",
    "meme_reaction_cutaway",
}

VALID_OVERLAY_TYPES = {
    "hud_lockon_reticle",
    "speech_bubble_highlighter",
    "popup_cutout",
    "meme_slide_up",
    "stat_badge",
    "cta_arrow",
    "lower_third",
    "chapter_banner",
}

VALID_TRANSITIONS = {
    "none",
    "hard_beat_cut",
    "whip_slide_left",
    "whip_slide_right",
    "whip_slide_up",
    "zoom_punch_blur",
    "swirl_vortex_spin",
    "lens_mirror_zoom",
    "impact_flash_white",
    "impact_flash_red",
    "defocus_cross",
}

VALID_BG_TYPES = {
    "radial_speedlines",
    "rotating_sunburst",
    "energy_vortex",
    "wave_stripes",
    "starry_nebula",
    "crumpled_paper",
    "blurred_image",
    "solid_dark",
}

VALID_GRADES = {
    "none",
    "anime_punch",
    "manga_crisp_bw",
    "crimson_fury",
    "toxic_purple",
    "golden_aura",
    "dark_cinematic",
    "duotone_impact",
}

# Automatic transition -> SFX mapping
TRANSITION_SFX_MAP = {
    "whip_slide_left": "whoosh_whip",
    "whip_slide_right": "whoosh_whip",
    "whip_slide_up": "whoosh_fast",
    "zoom_punch_blur": "zoom_punch",
    "swirl_vortex_spin": "swirl_vortex",
    "lens_mirror_zoom": "impact_boom",
    "impact_flash_white": "flash_hit",
    "impact_flash_red": "impact_boom",
    "defocus_cross": "whoosh_fast",
    "hard_beat_cut": None,
    "none": None,
}

# Long-form pacing constraints (relaxed from the original Shorts-only limits).
# Scenes may now run several minutes (e.g. a talking-head or B-roll clip); the
# validator only rejects pathological values.
STRICT_PACING = {
    "min_shot_duration": 0.5,
    "max_shot_duration": 600.0,
    "warn_shot_duration": 45.0,
    "target_avg_shot_min": 3.0,
    "target_avg_shot_max": 15.0,
    "min_transition_duration": 0.14,
    "max_transition_duration": 0.80,
}
