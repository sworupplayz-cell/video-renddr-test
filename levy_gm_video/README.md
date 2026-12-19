# Levy Rozman — dark documentary explainer

The December revision preserves the original narration and matching subtitles, adds a 7.2-second end card, and retains the charcoal/navy palette. The closing audio fades after the final spoken cue, then is padded with silence for the outro. The 0–2500 counter stays aligned to the original rating cue. Rating, illustrative norm checks, source caveats, verdict reveals, and the subscriber count are animated. The norm checks illustrate the requirements; they do not state how many norms Levy has earned.

The cohort claim is unverified and is not a personal probability. No production footnotes appear in the active dark renderer. No El Mundo screenshot is claimed; a portrait accompanies the interview quote instead. The subscriber count is an explicitly dated November 2026 figure (The Observer, 14 November 2026, https://observer.co.uk/news/sport/article/levy-rozman-people-dont-realise-it-but-chess-is-bigger-than-ever). FIDE profile: https://ratings.fide.com/profile/2039877. El Mundo interview is cited in the narration; the original interview page was not independently obtained.

## Media rights limitation
The edit now uses existing Levy webcam/stream clips for motion, at the user’s request. The earlier young-player and cameraman footage remains out. The provenance and license for the webcam/stream clips are not documented, so permission must be verified before publishing. Provenance or a license grant for the remaining existing Levy portraits and tournament-hall image was not documented in this repository, and their rights have not been verified. Inclusion in a prior edit or in supplied assets is not proof of a license. Obtain permission or replace these images with properly licensed assets before publication. The original supplied narration and its underlying music are retained; their rights likewise require confirmation from the owner.

`original_audio_build.py` mixes quiet transition effects beneath the supplied soundtrack and masters toward −17 LUFS. `render_engine.py` renders 1080p30 frames; GitHub Actions renders eight chunks and stitches and decodes the result. Drive upload inside Actions requires configured secrets.

## Visual revision
The top progress bar and boxed media layout were removed. Existing clips are used muted, with restrained full-frame grading and gentle push-ins; graphics retain their existing narration timing. The video is a review copy pending rights clearance, not a cleared publication master.

## Narration timing correction
The production-note sentence at source 01:41.500–01:44.131 is removed from the original mixed audio, and the later audio, subtitles, and visuals are shifted together by 2.631 seconds. As the source is a mixed track, the background music under that sentence is also removed. The following phrase begins “Analysis of 281 International Masters”; it remains the original voice, not replacement narration. Numeric graphics now start at their spoken beats, the 9- and 18-year scenarios appear separately, and incoming shots no longer dissolve in before their cue.

## Current revision
The unsupported cohort and its surrounding source discussion are omitted in full; the later dataset-disclaimer sentence is also removed. Remaining narration and music are joined at cue boundaries, with the remaining subtitles and visuals shifted by the same cuts. Headings are horizontally centred, clips play at normal speed and loop if shorter than the scene, and visual dissolves begin after—not before—the next scene's cue. Timing was aligned to existing sentence-level subtitle cues, not verified by ear at word level.
