#!/usr/bin/env python3
"""film.py — one entry point from a topic to a finished MP4.

  python3 film/film.py plan  plans/<slug>.story.json     # story -> narration timing + engine plan
  python3 film/film.py audio                             # voice clips -> narration bed
  python3 film/film.py mux   picture.mp4 [--out x.mp4]   # picture + voice -> finished short

A story (plans/<slug>.story.json) is the only per-topic file: sets (palette + furnishing
nouns), cast (looks), and the beats with their narration. film/story.py turns it into
film/timing-en.json, film/words-en.json, film/lines-en.json and engine/plans/<slug>.plan.json
— the director's plan. Record the lines in film/vo-NN.mp3 (one per narrated beat), run
`audio`, render the plan in chunks on CI, then `mux`.

Until the clips exist the timings are estimates from the text, which is enough to render a
draft; re-running `plan` after recording re-times everything exactly.
"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # claude-3d-animated-shorts/
ENGINE = ROOT / 'engine'

sys.path.insert(0, str(HERE))
import story as story_mod               # noqa: E402


def cmd_plan(src):
    story = story_mod.load(src)
    lines = story_mod.load_lines(story)
    plan = story_mod.compile_plan(story, lines)
    story_mod.summary(story, plan, lines)

    # narration timing in the shape timeline.py writes, so build_audio.py and the captions work
    timing = [{'vo': ln['vo'], 'text': ln['text'], 'start': ln['start'], 'end': ln['end'],
               'clip': ln['clip'], 'shot': i + 1}
              for i, ln in enumerate(lines)]
    words = []
    for ln in lines:
        toks = [w for w in ln['text'].split() if w]
        speech = max(0.3, ln['end'] - ln['start'] - story_mod.TAIL)
        weights = [len(''.join(ch for ch in w if ch.isalnum())) + 2.6 for w in toks]
        total = sum(weights) or 1
        t = ln['start']
        for w, wt in zip(toks, weights):
            d = max(story_mod.MIN_WORD if hasattr(story_mod, 'MIN_WORD') else 0.16, speech * wt / total)
            words.append({'w': w, 'start': round(t, 3), 'end': round(t + d, 3)})
            t += d
        if not t <= ln['end'] + 0.01:
            words[-1]['end'] = ln['end']

    # per-slug files: several stories can live side by side, each with its own timing
    slug = story['slug']
    # only a fully recorded story updates the tracked timing sheet, and then under its own
    # name (timing-<slug>-en.json) so one story's clips never re-time another's beats
    if all(t['clip'] for t in timing):
        (HERE / f'timing-{slug}-en.json').write_text(json.dumps(timing, indent=1))
    (HERE / f'timing-{slug}.json').write_text(json.dumps(timing, indent=1))
    (HERE / f'words-{slug}.json').write_text(json.dumps(words, indent=1))
    (ENGINE / 'film' / f'words-{slug}.json').write_text(json.dumps(words, indent=1))
    (ENGINE / 'film' / f'lines-{slug}.json').write_text(json.dumps(timing, indent=1))
    out = ENGINE / 'plans' / f"{story['slug']}.plan.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=1))
    print(f"plan -> {out.relative_to(ROOT)}  (render with &plan=plans/{out.name})")
    return 0


def cmd_audio(slug=None):
    sys.path.insert(0, str(HERE))
    import build_audio                 # noqa: E402
    if not slug:
        plan = next(iter(sorted((ENGINE / 'plans').glob('*.plan.json'))), None)
        slug = plan.name[:-len('.plan.json')] if plan is not None and '--slug' not in sys.argv else slug
    sheet = ENGINE / 'film' / f'lines-{slug}.json'
    if not sheet.exists():
        sys.exit(f'no plan for {slug}: run `film.py plan plans/{slug}.story.json` first')
    return build_audio.main(['--lines', str(sheet), '--bed', str(HERE / f'{slug}-vo.m4a')])


def slug_of(path):
    """out is <slug>-<run>.mp4, so the timing sheet of that story can be found next to it."""
    import re
    m = re.match(r'([a-z0-9-]+?)-\d+$', Path(path).stem)
    return m.group(1) if m else Path(path).stem


def cmd_mux(picture, out):
    sys.path.insert(0, str(HERE))
    import build_audio                 # noqa: E402
    return build_audio.main(['--mux', str(picture), '--out', str(out),
                             '--lines', str(ENGINE / 'film' / f'lines-{slug_of(out)}.json')])


def main(argv):
    ap = argparse.ArgumentParser(prog='film.py', description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('plan', help='story -> timing + engine plan')
    p.add_argument('story')
    a = sub.add_parser('audio', help='recorded clips -> narration bed')
    a.add_argument('--slug', default=None, help='which story (default: the only plan)')
    m = sub.add_parser('mux', help='picture + narration -> finished MP4')
    m.add_argument('picture')
    m.add_argument('--out', default=None)
    ns = ap.parse_args(argv)
    if ns.cmd == 'plan':
        return cmd_plan(ns.story)
    if ns.cmd == 'audio':
        return cmd_audio(ns.slug)
    if ns.cmd == 'mux':
        out = ns.out or str(ROOT / 'demos' / Path(ns.picture).stem.replace('picture', 'short') + '.mp4')
        return cmd_mux(ns.picture, out)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
