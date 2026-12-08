> **Toolkit update (2026-12-08):** the renderer now targets **1920x1080 (16:9)
> long-form videos** instead of 9:16 Shorts. The forensic Shorts analysis below
> is kept as the source of the visual language; pacing limits, caption placement,
> and render workflow are documented in `TOOLKIT_GUIDE.md`.

# Anime Anxiety — Frame-by-Frame Forensic Production Bible

This document captures the complete reverse-engineered editing, motion, typography, compositing, and audio production system extracted frame-by-frame across all **8 reference YouTube Shorts** from **Anime Anxiety** (`4.5M – 14.8M` views each).

---

## 1. Quantitative Telemetry Across All 8 Reference Videos

| # | Video ID | Topic | Res & FPS | Duration | Scene Cuts | Avg / Med Shot | Cuts w/ Audio Onset (±0.25s) | Silence Ratio | Speech Rate | Voice-to-BGM Gap |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `ENPeYxEItvE` | OPM King True Strongest | 1080×1920 @ 60fps | 49.0s | 30 | 1.58s / 0.90s | **100%** | 1.3% | ~200 WPM | 11.9 dB |
| 2 | `fqzGWDgx-As` | OPM Darkshine vs Garou | 1080×1920 @ 60fps | 59.5s | 32 | 1.85s / 1.70s | **94%** | 0.4% | ~200 WPM | 12.6 dB |
| 3 | `TIz35NOu7h4` | JJK Toji vs Disaster Curses | 1080×1920 @ 30fps | 59.9s | 41 | 1.46s / 0.70s | **100%** | 0.8% | 211 WPM | 7.5 dB |
| 4 | `Ne1TQ0NVfLQ` | OPM Saitama Speed (Early) | 720×1280 @ 30fps | 53.5s | 57 | 0.94s / 0.50s | **100%** | 1.6% | 231 WPM | 13.9 dB |
| 5 | `QhpjKznzfwQ` | HxH Shizuku Blinky | 1080×1920 @ 60fps | 58.6s | 37 | 1.54s / 1.29s | **100%** | 1.3% | 196 WPM | 9.3 dB |
| 6 | `nz0BkkcOw1k` | AoT Why Titans Eat Humans | 1080×1920 @ 30fps | 57.1s | 57 | 1.00s / 0.50s | **100%** | 2.5% | 209 WPM | 14.6 dB |
| 7 | `NBG5Td1ae2Y` | HxH Postmortem Nen | 1080×1920 @ 30fps | 60.0s | 48 | 1.22s / 0.60s | **100%** | 0.9% | 198 WPM | 11.9 dB |
| 8 | `-QWsWDbuL1Y` | JJK Gojo Harsh Truth | 1080×1920 @ 60fps | 60.0s | 48 | 1.22s / 0.60s | **100%** | 0.1% | 185 WPM | 11.1 dB |

### Non-Negotiable Laws Derived from Telemetry
1. **Zero Dead Air (`< 2%` silence)**: Every breath pause > 140ms is jump-cut tightened down to ~75ms; narration runs continuously at **185–215 WPM**.
2. **Never a Static Frame (`mean optical flow 1.84 – 5.41 px/frame`)**: Even when a manga panel is held for 3–5 seconds, the virtual camera is continuously zooming, gliding across speech bubbles, or subtly breathing/wiggling.
3. **100% Audio-Locked Cuts**: Practically every visual transition, character swap, panel slam, and graphic overlay is reinforced by a sample-accurate SFX transient (whoosh, pop, bass boom, reticle beep, flash hit).
4. **Tight Broadcast Dynamics (`LRA 2.2 – 3.1 LU`)**: Voiceover is tightly compressed with presence clarity (`150 Hz – 3.5 kHz` holds 80–86% of mix energy), while dark suspenseful BGM (`~120–128 BPM`) sits **11–14 dB underneath active voice** via smooth sidechain ducking.

---

## 2. Exact Typography & Caption System (Measured at 30–60fps)

### Primary Preset: `anime_anxiety_classic` (Videos 1, 2, 3, 5, 8)
- **Font**: `Montserrat Black` (mixed-case, punchy geometric letterforms)
- **Measured Fill Color**: **`#FCE303`** (`rgb(252, 227, 3)` — measured median across V1 `#FCD605`, V3 `#FCE303`, V5 `#F6DF0D`)
- **Outline & Shadow**: Crisp black outline (`8px` @ 1080p) + soft dark drop shadow (`offset (0, 7)`, `blur 12px`) so text stays 100% legible over pure white manga panels AND dark anime scenes.
- **Screen Position**: **Dead-center (`Y = 50%`)** — keeps viewer eyes locked at the focal point and completely clear of YouTube Shorts/Reels/TikTok bottom captions/buttons.
- **Chunking**: **1–3 words per cue** (switching every `0.25s – 0.55s`).
- **Frame-by-Frame Reveal Animation (`115ms`)**:
  - `0ms`: Enters horizontally stretched (`scaleX = 1.38`, `scaleY = 0.85`) with heavy horizontal directional motion blur (`blurX = 24px`).
  - `33–115ms`: Exponentially snaps (`ease_out_expo`) to crisp `1.00 × 1.00`, `blurX = 0`.

### Secondary Preset: `anime_anxiety_caps` (Videos 6 & 7)
- **Font**: `Montserrat Black`, **ALL CAPS**
- **Measured Fill Color**: **`#FDE901`** (`rgb(253, 233, 1)` — V6 `#FAFE02`, V7 `#FDE901`)
- **Outline**: Extra-thick sharp black stroke (`10px` @ 1080p)
- **Frame-by-Frame Reveal Animation (`105ms`)**: Snappy spring scale pop (`0.84 → 1.07 overshoot → 1.00 settle`).

---

## 3. All 8 Scene Archetypes Implemented in `core/scenes.py`

1. **`hero_cutout_burst`** *(Vid 1 King, Vid 3 Toji, Vid 5 Shizuku, Vid 7 Hisoka, Vid 8 Gojo)*
   Animated procedural background (`radial_speedlines`, `rotating_sunburst`, `energy_vortex`, `wave_stripes`, `starry_nebula`, `blurred_image`) + auto-cutout foreground character PNG with optional thick white sticker border (`8–14px`), colored outer energy aura halo, soft drop shadow, subtle camera wiggle, and behind-character fire halo / floating embers.
2. **`character_whip_swap`** *(Vid 3 `21s–23s` Toji → Hanami → Jogo → Mahito)*
   Persistent animated radial background while multiple character cutouts rapidly whip off/on screen in `~180ms` with directional horizontal motion blur, scale punch (`1.30 → 1.00`), and automatic `whoosh_fast` SFX per swap.
3. **`manga_camera_glide`** *(Vid 1, 2, 6, 8)*
   Continuous 2.5D virtual camera glide (`zoom_start → zoom_end`, `pan_x`, `pan_y`, micro-rotation + handheld camera wiggle) across manga spreads with optional dramatic color grades (`crimson_fury`, `golden_aura`, `toxic_purple`, `manga_crisp_bw`, `duotone_impact`).
4. **`manga_paper_stack`** *(Vid 7 `09s–13s`)*
   Animated crumpled manga paper backdrop where 1–3 bordered manga panels slam/slide onto screen sequentially on narration beats with drop shadows, motion blur, and `pop_subtle` SFX.
5. **`manga_strip_scroll`** *(Vid 5 `06s–09s` Phantom Troupe lineup, Vid 6 `42s–46s` ribbon strip)*
   Continuous horizontal or vertical scroll across a wide/tall manga lineup, with optional `ribbon_mode` (blurred full-bleed background + crisp framed sliding strip across center).
6. **`anime_clip_punch`** *(Vid 5, 6, 8 anime footage cuts)*
   Smart 9:16 vertical crop of any MP4/MOV/WebM clip (decoded via system FFmpeg so AV1/VP9/H.265 all work) with continuous push-in zoom, `anime_punch` color grade, and vignette.
7. **`hud_diagram_explainer`** *(Vid 4 `36s–43s` Earth → Moon `1.5 SECONDS`)*
   Clean dark-grid infographic diagram with animated connecting arrow between nodes and slam-in bold stat reveal.
8. **`meme_reaction_cutaway`** *(Vid 3 `24s` "YES" penguin)*
   0.6s–1.6s spring-popping comedic cutaway insert with thick white sticker border and pop SFX.

---

## 4. All 7 Frame-Exact Transitions (`core/transitions.py`) & Auto-SFX

| Transition Key | Reference Sighting | Exact Visual Mechanics (`180–300ms`) | Auto-Mapped SFX |
|---|---|---|---|
| `whip_slide_left` / `right` / `up` | Vid 5 `3.2s`, `9.5s` | Exponential whip pan with velocity-coupled directional motion blur (`blur up to 72px`) | `whoosh_whip` |
| `zoom_punch_blur` | Vid 3 `49.3s` | Multi-sample radial zoom blur punching IN → hard cut at peak blur → punching OUT into crisp focus | `zoom_punch` |
| `swirl_vortex_spin` | Vid 3 `32.4s` | Polar pixel-remapped radial twist + RGB chromatic aberration split + rotational blur | `swirl_vortex` |
| `lens_mirror_zoom` | Vid 2 `25.3s` | After Effects Motion-Tile mirrored edges (`BORDER_REFLECT_101`) + rotational lens zoom snap | `impact_boom` |
| `impact_flash_white` / `red` | Vid 5 `40s`, `58s` | 2-frame blinding white or crimson additive strobe flash + high-frequency trauma camera shake | `flash_hit` / `impact_boom` |
| `defocus_cross` | Vid 1 `3.4s`, `33.4s` | Fast Gaussian defocus bell curve + subtle opposing scale crossfade | `whoosh_fast` |
| `hard_beat_cut` | All videos | Zero-overlap sharp beat cut + 150ms incoming micro-scale punch (`1.07 → 1.00`) | None (or custom) |

---

## 5. Signature Overlays (`core/overlays.py`)

- **`hud_lockon_reticle`** *(Vid 1 `11s–13s` Darkshine)*: Counter-rotating concentric glowing white scanner arcs + crosshair ticks + `"LOCK ON"` tag + automatic `hud_lock` double-beep SFX.
- **`speech_bubble_highlighter`** *(Vid 2 `24.6s`)*: Translucent yellow multiply highlighter wiping smoothly left-to-right over manga speech text (keeps black ink razor-sharp!).
- **`popup_cutout` / `meme_slide_up`** *(Vid 1 `21s` Okame mask, `46s` Vegeta; Vid 5 `10s` Nen chart)*: Independent PNG cutout sliding/spin-popping over the scene with directional blur and floating bob.
- **`stat_badge`**: Crisp rounded top-third callout pill (e.g. `CHAPTER 96`, `POWER LEVEL 9999+`).
- **`cta_arrow`** *(Vid 8 `58s–59s`)*: Bold red-orange rounded arrow at bottom-left oscillating smoothly up and down to point at YouTube Shorts' related-video link.
