"""Approved dark-documentary edit: cue boundaries in original narration time."""
FPS = 30
CUT_START = 101.5
CUT_END = 104.131
CUT_LENGTH = CUT_END - CUT_START
TOTAL_DURATION = 215.2 - CUT_LENGTH

def edit_time(source_t):
    return source_t if source_t <= CUT_START else max(CUT_START, source_t - CUT_LENGTH)

def source_time(edited_t):
    return edited_t if edited_t < CUT_START else edited_t + CUT_LENGTH

def build_timeline(use_ffprobe=False):
    # (start, words on screen, visual, source, optional metadata)
    specs = [
      (0, 'CAN LEVY BECOME GM?', 'clip', 'wood_wide_open.mp4', {}),
      (3, 'WILL LEVY BE A GM?', 'clip', 'levy_grey_lean.mp4', {}),
      (9, 'INTERNATIONAL MASTER', 'clip', 'levy_purple_focus.mp4', {}),
      (14, 'THE ROAD TO GRANDMASTER', 'graphic', '', {}),
      (18, 'FIDE REQUIREMENTS', 'graphic', '', {}),
      (22.118, 'STANDARD RATING', 'counter', '', {}),
      (28.422, 'GM PERFORMANCE', 'graphic', '', {}),
      (30.2, '2600 PERFORMANCE', 'bar', '', {}),
      (34.45, '2380 AVERAGE', 'photo', 'tournament_hall.jpg', {}),
      (40, 'TWO SEPARATE HURDLES', 'norms', '', {}),
      (44.74, 'FIDE RATING', 'clip', 'levy_red_talk.mp4', {}),
      (48.2, '2318 STANDARD', 'photo', 'levy_suit_skeptical.jpg', {}),
      (50.7, '182 POINT GAP', 'gap', '', {}),
      (55.1, '2421 · 2018 PEAK', 'graph', '', {}),
      (61.2, '79 POINTS SHORT', 'gap79', '', {}),
      (66.78, 'A THOUGHT EXPERIMENT', 'graphic', '', {}),
      (68.9, '+20 POINTS PER YEAR', 'graph', '', {}),
      (72.3, 'OVER NINE YEARS', 'projection', '', {'value':'9+'}),
      (74.1, '+10 POINTS PER YEAR', 'graph', '', {}),
      (76.2, 'OVER EIGHTEEN YEARS', 'projection', '', {'value':'18+'}),
      (78, 'NOT A PREDICTION', 'warning', '', {}),
      (84, 'THREE GM NORMS', 'norms', '', {}),
      (90, 'THREE GM NORMS', 'norms', '', {}),
      (94, '2500 ≠ AUTOMATIC GM', 'warning', '', {}),
      (96, 'PERFORMANCE · FIELD · RULES', 'photo', 'tournament_hall.jpg', {}),
      (100, 'THE EVIDENCE', 'graphic', '', {}),
      (104.8, 'UNVERIFIED: 281 MASTERS', 'cohort', '', {}),
      (107, '28–32 · 2280–2370', 'cohort', '', {}),
      (113, 'SOURCE UNVERIFIED', 'warning', '', {}),
      (117.5, 'COHORT UNCONFIRMED', 'warning', '', {'backdrop': 'levy_purple_focus.mp4'}),
      (122, 'NOT VERIFIED EVIDENCE', 'warning', '', {}),
      (126.5, 'NO PERSONAL PROBABILITY', 'warning', '', {'backdrop': 'levy_red_talk.mp4'}),
      (131, 'GROUP ≠ INDIVIDUAL', 'clip', 'levy_grey_lean.mp4', {}),
      (137, 'TRAINING · TIME · HEALTH', 'clip', 'levy_live_board.mp4', {}),
      (143, 'NO VERIFIED DATASET', 'graphic', '', {}),
      (149, 'UNCERTAINTY', 'warning', '', {}),
      (155, 'EL MUNDO · OCT 2026', 'photo', 'levy_holding_piece.jpg', {}),
      (161, '“TOO OLD”', 'quote', '', {}),
      (167, 'YOUNGER PLAYERS', 'photo', 'tournament_hall.jpg', {}),
      (172, 'FINAL VERDICT', 'verdict', '', {}),
      (178, 'FINAL VERDICT', 'verdict', '', {}),
      (184, 'FINAL VERDICT', 'verdict', '', {}),
      (190, 'FINAL VERDICT', 'verdict', '', {}),
      (196, 'A TEACHER TO MILLIONS', 'subscribers', 'levy_holding_piece.jpg', {}),
      (202, 'MORE THAN A TITLE', 'clip', 'levy_purple_focus.mp4', {}),
      (208, 'THE GAME IS BIGGER', 'outro', '', {}),
    ]
    shots=[]
    for i, (start, title, visual, src, extra) in enumerate(specs):
        end=specs[i+1][0] if i+1<len(specs) else TOTAL_DURATION
        shots.append(dict(extra, start=float(edit_time(start)), end=float(edit_time(end)), kind='dark',
                          title=title, visual=visual, src=src, chapter=''))
    assert all(sh['end']-sh['start'] <= 8 for sh in shots)
    return [], shots, TOTAL_DURATION

if __name__ == '__main__':
    _, shots, total = build_timeline()
    print(f'{len(shots)} shots, {total:.2f}s, {round(total * FPS)} frames')
