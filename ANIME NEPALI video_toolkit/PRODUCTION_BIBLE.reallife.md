# The Great Molasses Flood (1919) — Production Bible

Frame-by-frame forensics and production spec of the demo short:
1080×1920 @ 30 fps, 56.54 s, 16 scenes, 74 caption cues, 16 credits + sources,
CRF 18, bitrate capped 14 Mbit/s / 28 Mbit/s bufsize, mastered −14 LUFS audio.

Renders from `demo/shotlist.json` via `shotlist_to_project.py` → `demo/project.json`
→ `render_video.py demo/project.json --out demo/out/molasses_flood_demo.mp4`.

## Verified story facts

- **When / where:** Jan 15, 1919, ~12:30 p.m., 529 Commercial Street, Boston's North End.
- **The tank:** built 1915 by Purity Distilling (USIA); 50 ft tall, 90 ft diameter, up to 2.3 million US gal of molasses; leaked from the start; steel about half the needed thickness; never properly tested.
- **The burst:** ~25 ft high wave, ~160 ft wide, ~35 mph; crushed buildings and buckled the elevated train tracks.
- **Casualties:** 21 dead, ~150 injured.
- **Aftermath:** auditor Hugh W. Ogden ruled USIA responsible in 1925 (~$628,000 in damages); class action was one of the first; led to engineers signing/sealing building plans.
- **Today:** site is Langone Park with a plaque.
- **Quote (Nicole Sharp, fluid dynamics researcher, NBC News 2019):** "When the tank broke and the molasses exploded, there was no outrunning it."

Sources: en.wikipedia.org/wiki/Great_Molasses_Flood; NBC News (2019); Boston.gov; WCVB; AP.

## Demo assets (`demo/assets/web/molasses/manifest.json`)

- #4 / #28 Boston Daily Globe front page (PD); #14 / #26 / #18 headlines; #2 / #27 wreckage;
  #3 / #12 / #22 / #23 elevated railway damage; #11 tank-scale diagram; #13 plaque;
  #25 detail map; #19 "Police scout theory of bomb plot".
- Derivatives: `01p_aftermath_vehicles.jpg` (#1, crop 0.135,0.065,0.945,0.935),
  `21p_tank_before_crop.jpg` (374×202, crop 0.315,0.066,0.789,0.264).
- Map: `demo/assets/web/map/north_end_site.jpg` (1536×2048, zoom 17; pin on Langone Park,
  focus [0.6046, 0.5118]).
- Clip: `demo/assets/web/boston_clip/` (PD Mark 1.0 footage, H.264 1440×1080 @ 24 fps;
  title card 0–12 s; clean crowd from 14.7 s; Roosevelt close-ups 25–32 s; soldiers 36–42 s).

## Caption & design system

- Caption preset `classic_yellow`: Montserrat Black, #FCE303, 8 pt black stroke,
  dead-center (y = 50%), 1–3 words per cue, 115 ms horizontal stretch-blur reveal.
  Aliases: `classic_caps` (#FDE901, ALL CAPS, spring pop), `classic_white_italic`.
- Visual language: footage-first, muted documentary grades (`archival_bw`, `muted_news`),
  subtle film grain (0.045) + vignette (0.22), Ken Burns pushes on stills,
  card zoom + wiggle on documents. No anime VFX.
- Transitions per shot: whip / zoom-punch / defocus / flash / dissolve cycles,
  each auto-mapped to a documentary SFX (whoosh_whip, zoom_punch, impact_boom, flash_hit).

## Pacing (strict)

- Shot duration 0.6–8.0 s (validator warns > 5.2 s); transition 0.16–0.55 s.
- `photo_ken_burns`: card_zoom 0.045, wiggle_px 3.0, wiggle_rot 0.10.
- Text scenes in the upper half; highlighter boxes at scene 4 [0.297, 0.083, 0.49, 0.021]
  and scene 11 [0.118, 0.104, 0.764, 0.024].

## Shot-by-shot breakdown (16 scenes)

| # | Time | Scene | Narration beat |
|---|------|-------|----------------|
| 1 | 0.00 | clip_punch | Boston, 1917 — molasses will drown the city |
| 2 | ~4 s | photo_ken_burns | panorama of the disaster site |
| 3 | ~9 s | map_focus | tank on the waterfront, North End |
| 4 | ~12 s | photo_ken_burns | tank-scale diagram (built in a hurry, leaked) |
| 5 | ~17 s | timeline_explainer | freeze → thaw 41°F → 12:30 PM burst |
| 6 | ~21 s | photo_ken_burns + quote_card | wave 25 ft high at 35 mph + Nicole Sharp quote |
| 7 | ~27 s | split_compare | crushed buildings / buckled elevated tracks |
| 8 | ~31 s | stat_reveal | 21 killed · 150 injured |
| 9 | ~34 s | photo_stack | rescuers waded in; cold turned syrup to a trap |
| 10 | ~37 s | photo_ken_burns × 2 | anarchist theory → steel half as thick |
| 11 | ~42 s | timeline_explainer | 1919 flood → 1925 liable → engineers sign plans |
| 12 | ~48 s | split_compare (wipe) | then / now: Langone Park plaque |
| 13 | ~53 s | sources_endcard | sources & credits |

## Audio spec

- Voice: `demo/audio/voice_final.wav` (50.68 s), 151 words aligned in `demo/alignment.json`.
- BGM: `documentary_pulse_100bpm` (−16 dB under voice, −7 dB idle).
- Master: −13.9 LUFS, LRA 2.3 LU, peak −2.5 dBFS (speech RMS −15.6 dBFS).
- One `sources_endcard`; tail 0.35 s after voiceover.

## Memory & render notes (this box: 2 GB RAM, 0 swap, 2 CPUs)

- Two-pass renderer: pass 1 encodes video-only x264 to `<tmp>/video_only.mp4` (`-an`);
  pass 2 muxes with `master_wav` (`-c:v copy`, AAC 192k, `-max_interleave_delta 1000000`,
  `-t total_dur`, `+faststart`). ffmpeg RSS stays flat at ~345 MB; the old single-pass
  mux OOM-killed at ~1.1 GB anon-rss (libavformat interleave buffer piled compressed
  video while the audio demuxer was choked).
- `shotlist_to_project.py` passes `video_maxrate`/`video_bufsize`/`x264_preset`/
  `x264_threads`/`x264_params` into project meta so they reach ffmpeg.
- Full 56.54 s master: 97.1 MB, rendered in ~298 s (5.9 render-fps); Python peak ~609 MB;
  MemAvailable never below ~451 MB during the run.
- Draft: `--draft` half-res ≤24 fps CRF 25, ~34 s for the demo.
