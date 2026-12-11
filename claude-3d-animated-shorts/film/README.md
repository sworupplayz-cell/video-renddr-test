# Reply All — the 60 s office film

A one-minute vertical short built on the same engine as the 10 s skit. The picture is
code (`engine/replyall.js`); the voice is a set of clips here; the timings are generated
from those clips. Nothing is AI video — every frame is rendered by the engine.

```
film/
  script-en.txt      the narration, one beat per paragraph (the script of record)
  timing-en.json     per line: the voice clip, the text, and the shot it belongs to
  timeline.py        clips -> word timings + line timings (engine/film/words-en.json, lines-en.json, git-ignored)
  build_audio.py     clips -> one mixed narration bed (reply-all-vo.m4a) and optional mux
  vo/reply-all/vo-01…06.mp3  narration clips (line 7 still to record)
```

## Change the film

1. Edit `script-en.txt` and `timing-en.json` (same order, one entry per line).
2. Record/replace the matching `vo-XX.mp3` (any TTS, ~13 chars per second keeps the pace).
3. `python3 timeline.py` — fails loudly if a clip is missing; `--force` lays out text only.
4. `python3 build_audio.py --mux <rendered picture>` to get the finished MP4.

`timeline.py` writes into `engine/film/` because the engine serves that folder. The word
timings are proportional to word length, not from forced alignment — good enough for the
word-by-word captions, and exact if you swap in `tools/tts.mjs` (ElevenLabs returns real
per-word times).

## Render

The film is one beat per narration line, seven beats. `frame(t)` is pure, so any range
renders independently:

```bash
cd engine
XQ='&viewer=1&film=1' node render.cjs out/film.mp4 540 960 12             # full film
XQ='&viewer=1&film=1&t0=30&dur=10' node render.cjs out/part.mp4 540 960 12  # seconds 30–40
```

Timing comes from `engine/film/lines-en.json`; the engine's `window.DUR` is the end of
the last line plus a breath.

## In CI

`.github/workflows/render-3d-film.yml` (repo root) splits the timeline into N frame
ranges, renders each on its own runner with Chromium + SwiftShader, then concatenates
the chunks and muxes `reply-all-vo.m4a`. Voice clips and timings must be committed (or
generated in a step) for CI to have them.

Measured: 66 s at 360x640/12 fps = 792 frames. Six chunks of ~2 min each; the whole
run (install + render + stitch) takes about 2.5 min wall-clock on GitHub, versus about
9 min locally on 2 vCPUs. Chrome/npm are cached between runs, and the install step is
retried twice (two of six runners failed it on network once).

Current gap: line 7 (`vo-07.mp3`) is not recorded yet, so the last ~13 s of the
rendered cut are silent. Add the clip, re-run `timeline.py`, re-render the affected
chunks, and `build_audio.py` picks it up.

## Any topic: stories

This film is now one *story* among others — see `../plans/README.md`. The workflow
`.github/workflows/render-short.yml` compiles `plans/<slug>.story.json` into a director plan and
renders it in 1080p30 chunks on GitHub Actions, then stitches and muxes it. `timeline.py` and the
`film/*.json` sheets below still serve the hand-authored `?film=1` cut of this one film.

Measured on 4-vCPU GitHub runners: ~5.7 s per 1080p30 frame, so a 56 s film (1679 frames) is 12
chunks of 140 frames, each ~13 min, ~11 min wall clock for the whole run.
