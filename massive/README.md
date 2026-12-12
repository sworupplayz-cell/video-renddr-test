# The World's Largest Chess Setups Are Absolutely Massive!

**Production master:** widescreen 1920×1080, 30 fps, approximately 4:42, H.264 video with stereo AAC, original music and natural-phrase English subtitles. The finished deliverable is the `THE_WORLDS_LARGEST_CHESS_SETUPS` artifact of the **Produce the Chess Setups documentary** GitHub Actions run; the successful run also stages the verified MP4 for the editor's Google Drive transfer.

## Editorial

The video compares Dr. Bill Taylor's Medicine Hat Guinness record with Norway Chess and Stavanger's MegaChess project, following the approved narration. Real silent site/reference footage is cut from the user's supplied Medicine Hat and Stavanger source videos. Verified free Pexels footage is used only as clearly generic illustrative B-roll. Natural Earth cartography and individually credited CC0/Unsplash/CC BY photographs support the location and history panels. Subtitles follow the actual spoken VO while correcting the Vosk word-recognition noise against the script (including **“just over 19 feet”**).

The two explicitly captioned `ILLUSTRATIVE 3D SCALE MODEL` cutaways are original CGI scale studies, not photos or reconstructions of either site's real chessmen. Bobby Fischer's image is dated New York, 1972. Boris Spassky's selected archival portrait is dated Amsterdam, 1973, and is deliberately identified as three years after the match rather than misrepresented as a 1972 photograph. The separate St. Louis single-king reference clip is **not** used to depict Medicine Hat or Norway. See [`credits.json`](credits.json) and [`timeline.json`](timeline.json) for source pages, cut selection, timing and provenance.

## Reproducible chunk-render workflow

A trusted branch push verifies the source media and Pexels license page/metadata, prepares narration/music, then fans out four parallel 1080p render jobs. Each worker burns in the corresponding natural-phrase caption window over two chapters. The final job concatenates the four CFR30 chunks without re-encoding, muxes the mastered dialogue and score, validates H.264/AAC, resolution, frame rate, duration and full-file decode, and publishes a 14-day downloadable video artifact. A SHA-256-checked GitHub transfer is staged independently of branch history for the Drive uploader. Original Drive media and its sharing permissions are not modified.

The final source index, credit manifest and technical probe report are placed with the downloadable MP4. For input IDs and checksums, see `assets/shots/reels.json` and the Actions proof sheets.
