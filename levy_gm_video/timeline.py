"""Builds the frame-exact ~60-shot editorial storyboard synced to vo_01..vo_10."""
from script_manifest import build_audio_layout

FPS = 30


def _split_segment_shots(seg, specs):
    """
    specs: list of (end_rel_s, shot_dict) where end_rel_s is relative to seg['start'],
    and None for the last entry fills up to seg_end (including pause_after).
    """
    shots = []
    t_start = seg["start"] if seg["idx"] > 0 else 0.0
    seg_end = seg["end"] + seg["pause_after"]
    prev = 0.0 if seg["idx"] > 0 else -seg["start"]
    for i, (rel_end, cfg) in enumerate(specs):
        abs_start = seg["start"] + prev
        if rel_end is None or i == len(specs) - 1:
            abs_end = seg_end
        else:
            abs_end = seg["start"] + float(rel_end)
        shot = dict(cfg)
        shot["start"] = round(abs_start, 4)
        shot["end"] = round(abs_end, 4)
        shot["chapter"] = shot.get("chapter", seg["chapter"])
        shot["seg_idx"] = seg["idx"]
        if shot["end"] - shot["start"] > 0.15:
            shots.append(shot)
        prev = abs_end - seg["start"]
    return shots


def build_timeline(use_ffprobe: bool = False):
    layout, total_dur = build_audio_layout(use_ffprobe=use_ffprobe)
    s = {seg["idx"]: seg for seg in layout}
    shots = []

    # ── PROLOGUE (vo_01: 24.61s + 0.45s pause) ─────────────────────────────────
    shots += _split_segment_shots(s[0], [
        (3.10, {"kind": "clip", "src": "wood_wide_open.mp4", "tr": "none", "chapter": "",
                "badge": ("GRANDMASTERS BEATEN", "HUNDREDS"), "ken": (1.00, 1.07)}),
        (5.75, {"kind": "clip", "src": "levy_red_talk.mp4", "tr": "cut", "chapter": "",
                "badge": ("GOTHAMCHESS", "8.2M+ SUBS"), "ken": (1.02, 1.07)}),
        (7.70, {"kind": "photo_card", "src": "levy_holding_piece.jpg", "tr": "cut", "chapter": "",
                "kicker": "THE INTERNET'S CHESS TEACHER", "headline": "LEVY ROZMAN"}),
        (9.35, {"kind": "photo", "src": "tournament_hall.jpg", "tr": "cut", "chapter": "",
                "badge": ("GLOBAL REACH", "MILLIONS TAUGHT"), "ken": (1.00, 1.06)}),
        (11.65, {"kind": "clip", "src": "levy_purple_focus.mp4", "tr": "cut", "chapter": "",
                 "ken": (1.00, 1.06)}),
        (15.75, {"kind": "photo_split", "src": "levy_suit_skeptical.jpg", "tr": "wipe", "chapter": "",
                 "eyebrow": "CURRENT FIDE TITLE", "big": "IM", "sub": "INTERNATIONAL MASTER · 2318",
                 "accent": "crimson"}),
        (19.45, {"kind": "clip", "src": "metal_knight_hero.mp4", "tr": "dissolve", "chapter": "",
                 "ken": (1.00, 1.07)}),
        (None,  {"kind": "title_hook", "src": "wood_mist_duel.mp4", "tr": "flash", "chapter": "",
                 "sfx": "boom", "line1": "WILL LEVY ROZMAN", "line2": "BECOME A GRANDMASTER?"}),
    ])

    # ── 01 · THE REQUIREMENTS (vo_02: 24.47s + 0.45s pause) ───────────────────
    shots += _split_segment_shots(s[1], [
        (2.55, {"kind": "clip", "src": "metal_king.mp4", "tr": "wipe", "sfx": "paper",
                "badge": ("CHAPTER 01", "FIDE GM RULES"), "ken": (1.00, 1.06)}),
        (6.40, {"kind": "gm_requirements", "phase": "rating", "tr": "wipe", "sfx": "piece"}),
        (10.60, {"kind": "gm_requirements", "phase": "norms", "tr": "cut", "sfx": "piece"}),
        (13.00, {"kind": "clip", "src": "wood_king_rim.mp4", "tr": "dissolve",
                 "badge": ("NOT JUST WINNING", "NORM STANDARD"), "ken": (1.00, 1.07)}),
        (17.75, {"kind": "photo", "src": "tournament_hall.jpg", "tr": "cut",
                 "badge": ("PERFORMANCE RATING", "2600+ TPR"), "ken": (1.05, 1.00)}),
        (21.45, {"kind": "clip", "src": "metal_rook_pan.mp4", "tr": "cut",
                 "badge": ("MINIMUM FIELD", "STRONG + DIVERSE"), "ken": (1.00, 1.06)}),
        (None,  {"kind": "photo_card", "src": "dgt_clock.jpg", "tr": "wipe", "sfx": "paper",
                 "kicker": "CLASSICAL TIME CONTROL", "headline": "9+ ROUNDS · INT'L MIX"}),
    ])

    # ── 02 · THE RATING GAP (vo_03: 33.07s + 0.45s pause) ─────────────────────
    shots += _split_segment_shots(s[2], [
        (4.75, {"kind": "profile_card", "src": "levy_cutout_black.png", "tr": "wipe", "sfx": "paper"}),
        (8.55, {"kind": "rating_scale", "phase": "gap_182", "tr": "cut", "sfx": "piece"}),
        (12.75, {"kind": "clip", "src": "levy_purple_focus.mp4", "tr": "cut",
                 "badge": ("DEC 2026 FIDE", "2318 STANDARD"), "ken": (1.02, 1.08)}),
        (17.70, {"kind": "clip", "src": "wood_queen_light.mp4", "tr": "dissolve",
                 "badge": ("CAREER PEAK", "2421 · AUG 2018"), "ken": (1.00, 1.07)}),
        (22.30, {"kind": "rating_scale", "phase": "peak_2421", "tr": "wipe", "sfx": "piece"}),
        (26.55, {"kind": "rating_scale", "phase": "gap_79", "tr": "cut", "sfx": "piece"}),
        (29.10, {"kind": "big_stat_slam", "value": "-79 PTS", "label": "SHORT EVEN AT HIS ALL-TIME PEAK",
                 "sub": "2421 peak (Aug 2018, age 22) vs 2500 GM threshold", "accent": "crimson",
                 "tr": "flash", "sfx": "boom"}),
        (None,  {"kind": "clip", "src": "levy_red_hands.mp4", "tr": "cut", "ken": (1.00, 1.07)}),
    ])

    # ── 03 · THE MATH (vo_04: 23.76s + 0.45s pause) ───────────────────────────
    shots += _split_segment_shots(s[3], [
        (2.70, {"kind": "clip", "src": "metal_board_high.mp4", "tr": "wipe", "sfx": "paper",
                "badge": ("CHAPTER 03", "THE MATH"), "ken": (1.00, 1.06)}),
        (7.20, {"kind": "math_projection", "phase": "fast_draw", "tr": "wipe", "sfx": "tick"}),
        (10.65, {"kind": "math_projection", "phase": "fast_done", "tr": "cut"}),
        (13.00, {"kind": "big_stat_slam", "value": "~9 YRS", "label": "AT +20 RATING POINTS / YEAR",
                 "sub": "182 ÷ 20 = 9.1 years (age ~40)", "accent": "gold",
                 "tr": "cut", "sfx": "piece"}),
        (17.75, {"kind": "math_projection", "phase": "slow_done", "tr": "wipe", "sfx": "tick"}),
        (21.10, {"kind": "clip", "src": "wood_pawns_shallow.mp4", "tr": "dissolve",
                 "badge": ("AT +10 PTS / YR", "18.2 YEARS"), "ken": (1.00, 1.07)}),
        (None,  {"kind": "clip", "src": "levy_live_board.mp4", "tr": "cut",
                 "badge": ("ASSUMPTION", "LINEAR GAINS ONLY"), "ken": (1.00, 1.04)}),
    ])

    # ── 04 · THE NORMS (vo_05: 16.77s + 0.45s pause) ──────────────────────────
    shots += _split_segment_shots(s[4], [
        (2.40, {"kind": "clip", "src": "wood_rook_queen.mp4", "tr": "wipe", "sfx": "paper",
                "badge": ("CHAPTER 04", "THE BIGGER HURDLE"), "ken": (1.00, 1.07)}),
        (5.15, {"kind": "norms_checklist", "phase": "cards", "tr": "wipe", "sfx": "piece"}),
        (8.35, {"kind": "photo", "src": "tournament_hall.jpg", "tr": "cut",
                "badge": ("THREE SEPARATE", "QUALIFYING EVENTS"), "ken": (1.00, 1.07)}),
        (11.10, {"kind": "clip", "src": "metal_duel_macro.mp4", "tr": "cut", "ken": (1.00, 1.06)}),
        (None,  {"kind": "norms_checklist", "phase": "stamped", "tr": "flash", "sfx": "boom"}),
    ])

    # ── 05 · THE STATISTICS (vo_06: 27.42s + 0.55s pause) ─────────────────────
    shots += _split_segment_shots(s[5], [
        (2.75, {"kind": "clip", "src": "metal_field_bokeh.mp4", "tr": "wipe", "sfx": "paper",
                "badge": ("CHAPTER 05", "THE STATISTICS"), "ken": (1.00, 1.06)}),
        (8.60, {"kind": "cohort_funnel", "phase": "count", "tr": "wipe", "sfx": "piece"}),
        (12.00, {"kind": "cohort_funnel", "phase": "age", "tr": "cut", "sfx": "piece"}),
        (15.70, {"kind": "cohort_funnel", "phase": "elo", "tr": "cut", "sfx": "piece"}),
        (18.60, {"kind": "clip", "src": "levy_grey_lean.mp4", "tr": "cut",
                 "badge": ("COMPARABLE COHORT", "SIMILAR POSITION"), "ken": (1.00, 1.07)}),
        (24.00, {"kind": "dot_grid_281", "phase": "fill", "tr": "wipe", "sfx": "tick"}),
        (None,  {"kind": "dot_grid_281", "phase": "reveal", "tr": "cut", "sfx": "boom"}),
    ])

    # ── 05b · 0.36% REVEAL (vo_07: 8.53s + 0.50s pause) ───────────────────────
    shots += _split_segment_shots(s[6], [
        (4.85, {"kind": "big_stat_slam", "value": "0.36%", "label": "REPORTED 5-YEAR SUCCESS RATE*",
                "sub": "*Cited from supplied script; original Chess.com cohort unverified.",
                "accent": "crimson", "tr": "flash", "sfx": "boom"}),
        (None, {"kind": "big_stat_slam", "value": "1 IN 281", "label": "BECAME A GRANDMASTER*",
                "sub": "*Ages 28–32 · Rated 2280–2370 · 5-year window (script figure)",
                "accent": "gold", "tr": "cut", "sfx": "piece"}),
    ])

    # ── 05c · NUANCE (vo_08: 16.46s + 0.45s pause) ────────────────────────────
    shots += _split_segment_shots(s[7], [
        (6.60, {"kind": "nuance_split", "tr": "wipe", "sfx": "paper"}),
        (10.85, {"kind": "photo_split", "src": "levy_suit_skeptical.jpg", "tr": "cut",
                 "eyebrow": "UNIQUE CONTEXT", "big": "LEVY ≠ AVG",
                 "sub": "RESOURCES · COACHING · EXPERIENCE", "accent": "gold"}),
        (13.00, {"kind": "clip", "src": "metal_knight_hero.mp4", "tr": "dissolve", "ken": (1.06, 1.00)}),
        (None,  {"kind": "clip", "src": "wood_mist_duel.mp4", "tr": "cut",
                 "badge": ("REALITY CHECK", "EXTREMELY DIFFICULT"), "ken": (1.00, 1.07)}),
    ])

    # ── 06 · OCTOBER 2026 INTERVIEW (vo_09: 17.74s + 0.50s pause) ─────────────
    shots += _split_segment_shots(s[8], [
        (2.15, {"kind": "clip", "src": "levy_red_talk.mp4", "tr": "wipe", "sfx": "paper",
                "badge": ("CHAPTER 06", "OCTOBER 2026"), "ken": (1.00, 1.06)}),
        (7.50, {"kind": "interview_quote", "tr": "wipe", "sfx": "piece"}),
        (10.50, {"kind": "clip", "src": "magnus_kid_focus.mp4", "tr": "dissolve",
                 "badge": ("THE NEXT GENERATION", "IM MAGNUS, AGE 13"), "ken": (1.00, 1.06)}),
        (13.80, {"kind": "clip", "src": "magnus_vs_kasparov.mp4", "tr": "cut",
                 "badge": ("AGE 13 VS KASPAROV", "BOUNDLESS ENERGY"), "ken": (1.00, 1.06)}),
        (None,  {"kind": "clip", "src": "magnus_kid_closeup.mp4", "tr": "cut", "ken": (1.00, 1.07)}),
    ])

    # ── 07 · VERDICT & IRONY (vo_10: 28.62s + 1.60s tail) ─────────────────────
    shots += _split_segment_shots(s[9], [
        (2.55, {"kind": "clip", "src": "wood_king_rim.mp4", "tr": "wipe", "sfx": "paper",
                "badge": ("FINAL CHAPTER", "THE VERDICT"), "ken": (1.00, 1.07)}),
        (7.05, {"kind": "verdict_scorecard", "phase": "possible", "tr": "wipe", "sfx": "piece"}),
        (13.00, {"kind": "verdict_scorecard", "phase": "factors", "tr": "cut", "sfx": "piece"}),
        (16.45, {"kind": "verdict_scorecard", "phase": "final", "tr": "flash", "sfx": "boom"}),
        (20.00, {"kind": "clip", "src": "levy_red_hands.mp4", "tr": "cut",
                 "badge": ("NO GM TITLE", "STILL AN IM"), "ken": (1.00, 1.07)}),
        (24.75, {"kind": "outro_irony", "src": "levy_holding_piece.jpg", "tr": "wipe", "sfx": "paper"}),
        (27.00, {"kind": "clip", "src": "magnus_handshake.mp4", "tr": "dissolve", "ken": (1.00, 1.05)}),
        (None,  {"kind": "clip", "src": "wood_two_kings.mp4", "tr": "dissolve", "fade_out": 1.6,
                 "chapter": "", "ken": (1.00, 1.06)}),
    ])

    # Sanity check continuity
    for i in range(1, len(shots)):
        gap = shots[i]["start"] - shots[i - 1]["end"]
        assert abs(gap) < 0.01, f"Gap {gap}s between shot {i-1} and {i}"

    return layout, shots, total_dur


if __name__ == "__main__":
    layout, shots, total_dur = build_timeline()
    print(f"Total duration: {total_dur:.3f}s ({int(round(total_dur*FPS))} frames @ {FPS}fps)")
    print(f"Shots: {len(shots)}, avg={total_dur/len(shots):.2f}s")
    for i, sh in enumerate(shots):
        print(f"  {i:02d} [{sh['start']:6.2f} -> {sh['end']:6.2f}] ({sh['end']-sh['start']:4.2f}s) {sh['kind']:16s} {sh.get('src','')}{(' '+sh['phase']) if 'phase' in sh else ''}")
