"""Editorial shot boundaries matched to the original recording's subtitle timecodes."""
FPS = 30
TOTAL_DURATION = 209.2


def build_timeline(use_ffprobe=False):
    # Start times are narration beats from original.en.srt; do not scale mechanically.
    specs = [
        (0.0, 'clip', 'levy_red_hands.mp4', {'badge': ('GOTHAMCHESS', 'CHESS FOR MILLIONS')}),
        (7.2, 'photo_split', 'levy_suit_skeptical.jpg', {'eyebrow':'CURRENT FIDE TITLE', 'big':'IM', 'sub':'INTERNATIONAL MASTER', 'accent':'crimson'}),
        (13.4, 'title_hook', 'wood_mist_duel.mp4', {'line1':'WILL LEVY ROZMAN', 'line2':'BECOME A GRANDMASTER?'}),
        (19.0, 'gm_requirements', '', {'phase':'rating', 'counter_start':22.118, 'counter_end':25.65, 'phase_changes':[(26.2, 'norms')]}),
        (28.4, 'clip', 'wood_king_rim.mp4', {'badge':('GM PERFORMANCE','2600+ TPR')}),
        (36.0, 'photo', 'tournament_hall.jpg', {'badge':('NORM CONDITIONS','TITLES · FEDERATIONS')}),
        (44.7, 'profile_card', 'levy_cutout_black.png', {}),
        (50.0, 'rating_scale', '', {'phase':'gap_182', 'phase_changes':[(53.8, 'peak_2421'), (60.3, 'gap_79')]}),
        (68.4, 'math_projection', '', {'phase':'fast_draw', 'phase_changes':[(74.1, 'slow_done')]}),
        (77.3, 'clip', 'wood_pawns_shallow.mp4', {'badge':('IMPORTANT','NOT A PREDICTION')}),
        (85.1, 'norms_checklist', '', {'phase':'cards', 'phase_changes':[(94.0, 'stamped')]}),
        (101.5, 'cohort_funnel', '', {'phase':'count', 'phase_changes':[(106.9, 'age'), (108.8, 'elo')]}),
        (113.0, 'big_stat_slam', '', {'value':'UNVERIFIED', 'label':'ORIGINAL ANALYSIS NOT LOCATED', 'sub':'The reported cohort and outcome are unconfirmed.', 'accent':'crimson'}),
        (124.4, 'big_stat_slam', '', {'value':'NO RATE', 'label':'DO NOT ASSIGN A PERSONAL PROBABILITY', 'sub':'The claimed one-in-281 outcome is unverified.', 'accent':'gold'}),
        (135.2, 'clip', 'wood_rook_queen.mp4', {'badge':('BEYOND A RATING','TRAINING · TIME · HEALTH')}),
        (144.5, 'big_stat_slam', '', {'value':'UNCERTAIN', 'label':'NO VERIFIED PERSONAL PROBABILITY', 'sub':'A difficult path is not a precise forecast.', 'accent':'gold'}),
        (153.7, 'interview_quote', '', {}),
        (162.9, 'clip', 'magnus_kid_focus.mp4', {'badge':('YOUNGER PLAYERS','ENERGY AND TIME')}),
        (171.7, 'verdict_scorecard', '', {'phase':'possible', 'phase_changes':[(180.0, 'factors'), (188.3, 'final')]}),
        (192.9, 'outro_irony', 'levy_holding_piece.jpg', {}),
        (200.4, 'clip', 'wood_two_kings.mp4', {'badge':('THE LEGACY','MORE THAN A TITLE'), 'fade_out':1.7}),
    ]
    shots = []
    for i, (start, kind, src, cfg) in enumerate(specs):
        end = specs[i+1][0] if i+1 < len(specs) else TOTAL_DURATION
        shots.append(dict(cfg, start=start, end=end, kind=kind, src=src, chapter=''))
    return [], shots, TOTAL_DURATION

if __name__ == '__main__':
    _, shots, total = build_timeline()
    print(f'{len(shots)} shots, {total:.2f}s, {round(total * FPS)} frames')
