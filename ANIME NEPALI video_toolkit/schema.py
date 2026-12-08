"""
Strict schema validator & pacing compliance enforcer for long-form 16:9 videos.
"""
import os
import json
from typing import Any, Dict, List, Tuple
from config import (
    CAPTION_PRESETS,
    BG_PALETTES,
    VALID_SCENE_TYPES,
    VALID_TRANSITIONS,
    VALID_BG_TYPES,
    VALID_GRADES,
    VALID_OVERLAY_TYPES,
    STRICT_PACING,
    DEFAULT_WIDTH,
    DEFAULT_HEIGHT,
    DEFAULT_CAPTION_PRESET,
)


class ValidationError(Exception):
    pass


def resolve_path(path: str, base_dir: str) -> str:
    if not path:
        return ""
    if os.path.isabs(path):
        return path
    cand = os.path.join(base_dir, path)
    if os.path.exists(cand):
        return cand
    return path


def validate_project(project: Dict[str, Any], base_dir: str = ".", strict: bool = True) -> Tuple[List[str], List[str]]:
    """
    Validates a project specification against the strict Anime Anxiety production rules.
    Returns (errors, warnings). Raises ValidationError in strict mode if errors exist.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not isinstance(project, dict):
        errors.append("Project root must be a JSON object.")
        return errors, warnings

    # 1. Meta / Output settings
    meta = project.get("meta", {})
    width = meta.get("width", DEFAULT_WIDTH)
    height = meta.get("height", DEFAULT_HEIGHT)
    fps = meta.get("fps", 30)
    if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
        errors.append(f"Invalid resolution {width}x{height}.")
    else:
        aspect = width / float(height)
        if abs(aspect - 16.0 / 9.0) > 0.02:
            warnings.append(
                f"Resolution {width}x{height} is not 16:9. This toolkit is tuned for "
                f"{DEFAULT_WIDTH}x{DEFAULT_HEIGHT} (16:9 widescreen)."
            )
        if width < 1280 or height < 720:
            warnings.append(f"Resolution {width}x{height} is below 720p; 1920x1080 recommended.")
    if fps not in (24, 30, 60):
        errors.append(f"Unsupported fps={fps}. Must be 24, 30, or 60 (30 recommended for long-form).")

    # 2. Caption preset validation
    cap_cfg = project.get("captions", {})
    preset = cap_cfg.get("preset", DEFAULT_CAPTION_PRESET)
    if preset not in CAPTION_PRESETS:
        errors.append(f"Unknown caption preset '{preset}'. Valid: {sorted(CAPTION_PRESETS.keys())}")

    # 3. Audio validation
    audio_cfg = project.get("audio", {})
    voice_path = audio_cfg.get("voiceover")
    if voice_path:
        rp = resolve_path(voice_path, base_dir)
        if not os.path.exists(rp):
            errors.append(f"Voiceover audio not found: {voice_path}")
    bgm = audio_cfg.get("bgm")
    if bgm and bgm not in ("dark_suspense_122bpm", "intense_trap_128bpm", "none", None):
        rp = resolve_path(bgm, base_dir)
        if not os.path.exists(rp):
            errors.append(f"Custom BGM file not found: {bgm}")

    # 4. Scenes validation
    scenes = project.get("scenes", [])
    if not scenes or not isinstance(scenes, list):
        errors.append("Project must contain a non-empty 'scenes' array.")
        return errors, warnings

    total_dur = 0.0
    durations = []

    for idx, sc in enumerate(scenes):
        sid = f"scenes[{idx}]"
        stype = sc.get("type")
        if stype not in VALID_SCENE_TYPES:
            errors.append(f"{sid}: invalid type '{stype}'. Valid: {sorted(VALID_SCENE_TYPES)}")

        dur = sc.get("duration")
        if dur is None or not isinstance(dur, (int, float)) or dur <= 0:
            errors.append(f"{sid}: 'duration' must be a positive number (seconds).")
            continue

        if dur < STRICT_PACING["min_shot_duration"]:
            errors.append(f"{sid}: duration {dur}s < min {STRICT_PACING['min_shot_duration']}s.")
        elif dur > STRICT_PACING["max_shot_duration"]:
            errors.append(
                f"{sid}: duration {dur}s exceeds max {STRICT_PACING['max_shot_duration']}s "
                "(split long sections into chapters/scenes)."
            )
        elif dur > STRICT_PACING["warn_shot_duration"]:
            warnings.append(
                f"{sid}: duration {dur}s > recommended {STRICT_PACING['warn_shot_duration']}s — "
                "ensure continuous camera motion, B-roll variety, or layered overlays."
            )
        durations.append(float(dur))
        total_dur += float(dur)

        if stype == "title_card" and not sc.get("title"):
            errors.append(f"{sid}: 'title_card' requires a 'title' string.")

        # Transition check
        tr = sc.get("transition_in", "hard_beat_cut" if idx > 0 else "none")
        if isinstance(tr, dict):
            tr_type = tr.get("type", "hard_beat_cut")
            tr_dur = tr.get("duration", 0.24)
        else:
            tr_type = tr
            tr_dur = sc.get("transition_duration", 0.24)
        if tr_type not in VALID_TRANSITIONS:
            errors.append(f"{sid}: invalid transition '{tr_type}'. Valid: {sorted(VALID_TRANSITIONS)}")
        if tr_type not in ("none", "hard_beat_cut"):
            if tr_dur < STRICT_PACING["min_transition_duration"] or tr_dur > STRICT_PACING["max_transition_duration"]:
                warnings.append(
                    f"{sid}: transition duration {tr_dur}s outside snappy window "
                    f"[{STRICT_PACING['min_transition_duration']}s, {STRICT_PACING['max_transition_duration']}s]."
                )

        # Grade check
        grade = sc.get("grade", "none")
        if grade not in VALID_GRADES:
            errors.append(f"{sid}: invalid grade '{grade}'. Valid: {sorted(VALID_GRADES)}")

        # Background check
        bg = sc.get("background", {})
        if isinstance(bg, dict) and bg:
            btype = bg.get("type", "radial_speedlines")
            if btype not in VALID_BG_TYPES:
                errors.append(f"{sid}.background: invalid type '{btype}'. Valid: {sorted(VALID_BG_TYPES)}")
            pal = bg.get("palette", "crimson_fury")
            if isinstance(pal, str) and pal not in BG_PALETTES:
                errors.append(f"{sid}.background: invalid palette '{pal}'. Valid: {sorted(BG_PALETTES.keys())}")
            if btype == "blurred_image" and bg.get("image"):
                if not os.path.exists(resolve_path(bg["image"], base_dir)):
                    errors.append(f"{sid}.background.image not found: {bg['image']}")

        # Asset path checks per scene type
        for key in ("image", "video"):
            if sc.get(key):
                if not os.path.exists(resolve_path(sc[key], base_dir)):
                    errors.append(f"{sid}.{key} not found: {sc[key]}")

        if stype == "character_whip_swap":
            chars = sc.get("characters", [])
            if len(chars) < 2:
                errors.append(f"{sid}: 'character_whip_swap' requires >= 2 entries in 'characters'.")
            for ci, ch in enumerate(chars):
                if not ch.get("image") or not os.path.exists(resolve_path(ch["image"], base_dir)):
                    errors.append(f"{sid}.characters[{ci}].image not found: {ch.get('image')}")

        if stype == "manga_paper_stack":
            panels = sc.get("panels", [])
            if not panels:
                errors.append(f"{sid}: 'manga_paper_stack' requires non-empty 'panels' list.")
            for pi, p in enumerate(panels):
                if not p.get("image") or not os.path.exists(resolve_path(p["image"], base_dir)):
                    errors.append(f"{sid}.panels[{pi}].image not found: {p.get('image')}")

        for oi, ov in enumerate(sc.get("overlays", [])):
            otype = ov.get("type")
            if otype not in VALID_OVERLAY_TYPES:
                errors.append(f"{sid}.overlays[{oi}]: invalid type '{otype}'. Valid: {sorted(VALID_OVERLAY_TYPES)}")
            if ov.get("image") and not os.path.exists(resolve_path(ov["image"], base_dir)):
                errors.append(f"{sid}.overlays[{oi}].image not found: {ov['image']}")
            if otype in ("lower_third", "chapter_banner") and not (ov.get("name") or ov.get("title") or ov.get("text")):
                warnings.append(f"{sid}.overlays[{oi}]: '{otype}' has no text/name/title.")

    # 5. Global pacing audit
    if durations:
        avg_shot = sum(durations) / len(durations)
        if avg_shot > STRICT_PACING["target_avg_shot_max"]:
            warnings.append(
                f"Average shot duration {avg_shot:.2f}s is slower than the long-form target "
                f"({STRICT_PACING['target_avg_shot_min']}-{STRICT_PACING['target_avg_shot_max']}s)."
            )

    # 6. Captions cue validation (if explicitly provided)
    cues = cap_cfg.get("cues", [])
    max_words = CAPTION_PRESETS.get(preset, {}).get("max_words_per_cue", 3)
    prev_end = -1.0
    for ci, cue in enumerate(cues):
        txt = str(cue.get("text", "")).strip()
        st = cue.get("start")
        en = cue.get("end")
        if not txt:
            warnings.append(f"captions.cues[{ci}]: empty caption text.")
        if st is None or en is None or en <= st:
            errors.append(f"captions.cues[{ci}]: invalid start/end ({st}, {en}).")
        else:
            if st < prev_end - 0.02:
                warnings.append(f"captions.cues[{ci}]: overlaps previous cue ({st:.2f} < {prev_end:.2f}).")
            prev_end = en
        wc = len(txt.split())
        if wc > max_words + 1:
            warnings.append(
                f"captions.cues[{ci}]: '{txt}' has {wc} words (strict target <= {max_words} words for viral readability)."
            )

    if strict and errors:
        msg = "STRICT VALIDATION FAILED:\n  - " + "\n  - ".join(errors)
        raise ValidationError(msg)

    return errors, warnings


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python3 schema.py <project.json>")
        sys.exit(1)
    path = sys.argv[1]
    with open(path) as fp:
        proj = json.load(fp)
    errs, warns = validate_project(proj, os.path.dirname(os.path.abspath(path)), strict=False)
    print(f"Validation for {path}: {len(errs)} error(s), {len(warns)} warning(s)")
    for e in errs:
        print(f"  [ERROR] {e}")
    for w in warns:
        print(f"  [WARN]  {w}")
    sys.exit(1 if errs else 0)
