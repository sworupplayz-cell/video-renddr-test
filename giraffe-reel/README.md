# Why are giraffes so tall? — a 30 s low-poly explainer reel

Built on the recipe from [`claude-animation-skills`](../claude-animation-skills) (the `/low-poly`
and `/zach-d-films` skills): render 3D at 360x640 and scale 3x with no smoothing, snap vertices to a
coarse grid, dither the colours, draw every texture as tiny pixel art in code, and keep one small
yellow caption with a thin black outline.

The scene is new: savanna, acacias, a herd of giraffes, a calf, an antelope, a waterhole and a
dusky sky — all boxes, tapered cylinders and cones in three.js. Eight shots, a Kokoro voiceover,
word-timed captions, a pad-and-strings bed and synthesised sound effects. 1080x1920, 30 fps.

```
giraffe-reel/
  index.html            the page the renderer drives: canvas, caption, fade
  script.json           the eight narration lines (the whole edit hangs off their timing)
  src/ps1.js            the retro look: vertex snap + Bayer dither + nearest-neighbour upscale
  src/textures.js       pixel-art textures, all drawn in code
  src/giraffe.js        giraffes (posables), an acacia, a person, an antelope, rocks, tufts
  src/world.js          sky, sun, stars, the plain, treelines, scatter helpers
  src/shots.js          the edit: eight shots with their own camera work
  tools/build_audio.py  Kokoro voice -> word timings -> music + effects -> audio/soundtrack.wav
  tools/build_timing.py voice timings -> timing.js (shot boundaries, captions, fades)
  tools/render.mjs      headless Chromium -> PNG frames (or a quick mp4)
  tools/stitch.py       frames + soundtrack -> out/giraffes-tall-1080p30.mp4
  tools/setup.sh        three.js + Playwright Chromium, pulled from the repo's kit
  tools/build_all.sh    all of the above, in order
  giraffe_colab.ipynb   the same render, driven from a Colab notebook
```

## The finished film

The last CI run put the film on the branch and on the release page:

* `preview/giraffes-tall-1080p30.mp4` — 31.28 s, 1080x1920, 30 fps, AAC stereo (33.8 MB)
* [release **giraffe-film**](https://github.com/sworupplayz-cell/video-renddr-test/releases/tag/giraffe-film)
  — the film, its contact sheet and the soundtrack
* [release **giraffe-preview**](https://github.com/sworupplayz-cell/video-renddr-test/releases/tag/giraffe-preview)
  — the QA contact sheet and a short sample clip

`preview/qa-sheet.jpg` is the two-stills-per-shot sheet the workflow publishes every time, and
`preview/contact.jpg` is the eight-frame sheet taken from the finished film.

## Render it on GitHub (recommended)

Actions → **Render giraffe reel (low-poly 3D)** → **Run workflow**.

1. Leave **stills_only** off for the full film. It first renders the voice + audio, then a QA pass
   of two stills per shot, then eight parallel chunk jobs (frames), then stitches everything into
   one artifact: **giraffes-tall-1080p30**.
2. To preview the look first, run it with **stills_only** on: you get the **giraffe-stills**
   artifact (16 stills + a contact sheet) in a few minutes, no full render.
3. **subs** on also draws the caption in the bottom third, for YouTube.
4. Every push that touches `giraffe-reel/` runs the stills pass automatically.

The jobs try the runner's GPU first (`GL=egl`); any chunk that fails falls back to the software
renderer by itself.

## Render it in Colab

Open `giraffe_colab.ipynb` in Colab and run the cells. It clones this repo, installs Node +
Chromium + ffmpeg, then draws the film **inside the notebook** — no GitHub token needed. If the
small iframe cannot show it, the notebook switches to the headless renderer and downloads the mp4
instead. Google Drive is offered as a save target (optional).

## Render it locally

Needs Node 18+, ffmpeg, Python 3.10–3.13 (the voice), and the repo's kit checked out at
`../claude-animation-skills` (or `_kit/`):

```bash
cd giraffe-reel
python3 tools/build_audio.py        # first run downloads ~1 GB of voice models into the kit
python3 tools/build_timing.py
bash tools/setup.sh                 # three.js + Playwright Chromium
node tools/render.mjs shots 0.35,0.8 "" stills   # look at these before the long render
GL=swiftshader node tools/render.mjs frames 30    # all frames -> tmp/frames
python3 tools/stitch.py                           # -> out/giraffes-tall-1080p30.mp4
```

A live preview: `python3 -m http.server 8000` in this folder, open `index.html` and click to play
(it plays `../out/...`'s soundtrack from `out/soundtrack.wav` if present).

## The script

| # | Shot | Line |
|---|------|------|
| 1 | a giraffe against the dusk, ears flicking | Why are giraffes so tall? |
| 2 | the head buried in an acacia crown | Because their food is up there. |
| 3 | the neck against a man standing beside it | A giraffe's neck is longer than a man is tall. |
| 4 | folded down to a waterhole, eyes in the dark | But that height comes at a price. |
| 5 | the chest beats, a lit pipe climbs the neck | And its heart has to pump blood two meters straight up. |
| 6 | two males swing their necks at each other | Males fight by swinging their necks like hammers. |
| 7 | a newborn finds its feet | Every calf starts life with a two meter fall. |
| 8 | the pair walk into the sun | It worked. Just long enough. |

The film is exactly 30 s: `build_audio.py` fits the read to that length (speed first, then the
pauses between lines), `build_timing.py` takes the duration to be the target, and the mix is built
to the edit's own duration so the picture and the soundtrack always agree.

Facts follow the usual giraffe biology: a neck around 1.8–2 m, a ~11 kg heart, males "necking" to
settle fights, calves dropping about 2 m at birth, and the awkward splayed-leg drink.
