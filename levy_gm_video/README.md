# Levy Rozman GM documentary — original-narration revision

The 1080p30 revision reuses the mixed soundtrack extracted from the user's original video, including its narration and existing music. Its wording differs from the prior newly narrated edit. `original/original.en.srt` contains the source video's matching captions; `original_audio_build.py` copies these cues and trims the original soundtrack to 209.2 seconds with a short end fade. No second music bed is added.

`timeline.py` places visual changes at the original narration's timecodes rather than scaling the previous edit. The renderer uses short moving cross-dissolves between distinct shots, with simple cuts between phases of the same graphic. Subtitles are drawn after the transitions. The unverified 281-player claim is explicitly labeled unconfirmed and no personal probability is asserted.

`.github/workflows/render-levy-gm.yml` plans eight chunks, prepares the soundtrack and subtitles, renders in parallel, stitches and checks the MP4, then uploads an Actions artifact. Google Drive upload in Actions remains optional and requires configured credentials and folder secrets.

`clips/` contains muted excerpts from the user's reference folder; `stills/` contains supporting editorial imagery. `audio/` and `audio_build.py` retain the previous synthesized-voice edit and are not used in this revision.
