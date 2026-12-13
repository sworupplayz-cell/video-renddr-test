#!/usr/bin/env python3
"""Build the 30s low-poly giraffe reel:  giraffe.json -> giraffe.mp4  (1080x1920, 30fps).

    python3 giraffe_build.py giraffe.json

The scene is giraffe.html (a custom scene for the /low-poly skill). The kit setup
(three.js, Playwright/Chromium, GSAP) must have run once before this builds.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'kit'))
import anim  # noqa: E402

DEFAULTS = {}


def check(spec):
    caps = spec.get('caps')
    if not isinstance(caps, list) or not caps:
        sys.exit('spec needs a "caps" list of caption strings')
    for c in caps:
        if len(c) > 26:
            print(f'note: "{c}" is long; it may overflow. Keep captions under ~26 characters.')


if __name__ == '__main__':
    anim.build(HERE / 'giraffe.html', DEFAULTS,
               duration=lambda s: float(s.get('duration', 30.0)),
               three=True, check=check)
