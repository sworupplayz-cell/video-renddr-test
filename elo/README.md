# Nobody Will Ever Reach 4000 Elo

2560×1440, 60 fps. Seven narrated chapters plus a 15-second end slate. The voice is synthesized from the provided script at 1.1× speed. The third cut uses a new narrator and quiet pencil and piece effects only, with no music. Motion interpolation within shots; not native QHD camera sources. Set the left end screen target to the previous giant chess video and the right to the channel, from 02:00.73 to 02:15.73.

## Rating example
The visuals use the continuous logistic Elo model, not an official rating list, federation rounding or a particular server’s regulations. Expected score = 1/(1+10^((opponent−player)/400)). Change = 10 × (actual score − expected score). At +300, a win gains 1.51 and a loss costs 8.49. In the 100-win simulation the player starts at 3500, and the opponent is always 2700. After each game, update the player’s rating without rounding. Final rating 3509.634. Player pool icons are illustrative, not counts from a historical list. The title is a prediction about human play, not a proof.

## Sources
Selected picture-only excerpts supplied in the reference folder. `shots` filenames use the codes below followed by the source in-point in seconds. Confirm publishing rights with the relevant rights holders. Broadcast footage illustrates play and is not a claim that any real player attained the hypothetical ratings.

- A: Amazing-HDR-8k-SnapYT.App.mp4
- B: Best-Chess-Moments-SnapYT.App.webm (including Chess.com tournament coverage)
- C: Clips-that-made-SnapYT.App.mp4
- M: Magnus-Carlsen-Vs-SnapYT.App.mp4
- T: The-Chess-Game-SnapYT.App.mp4
- End screen thumbnail: Norway Chess from previous episode. Typography: Anton, Barlow Condensed, Montserrat (OFL); DejaVu Sans. King silhouette: Font Awesome Free, Fonticons Inc., resized/recolored, https://fontawesome.com, https://creativecommons.org/licenses/by/4.0/. See ../chess for license files.

## Render
Install `numpy pillow opencv-python-headless imageio-ffmpeg`. Run `python elo/film.py check` from the repo root to inspect a contact sheet (create `elo/media/` first), then `python elo/film.py 0` through `6` followed by `python elo/film.py stitch`. Optional: to rebuild the captions and selected clips, run `align.py` with PocketSphinx from `elo/` and then `select_clips.py` after placing original clips under `google_drive/` and creating `elo/media/`. The timeline uses 30 Hz ticks, each rendered as two separate frames.

## Second cut — chess magazine
Replaces the original diagram cards with annotated match photographs, tally marks and type on textured paper. Fonts via Fontsource: DM Serif Display Italic, Caveat Bold, Courier Prime Bold (license texts in `type/`). The original frame timings and voice takes are unchanged.
