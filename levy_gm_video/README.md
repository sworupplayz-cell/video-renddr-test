# Levy Rozman — dark documentary explainer

The edit uses the original narration and its existing music; no dialogue or script has been replaced. `timeline.py` implements the approved shot list with 37 scenes, changes or new elements every 5–6 seconds, a smooth 0-to-2500 count timed to the narration, and a dark verdict table and quote card. All graphics use a charcoal/navy palette, off-white, gold, and red only for warnings. Any FIDE and El Mundo references are labeled editorial graphics, not screenshots; no actual page captures were available in the supplied assets.

`original_audio_build.py` mixes quiet transition effects underneath the existing soundtrack and masters the mix toward −17 LUFS with a −3 dB true-peak target. It preserves the matching original SRT. `render_engine.py` renders 1080p30 frames; the GitHub Actions workflow renders eight chunks, stitches, decodes and uploads the resulting artifact. Drive upload inside Actions is optional and requires configured secrets.
