# Any topic → a 1080p30 short, rendered by GitHub Actions

One JSON file per topic is the only thing to write. Everything else — sets, cast, staging,
camera work, captions, the frame ranges each CI machine renders, the stitch, the mux — is
derived from it.

```
plans/<slug>.story.json     the topic: sets, cast, beats, narration
film/story.py               story -> director plan (camera grammar, staging, timings)
film/film.py                one entry point: plan | audio | mux
film/vo/<slug>/vo-NN.mp3    narration clips, one per beat (Arena TTS, or any TTS)
engine/director.js          runs a plan: sets, cast, cameras, cards, word captions
engine/sets.js              sets from a palette + furnishing nouns (bundled CC0 kits)
.github/workflows/render-short.yml   plan -> chunk matrix -> render -> stitch + mux + release
```

## Write a story

```jsonc
{
  "slug": "cold-brew",                       // plans/cold-brew.story.json
  "title": "Cold Brew",
  "fps": 30, "size": [1080, 1920],
  "sets": {
    "cafe":  { "kind": "interior", "wall": "#7a5c46", "side": "#d8c3a5",
               "floor": ["#9a7b5c", "#8a6c4e"], "decor": "poster",
               "furnish": [["counter", 2.2, -23.6], ["stool", 1.0, -21.8], ["plant", -4.4, -23.4]] },
    "street": { "kind": "outdoor", "ground": "#93a86a", "road": "#8c8a86",
                "scenery": [["tree", -6, -30, 1.3], ["bush", 3.4, -25, 1]] }
  },
  "cast": [{ "id": "a", "look": "teal" }, { "id": "b", "look": "orange", "scale": 0.78 }],
  "shots": [
    { "set": "cafe", "line": "First narration beat.", "who": ["a"], "pose": "stand", "mood": "calm",
      "cards": [{ "text": "6 A.M.", "at": 0.6, "for": 2.4 }] },
    { "set": "street", "line": "Second beat.", "who": ["b", "a"], "pose": ["point", "stand"],
      "camera": { "type": "orbit" } }
  ]
}
```

Then:

```bash
cd claude-3d-animated-shorts
python3 film/film.py plan plans/cold-brew.story.json   # prints the beat sheet, writes the plan
git add plans/cold-brew.story.json engine/plans/cold-brew.plan.json && git commit -m "story: cold brew" && git push
```

The push starts the workflow: it recompiles the story, splits the film into ~140-frame
chunks (≈13 min each at 1080p30), renders them on 12 machines in parallel, concatenates,
muxes the narration, decode-checks the result and publishes the MP4 as a **release asset**
plus an artifact. Run it by hand from **Actions → Render a short → Run workflow** with a
slug to re-render a single story — or to change `chunk_frames`, width, height or fps.

### What the compiler decides for you

| what | rule |
| --- | --- |
| shot length | the recorded narration for that beat (`vo-NN.mp3`); `hold: 2.4` for a silent beat |
| camera | explicit `camera`, else the grammar rotates intro → close → orbit → reaction → wide → tracking → crane → still, framed on the focus actor |
| staging | first actor listed is the focus; the rest fall round the set's working area; `pose: sit` takes the seats |
| speaking | the focus actor's mouth flaps while its line is audible |
| captions | burned word by word from the same timing that places the lines |
| set safety | cameras are kept inside the room they shoot, so no shot frames a wall's back side |
| group shots | if the story's blocking is wider than a portrait frame can hold, the group is re-blocked as an arc round the focus and turns toward the lens; `"blocking": "keep"` opts out |
| wide / orbit | the preset frames the shot's own cast (backing off, or widening the lens when a wall is in the way), and an orbit picks the side that keeps two actors' heads apart |

Presets: `intro close orbit reaction wide tracking crane still static push`. Any of them takes
`fov`, `from`, `to`, `offset`, `target`, `dof`, `punch`.

### Sets without new assets

`kind: interior` is a floor, back + side walls, ceiling with strip lights, a window, optional
`decor` (`board` = whiteboard + clock, `poster`) and a warm fill from above. `kind: outdoor`
is ground, sky, optional `road` and `wall`. Furniture comes from the bundled Kenney / KayKit
packs through nouns, so nothing has to be modelled:

`couch couch_plain armchair chair stool table table_long table_low table_small side_table
shelf shelf_decor shelf_small cabinet cabinet_small rug rug_round rug_soft plant plant_small
cactus cactus_small lamp_floor lamp_table tv tv_cab desk screen keyboard books bookcase
picture mirror fridge stove counter toaster blender microwave sink bed bench coat_rack box
speaker ceiling_lamp wall_lamp`

`furnish: [["noun", x, z, ry, {"k": 1.2, "y": 0.9}]]` — `k` scales, `y` lifts (e.g. a screen
onto a desk). Primitive scenery for outdoors: `tree rock bush postbox pole`.

### Cast looks

`hoodie vest boss polo orange yellow leader teal plain red green navy plum tan`
(or pass a full look object:
`jacket`, `jacket2`, `pattern`, `details`, `hat`, …). Stick-figure rig, `scale` 0.78–0.9 for
adults in a 4.2 m room.

## Audio

Record the lines into `film/vo/<slug>/vo-01.mp3 … vo-NN.mp3`, one per narrated beat, in story
order (that folder is git-ignored for other MP3s, tracked here). The clips are the timing: every
plan run measures them, so a recorded beat is exact and an unrecorded one is estimated from its
text. Then:

```bash
python3 film/film.py plan plans/<slug>.story.json   # re-times the plan from the real clip lengths
python3 film/film.py audio --slug <slug>            # mixes the bed -> film/<slug>-vo.m4a
```

`film.py mux picture.mp4` pairs the rendered picture with that story's bed. CI does all three; a story
without clips still renders (timings estimated from the text) and the run reports
"Audio recorded: no".

## Local draft render

```bash
cd engine
XQ='&viewer=1&plan=plans/<slug>.plan.json' node render.cjs out/draft.mp4 540 960 30
XQ='&viewer=1&plan=plans/<slug>.plan.json' node render.cjs out/draft.mp4 1080 1920 30 3 12 27   # stills
```

Chunk locally the way CI does: `&t0=<s>&dur=<s>` sets the window, `CHUNK=0:<frames>` how much
of it to render (`CHUNK=0:$((END-START))`). A single 1080p30 frame costs ~5.7 s on a 4-vCPU
runner, ~9 s here; a 56 s film is ~1700 frames ≈ 12 chunks.

## The two stories in the repo

- `plans/reply-all.story.json` — the office film, 7 beats, all voiced in one recording batch:
  74.95 s, 17 chunks (`reply-all 17`, run 48954725513, 100 MB release asset).
- `plans/last-packet.story.json` — a different topic, a different cast and two new sets (a small
  flat at night, a field at the edge of town), also fully voiced: 34.97 s, 9 chunks
  (`last-packet 15`, run 48951336043, 53 MB release asset).

Both came out of the same pipeline with no engine changes between them: only the story JSON and
the clips differ.
