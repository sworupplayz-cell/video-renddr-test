"""Editorial shot boundaries matched to the original recording's subtitle timecodes."""
FPS = 30
TOTAL_DURATION = 209.2


def build_timeline(use_ffprobe=False):
    # Start times are narration beats from original.en.srt; do not scale mechanically.
    specs = [
        (0.0, 'clip', 'wood_wide_open.mp4', {'badge': ('GOTHAMCHESS', 'CHESS FOR MILLIONS')}),
        (2.4, 'clip', 'levy_red_talk.mp4', {}),
        (5.5, 'photo_card', 'levy_holding_piece.jpg', {'kicker': "THE INTERNET'S CHESS TEACHER", 'headline': 'LEVY ROZMAN'}),
        (7.2, 'photo_split', 'levy_suit_skeptical.jpg', {'eyebrow':'CURRENT FIDE TITLE', 'big':'IM', 'sub':'INTERNATIONAL MASTER', 'accent':'crimson'}),
        (10.3, 'title_hook', 'wood_mist_duel.mp4', {'line1':'WILL LEVY ROZMAN', 'line2':'BECOME A GRANDMASTER?'}),
        (13.4, 'clip', 'metal_knight_hero.mp4', {'badge':('THE QUESTION','RULES · RATING · EVIDENCE')}),
        (19.0, 'clip', 'metal_king.mp4', {'badge':('CHAPTER 01','THE REQUIREMENTS')}),
        (22.1, 'gm_requirements', '', {'phase':'rating'}),
        (26.2, 'gm_requirements', '', {'phase':'norms'}),
        (28.4, 'clip', 'wood_king_rim.mp4', {'badge':('GM PERFORMANCE','2600+ TPR')}),
        (31.6, 'photo', 'tournament_hall.jpg', {'badge':('OPPONENT AVERAGE','AT LEAST 2380')}),
        (36.0, 'clip', 'metal_rook_pan.mp4', {'badge':('NORM CONDITIONS','TITLES · FEDERATIONS')}),
        (41.7, 'gm_requirements', '', {'phase':'norms'}),
        (44.7, 'profile_card', 'levy_cutout_black.png', {}),
        (50.0, 'rating_scale', '', {'phase':'gap_182'}),
        (53.8, 'rating_scale', '', {'phase':'peak_2421'}),
        (60.3, 'rating_scale', '', {'phase':'gap_79'}),
        (63.6, 'clip', 'levy_purple_focus.mp4', {'badge':('CAREER PEAK','HISTORY ≠ FORECAST')}),
        (66.8, 'clip', 'metal_board_high.mp4', {'badge':('CHAPTER 03','THE MATH')}),
        (68.4, 'math_projection', '', {'phase':'fast_draw'}),
        (70.5, 'math_projection', '', {'phase':'fast_done'}),
        (74.1, 'math_projection', '', {'phase':'slow_done'}),
        (77.3, 'clip', 'wood_pawns_shallow.mp4', {'badge':('IMPORTANT','NOT A PREDICTION')}),
        (81.6, 'clip', 'levy_live_board.mp4', {'badge':('ASSUMPTION','LINEAR GAINS ONLY')}),
        (85.1, 'norms_checklist', '', {'phase':'cards'}),
        (89.7, 'photo', 'tournament_hall.jpg', {'badge':('GM-LEVEL RESULTS','QUALIFYING EVENTS')}),
        (94.0, 'norms_checklist', '', {'phase':'stamped'}),
        (97.6, 'clip', 'metal_duel_macro.mp4', {'badge':('NORM CONDITIONS','STRONG OPPONENTS')}),
        (101.5, 'cohort_funnel', '', {'phase':'count'}),
        (106.9, 'cohort_funnel', '', {'phase':'age'}),
        (108.8, 'cohort_funnel', '', {'phase':'elo'}),
        (113.0, 'big_stat_slam', '', {'value':'UNVERIFIED', 'label':'ORIGINAL ANALYSIS NOT LOCATED', 'sub':'The reported cohort and outcome are unconfirmed.', 'accent':'crimson'}),
        (119.8, 'clip', 'levy_grey_lean.mp4', {'badge':('SOURCE MISSING','NOT EVIDENCE')}),
        (124.4, 'big_stat_slam', '', {'value':'NO RATE', 'label':'DO NOT ASSIGN A PERSONAL PROBABILITY', 'sub':'The claimed one-in-281 outcome is unverified.', 'accent':'gold'}),
        (130.3, 'photo_split', 'levy_suit_skeptical.jpg', {'eyebrow':'STATISTICAL CONTEXT', 'big':'LEVY ≠ AVG', 'sub':'A GROUP CANNOT PREDICT ONE PERSON', 'accent':'gold'}),
        (135.2, 'clip', 'wood_rook_queen.mp4', {'badge':('BEYOND A RATING','TRAINING · TIME · HEALTH')}),
        (139.3, 'clip', 'metal_knight_hero.mp4', {'badge':('THE INDIVIDUAL','ACTIVITY · PRIORITIES')}),
        (144.5, 'big_stat_slam', '', {'value':'UNCERTAIN', 'label':'NO VERIFIED PERSONAL PROBABILITY', 'sub':'A difficult path is not a precise forecast.', 'accent':'gold'}),
        (153.7, 'clip', 'levy_red_talk.mp4', {'badge':('EL MUNDO INTERVIEW','OCTOBER 2026')}),
        (158.1, 'interview_quote', '', {}),
        (162.9, 'clip', 'magnus_kid_focus.mp4', {'badge':('YOUNGER PLAYERS','ENERGY AND TIME')}),
        (165.5, 'clip', 'magnus_vs_kasparov.mp4', {}),
        (168.8, 'clip', 'levy_grey_lean.mp4', {'badge':('LEVY ROZMAN','PROBABLY NEVER A GM')}),
        (171.7, 'clip', 'wood_king_rim.mp4', {'badge':('FINAL CHAPTER','THE VERDICT')}),
        (173.4, 'verdict_scorecard', '', {'phase':'possible'}),
        (180.0, 'verdict_scorecard', '', {'phase':'factors'}),
        (188.3, 'verdict_scorecard', '', {'phase':'final'}),
        (192.9, 'clip', 'levy_red_hands.mp4', {'badge':('THE IRONY','TEACHER TO MILLIONS')}),
        (196.5, 'outro_irony', 'levy_holding_piece.jpg', {}),
        (200.4, 'clip', 'magnus_handshake.mp4', {'badge':('THE LEGACY','MORE THAN A TITLE')}),
        (204.3, 'clip', 'wood_two_kings.mp4', {'fade_out':1.7}),
    ]
    shots = []
    for i, (start, kind, src, cfg) in enumerate(specs):
        end = specs[i+1][0] if i+1 < len(specs) else TOTAL_DURATION
        shots.append(dict(cfg, start=start, end=end, kind=kind, src=src, chapter=''))
    return [], shots, TOTAL_DURATION

if __name__ == '__main__':
    _, shots, total = build_timeline()
    print(f'{len(shots)} shots, {total:.2f}s, {round(total * FPS)} frames')
