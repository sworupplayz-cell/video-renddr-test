"""Approved dark-documentary edit: cue boundaries in original narration time."""
import json
import os
from bisect import bisect_right

FPS = 30
# Approximate forced alignment against the actual mixed soundtrack, rather than
# the prior estimated subtitle timings. Times here refer to the source audio.
with open(os.path.join(os.path.dirname(__file__), 'original', 'aligned_speech.json'), encoding='utf-8') as f:
    ALIGNED_CUES = json.load(f)
_ANCHORS = [(0.0, 0.0)] + [(c['old_start'], c['start']) for c in ALIGNED_CUES] + [(209.2, 209.2), (215.2, 215.2)]

def spoken_time(t):
    index = max(0, min(len(_ANCHORS)-2, bisect_right([a[0] for a in _ANCHORS], t)-1))
    (x0,y0),(x1,y1) = _ANCHORS[index:index+2]
    return y0 + (t-x0)*(y1-y0)/(x1-x0)

# Remove the unsubstantiated cohort and source-discussion, and later dataset
# disclaimer, rather than leaving an unsupported rate without qualification.
CUTS = ((102.75, 135.10), (144.20, 149.40))
TOTAL_DURATION = 215.2 - sum(end-start for start,end in CUTS)

def edit_time(source_t):
    elapsed = 0.0
    for start, end in CUTS:
        if source_t < start:
            break
        elapsed += min(source_t, end) - start
    return source_t - elapsed

def source_time(edited_t):
    elapsed = 0.0
    for start, end in CUTS:
        if edited_t < start - elapsed:
            break
        elapsed += end - start
    return edited_t + elapsed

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
      (41.663, 'TWO SEPARATE HURDLES', 'norms', '', {}),
      (44.74, 'FIDE RATING', 'clip', 'levy_red_talk.mp4', {}),
      (48.8, '2318 STANDARD', 'photo', 'levy_suit_skeptical.jpg', {}),
      (50.031, '182 POINT GAP', 'gap', '', {}),
      (53.778, 'HIS PEAK RATING', 'graph', '', {}),
      (61.5, '79 POINTS SHORT', 'gap79', '', {}),
      (66.78, 'A THOUGHT EXPERIMENT', 'graphic', '', {}),
      (68.404, '+20 POINTS PER YEAR', 'graph', '', {}),
      (70.482, 'OVER NINE YEARS', 'projection', '', {'value':'9+'}),
      (74.083, '+10 POINTS PER YEAR', 'graph', '', {}),
      (75.409, 'OVER EIGHTEEN YEARS', 'projection', '', {'value':'18+'}),
      (79.778, 'NOT A PREDICTION', 'warning', '', {}),
      (84, 'THREE GM NORMS', 'norms', '', {}),
      (90, 'THREE GM NORMS', 'norms', '', {}),
      (94, '2500 ≠ AUTOMATIC GM', 'warning', '', {}),
      (96, 'PERFORMANCE · FIELD · RULES', 'photo', 'tournament_hall.jpg', {}),
      (135.248, 'A PLAYER’S PATH', 'clip', 'levy_grey_lean.mp4', {}),
      (139.308, 'TRAINING · TIME · HEALTH', 'clip', 'levy_live_board.mp4', {}),
      (149.518, 'UNCERTAINTY', 'warning', '', {}),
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
        end=specs[i+1][0] if i+1<len(specs) else 215.2
        shots.append(dict(extra, start=float(edit_time(spoken_time(start))), end=float(edit_time(spoken_time(end))), kind='dark',
                          title=title, visual=visual, src=src, chapter=''))
    assert all(0 < sh['end']-sh['start'] <= 9 for sh in shots)
    return [], shots, TOTAL_DURATION

if __name__ == '__main__':
    _, shots, total = build_timeline()
    print(f'{len(shots)} shots, {total:.2f}s, {round(total * FPS)} frames')
