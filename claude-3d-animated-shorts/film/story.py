#!/usr/bin/env python3
"""Story -> scene plan compiler. One short JSON per topic in, a renderable plan out.

A *story* is the only thing a new video needs (plans/<slug>.story.json):

  {
    "slug": "reply-all",
    "title": "Reply All",
    "fps": 30, "size": [1080, 1920],
    "grade": {"sat": 1.16, "con": 1.2, "warm": 0.07, "vig": 0.6, "exp": 0.46},
    "sets": {
      "office": {"kind": "interior", "wall": "#5f9a8c", "side": "#c9a77c",
                 "floor": ["#b98552", "#a8754a"], "planks": true, "decor": "board",
                 "furnish": [["table_long", -2.1, -23.6], ["desk", 2.1, -23.6], ["plant", 8.3, -24.6]]},
      "street": {"kind": "outdoor", "ground": "#8fae5a", "horizon": "#cfe3f2", "road": "#8c8a86",
                 "scenery": [["tree", -7, -30, 1.2], ["bush", 4, -24, 1]]}
    },
    "cast": [{"id": "r", "look": "vest"}, {"id": "b", "look": "boss", "scale": 0.9}],
    "shots": [
      {"set": "office", "line": "Narration for this beat.",
       "who": ["r", "t"], "pose": "type", "mood": "calm",
       "camera": {"type": "crane"},                 // optional: the grammar picks one
       "cards": [{"text": "MEETING AT 9", "at": 0.6, "for": 2.5}]}
    ]
  }

Nothing here is topic-specific: sets are palettes + furnishing nouns, cast are looks, and the
shot list is what happens. Camera work, staging, captions and timings are derived:

  * a shot without `camera` gets one from the camera grammar, in order, so consecutive beats
    do not look alike;
  * a shot without `at`/`face` gets staged round the set's working area, first actor = focus;
  * a shot with `line` is as long as its narration (film/timing-en.json (voice clip lengths)),
    a shot with `hold` is that many seconds, and a missing `line`/`hold` gets `hold: 2.4`;
  * cards with `at`/`for` are placed relative to the shot start.

`python3 film/film.py plan plans/<slug>.story.json` writes the director's plan; until the
voice clips exist the timings are estimates from the text (13.5 characters/second).
"""
import json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # claude-3d-animated-shorts/
ENGINE = ROOT / 'engine'

LEAD = 0.35          # silence before the first word of a line (matches timeline.py)
TAIL = 0.45
CPS = 13.5           # characters per second, only used when a line has no clip yet
END_CARD = 1.4       # tail after the last line, so the last card can breathe

# the camera grammar: one per shot, in this order, skipping repeats
GRAMMAR = ['intro', 'close', 'orbit', 'reaction', 'wide', 'tracking', 'crane', 'still']

# looks the rig understands (engine/director.js LOOKS); a story may also pass a full look object
LOOKS = ['hoodie', 'vest', 'boss', 'polo', 'orange', 'yellow', 'leader', 'teal', 'plain',
         'red', 'green', 'navy', 'plum', 'tan']

# where actors stand if the shot does not say: the working area of an interior/outdoor set
STAGE_Z = -22.0
SLOTS = [(-0.4, STAGE_Z), (2.5, STAGE_Z), (-2.9, STAGE_Z), (4.2, STAGE_Z - 0.4), (-4.9, STAGE_Z - 0.4)]
SIT_SLOTS = [(-2.1, STAGE_Z - 1.6), (2.1, STAGE_Z - 1.6)]


def fail(msg):
    sys.exit('story: ' + msg)


def load(path):
    p = Path(path)
    if p.resolve().parent != (ROOT / 'plans').resolve() and not p.exists():
        fail(f'no such story file: {p}')
    story = json.loads(p.read_text())
    for k in ('slug', 'shots'):
        if k not in story:
            fail(f'missing "{k}"')
    story.setdefault('title', story['slug'].replace('-', ' ').title())
    story.setdefault('fps', 30)
    story.setdefault('size', [1080, 1920])
    story.setdefault('sets', {'stage': {'kind': 'interior', 'wall': '#5f9a8c', 'floor': ['#b98552', '#a8754a']}})
    story.setdefault('cast', [{'id': 'A', 'look': 'plain'}])
    return story


def estimate(text):
    return round(max(2.0, len(text) / CPS) + LEAD + TAIL, 3)


FFMPEG = os.environ.get('FFMPEG') or next(
    (str(p) for p in [ROOT / '.venv' / 'bin' / 'ffmpeg', Path('/usr/bin/ffmpeg')] if p.exists()), 'ffmpeg')


def clip_seconds(path):
    """Length of a recorded line, read with the same tool timeline.py uses (ffmpeg)."""
    try:
        out = subprocess.run([FFMPEG, '-hide_banner', '-i', str(path)], stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True).stdout
    except OSError:          # no ffmpeg here: fall back to the timing sheet
        return None
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', out)
    if not m:
        return None
    h, mm, ss = m.groups()
    return round(int(h) * 3600 + int(mm) * 60 + float(ss), 3)


def load_lines(story):
    """Beat timings: a recorded clip is the truth; anything unrecorded is estimated from its text.

    Clips are the only input (film/vo-NN.mp3, one per narrated beat, in story order), so a story
    re-times itself whenever a recording lands, and two stories can never steal each other's pace.
    """
    out, cursor, n = [], 0.0, 0
    for shot in story['shots']:
        line = shot.get('line')
        if not line:
            continue
        n += 1
        vo = ROOT / 'film' / 'vo' / story['slug'] / f'vo-{n:02d}.mp3'
        clip = clip_seconds(vo) if vo.exists() else None
        if clip:                                  # exact: the clip the narration will use
            rec = {'text': line, 'start': round(cursor + LEAD, 3), 'end': round(cursor + LEAD + clip, 3), 'clip': clip}
        else:                                     # draft timing from the text
            d = estimate(line)
            rec = {'text': line, 'start': round(cursor + LEAD, 3), 'end': round(cursor + LEAD + d, 3), 'clip': None}
        rec['vo'] = f"vo/{story['slug']}/{vo.name}"   # relative to film/, which is what build_audio reads
        cursor = rec['end']
        out.append(rec)
    return out


def norm_color(c, default):
    return c if isinstance(c, str) else default


def story_sets(story):
    sets = {}
    for name, spec in story['sets'].items():
        s = dict(spec)
        s.setdefault('kind', 'interior')
        if s['kind'] == 'interior':
            s.setdefault('w', 18)
            s.setdefault('zb', -26)
            s.setdefault('zf', -11)
            s.setdefault('h', 4.2)
            s.setdefault('wall', '#5f9a8c')
            s.setdefault('side', '#c9a77c')
            s.setdefault('floor', ['#b98552', '#a8754a'])
            s.setdefault('decor', 'board')
        else:
            s.setdefault('ground', '#8fae5a')
            s.setdefault('horizon', '#cfe3f2')
        # furnish / scenery entries: [noun, x, z] or [x, z] with the noun first — same thing
        sets[name] = s
    return sets


def resolve_cast(story):
    cast = []
    for c in story['cast']:
        rec = dict(c)
        if isinstance(rec.get('look'), str) and rec['look'] not in LOOKS:
            fail(f"cast {rec.get('id')}: unknown look '{rec['look']}' (have: {', '.join(LOOKS)})")
        rec.setdefault('scale', 0.8)
        cast.append(rec)
    return cast


def _auto_camera(kind, px, pz, fov_hint=48):
    """Cameras that are computed from the focus actor's position (all others are subject-relative)."""
    if kind == 'intro':
        return {'type': 'intro', 'x': px - 6.2, 'y': 4.2, 'z': pz + 13.0,
                'x2': px - 2.2, 'y2': 2.5, 'z2': pz + 8.4, 'fov': 58, 'fovTo': 48}
    if kind == 'wide':
        return {'type': 'wide', 'from': [px + 1.9, 1.95, pz + 4.4], 'to': [px + 0.5, 1.9, pz + 4.0],
                'target': [px + 0.25, 1.3, pz], 'fov': 48}
    if kind == 'tracking':
        return {'type': 'tracking', 'from': [px + 3.8, 1.75, pz + 3.8], 'to': [px - 0.8, 1.75, pz + 3.8], 'fov': 46}
    if kind == 'crane':
        return {'type': 'crane', 'from': [px + 0.5, 1.65, pz + 3.3], 'to': [px + 1.2, 3.2, pz + 4.4],
                'target': [px + 0.2, 1.35, pz], 'fov': 44, 'fovTo': 52}
    if kind == 'still':
        return {'type': 'still', 'from': [px + 0.9, 1.55, pz + 3.2], 'target': [px, 1.25, pz], 'fov': 46}
    if kind == 'close':
        return {'type': 'close', 'offset': [0.85, 0.0, 2.7], 'aim': [0, -0.05, 0], 'fov': 42}
    if kind == 'reaction':
        return {'type': 'reaction', 'punch': True, 'offset': [1.35, 0.12, 3.5], 'fov': 46}
    if kind == 'orbit':
        return {'type': 'orbit', 'r0': 4.4, 'r1': 3.2, 'a0': 0.9, 'a1': 0.2, 'y': 1.9, 'fov': 44}
    return {'type': 'static', 'from': [px, 1.7, pz + 4.0], 'target': [px, 1.2, pz], 'fov': 46}


def stage_actors(story, shot, cast_by_id):
    """Resolve each actor's position/pose/mood; the first listed actor is the focus."""
    who = shot.get('who') or (shot.get('cast') if isinstance(shot.get('cast'), list) else None)
    if not who and shot.get('role'):
        who = [shot['role']]
    if not who:
        who = [story['cast'][0]['id']]
    explicit = shot.get('actors') or []
    acts, used = [], 0
    for i, cid in enumerate(who):
        given = next((a for a in explicit if a.get('who') == cid), {})
        pose = given.get('pose', shot.get('pose', 'stand'))
        if isinstance(pose, list):
            pose = pose[min(i, len(pose) - 1)]
        if 'at' in given:
            at = given['at']
        elif 'at' in shot and i == 0:
            at = shot['at']
        elif pose == 'sit':
            at = SIT_SLOTS[used % len(SIT_SLOTS)]; used += 1
        else:
            at = SLOTS[used % len(SLOTS)]; used += 1
        a = {'who': cid, 'at': [round(float(at[0]), 3), round(float(at[1]), 3)],
             'pose': given.get('pose', pose),
             'mood': given.get('mood', shot.get('mood', 'calm')),
             'focus': given.get('focus', i == 0)}
        if 'face' in given or 'face' in shot:
            f = given.get('face', shot.get('face'))
            if isinstance(f, list) and len(f) == 2:
                a['face'] = f
            elif isinstance(f, str) and f != 'camera' and f in cast_by_id:   # look at that actor
                a['_look_at'] = f
        if 'speed' in given:
            a['speed'] = given['speed']
        if 'walk' in given or shot.get('walk') == cid:
            w = given.get('walk', shot.get('walk'))
            a['pose'] = 'walk'
            a['from'] = w if isinstance(w, list) else [at[0] - 2.4, at[1] + 1.0]
            a['dur'] = given.get('dur', 2.0)
        acts.append(a)
    # A 9:16 frame is narrow: a long line of people cannot be shown at a readable size, and a
    # squeezed line hides everyone behind the focus. So when the story's blocking is too wide,
    # re-block the group as an arc round the focus — left, right, then the next pair forward —
    # which reads as a huddle and still fits the frame. `blocking: "keep"` opts out.
    if len(acts) > 1 and shot.get('blocking') != 'keep':
        fx, fz = acts[0]['at']
        spread = max(abs(a['at'][0] - fx) for a in acts[1:])
        if spread > 2.0:
            # keep the arc inside the same half-width so the widest lens still holds everyone
            offs = [(0.95, 0.45), (-0.95, 0.45), (1.65, 0.95), (-1.65, 0.95), (0.0, 1.15)]
            others = [a for a in acts[1:] if a['pose'] not in ('sit', 'type')]
            for i, a in enumerate(others):
                dx, dz = offs[i % len(offs)]
                a['at'] = [round(fx + dx, 3), round(fz + dz, 3)]
                a['face'] = [round(fx, 3), round(fz, 3)]     # turn toward the focus, i.e. the lens
            # a silent two-shot blocks its pair side by side rather than in an arc
            if not shot.get('line') and len(acts) == 2:
                a = acts[1]
                a['at'] = [round(fx + (2.0 if a['at'][0] >= fx else -2.0), 3), round(fz + 0.15, 3)]
                a.pop('face', None)
    return acts


def compile_plan(story, lines):
    cast = resolve_cast(story)
    cast_by_id = {c['id']: c for c in cast}
    sets = story_sets(story)

    shots_out, cursor = [], 0.0
    line_i = 0
    gi = 0
    for idx, shot in enumerate(story['shots']):
        if shot.get('set') and shot['set'] not in sets:
            fail(f"shot {idx + 1}: unknown set '{shot['set']}'")
        setname = shot.get('set') or list(sets)[0]

        # ---- timing: narration drives it, otherwise the plan says how long to hold
        if shot.get('line'):
            ln = lines[line_i]; line_i += 1
            t0 = round(ln['start'] - LEAD, 3)
            t1 = round(ln['end'] + (shot.get('pad') or TAIL), 3)
            say = [[ln['start'], ln['end']]]
        else:
            t0 = round(cursor, 3)
            t1 = round(cursor + float(shot.get('hold', 2.4)), 3)
            say = shot.get('say') or []
        t0 = max(t0, cursor) if idx else t0
        t1 = max(t1, t0 + 1.2)
        cursor = t1

        acts = stage_actors(story, shot, cast_by_id)
        # 'face: "b"' means look at b: resolve once everyone is placed
        pos = {a['who']: a['at'] for a in acts}
        for a in acts:
            if '_look_at' in a:
                tgt = pos.get(a.pop('_look_at'))
                if tgt:
                    a['face'] = tgt
        for a in acts:
            if 'say' not in a and say:
                a['say'] = say

        # ---- camera: explicit wins, else the grammar rotates
        cam = shot.get('camera')
        if not cam:
            kind = GRAMMAR[gi % len(GRAMMAR)]; gi += 1
            fx, fz = acts[0]['at'] if acts else (-0.4, STAGE_Z)
            cam = _auto_camera(kind, fx, fz)
        elif not cam.get('type'):
            kind = GRAMMAR[gi % len(GRAMMAR)]; gi += 1
            fx, fz = acts[0]['at'] if acts else (-0.4, STAGE_Z)
            cam = {**_auto_camera(kind, fx, fz), **cam}

        cards = []
        for c in shot.get('cards') or []:
            c = dict(c) if isinstance(c, dict) else {'text': str(c)}
            a = float(c.get('at', 0.4)) + t0
            b = a + float(c.get('for', 2.6))
            cards.append({'text': c['text'], 'a': round(a, 3), 'b': round(min(b, t1), 3),
                          'y': c.get('y', 250), 'sz': c.get('sz', 96), 'color': c.get('color', '#ffe36b')})

        shots_out.append({'t0': t0, 't1': t1, 'set': setname, 'camera': cam,
                          'actors': acts, 'cards': cards,
                          'caption': shot.get('caption', True)})

    end = round(max(s['t1'] for s in shots_out) + END_CARD, 3)
    plan = {
        'title': story['title'], 'slug': story['slug'],
        'fps': story['fps'], 'size': story['size'],
        'timeline': f"film/lines-{story['slug']}.json",
        'grade': story.get('grade', {'sat': 1.16, 'con': 1.2, 'warm': 0.07, 'vig': 0.6, 'exp': 0.46}),
        'look': story.get('look', 'day'),
        'hemi': story.get('hemi', 0.5),
        'sets': sets, 'cast': cast, 'shots': shots_out, 'duration': end,
    }
    return plan


def summary(story, plan, lines):
    print(f"story {story['slug']!r}: {len(story['shots'])} shots, {len(lines)} narrated, "
          f"{plan['duration']:.1f}s at {plan['fps']} fps {plan['size'][0]}x{plan['size'][1]}")
    print(f"  sets: {', '.join(plan['sets'])}")
    print(f"  cast: " + ', '.join(f"{c['id']}={c.get('look') if isinstance(c.get('look'), str) else 'custom'}" for c in plan['cast']))
    for i, (shot, line) in enumerate(zip(plan['shots'], lines + [None] * len(plan['shots']))):
        cam = shot['camera'].get('type')
        tags = ', '.join(a['who'] + '/' + a['pose'] for a in shot['actors'])
        txt = (line or {}).get('text', '')
        print(f"  {i + 1:2d}. {shot['t0']:6.2f}-{shot['t1']:6.2f}s  {shot['set']:<10} {cam:<9} {tags}"
              + (f"  | {txt[:58]}" if txt else '  | (visual)'))
    missing = [ln['vo'] for ln in lines if not (ROOT / 'film' / ln['vo']).exists()]
    if missing:
        print(f"  voice still to record: {', '.join(missing)}")
