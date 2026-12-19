"""Approved dark-documentary edit: cue boundaries in original narration time."""
FPS = 30
TOTAL_DURATION = 209.2

def build_timeline(use_ffprobe=False):
    # (start, words on screen, visual, source, optional metadata)
    specs = [
      (0, 'CHESS FOR MILLIONS', 'clip', 'levy_red_hands.mp4', {}),
      (6, 'INTERNATIONAL MASTER', 'photo', 'levy_suit_skeptical.jpg', {}),
      (12, 'GRANDMASTER?', 'photo', 'levy_cutout_black.png', {}),
      (18, 'FIDE REQUIREMENTS', 'graphic', '', {}),
      (22.118, 'STANDARD RATING', 'counter', '', {}),
      (28.4, '2600 PERFORMANCE', 'bar', '', {}),
      (34, '2380 AVERAGE', 'photo', 'tournament_hall.jpg', {}),
      (40, 'TWO SEPARATE HURDLES', 'norms', '', {}),
      (44.74, '2318 STANDARD', 'photo', 'levy_cutout_black.png', {}),
      (50, '182 POINT GAP', 'gap', '', {}),
      (53.8, '2421 · 2018 PEAK', 'graph', '', {}),
      (60.3, '79 POINTS SHORT', 'gap79', '', {}),
      (66.8, '+20 POINTS PER YEAR', 'graph', '', {}),
      (72.5, '9 YEARS / 18 YEARS', 'projection', '', {}),
      (78, 'NOT A PREDICTION', 'warning', '', {}),
      (84, 'THREE GM NORMS', 'norms', '', {}),
      (90, '2500 ≠ AUTOMATIC GM', 'warning', '', {}),
      (96, 'PERFORMANCE · FIELD · RULES', 'photo', 'tournament_hall.jpg', {}),
      (101.5, '281 INTERNATIONAL MASTERS', 'cohort', '', {}),
      (107, '28–32 · 2280–2370', 'cohort', '', {}),
      (113, 'SOURCE UNVERIFIED', 'warning', '', {}),
      (119, 'NOT VERIFIED EVIDENCE', 'warning', '', {}),
      (125, 'NO PERSONAL PROBABILITY', 'warning', '', {}),
      (131, 'GROUP ≠ INDIVIDUAL', 'photo', 'levy_suit_skeptical.jpg', {}),
      (137, 'TRAINING · TIME · HEALTH', 'photo', 'tournament_hall.jpg', {}),
      (143, 'NO VERIFIED DATASET', 'graphic', '', {}),
      (149, 'UNCERTAINTY', 'warning', '', {}),
      (155, 'EL MUNDO · OCT 2026', 'photo', 'levy_holding_piece.jpg', {}),
      (161, '“TOO OLD”', 'quote', '', {}),
      (167, 'YOUNGER PLAYERS', 'clip', 'magnus_kid_focus.mp4', {}),
      (172, 'FINAL VERDICT', 'verdict', '', {'row':0}),
      (178, 'FINAL VERDICT', 'verdict', '', {'row':1}),
      (184, 'FINAL VERDICT', 'verdict', '', {'row':2}),
      (190, 'FINAL VERDICT', 'verdict', '', {'row':3}),
      (196, 'A TEACHER TO MILLIONS', 'photo', 'levy_holding_piece.jpg', {}),
      (202, 'MORE THAN A TITLE', 'clip', 'magnus_handshake.mp4', {}),
      (208, 'THE GAME IS BIGGER', 'graphic', '', {'fade_out':1.0}),
    ]
    shots=[]
    for i, (start, title, visual, src, extra) in enumerate(specs):
        end=specs[i+1][0] if i+1<len(specs) else TOTAL_DURATION
        shots.append(dict(extra, start=float(start), end=float(end), kind='dark',
                          title=title, visual=visual, src=src, chapter=''))
    assert all(sh['end']-sh['start'] <= 8 for sh in shots)
    return [], shots, TOTAL_DURATION

if __name__ == '__main__':
    _, shots, total = build_timeline()
    print(f'{len(shots)} shots, {total:.2f}s, {round(total * FPS)} frames')
