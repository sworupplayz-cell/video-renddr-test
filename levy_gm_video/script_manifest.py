"""Canonical narration script and clip layout for the Levy Rozman GM video."""
import json
import os
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
TIMING_JSON = os.path.join(AUDIO_DIR, "vo_timing.json")

LEAD_IN_S = 0.25
OUTRO_TAIL_S = 1.60

# (filename, pause_after_seconds, chapter_label, exact_script_text)
SEGMENTS = [
    (
        "vo_01.mp3",
        0.45,
        "PROLOGUE",
        "Levy Rozman has beaten hundreds of Grandmasters, teaches millions of people how to play chess, "
        "and is probably one of the most recognizable chess players on the internet. But here's something interesting. "
        "Despite all of that, he's still an International Master. And today, we're going to use mathematics "
        "to calculate how likely he actually is to become a Grandmaster before he dies.",
    ),
    (
        "vo_02.mp3",
        0.45,
        "01 · THE REQUIREMENTS",
        "First, let's look at the requirements. To become a Grandmaster, Levy needs a FIDE classical rating "
        "of at least 2500 and three Grandmaster norms. A norm isn't just winning a tournament. It requires "
        "an exceptional performance, usually at least a 2600 performance rating against a sufficiently strong "
        "and internationally diverse group of opponents.",
    ),
    (
        "vo_03.mp3",
        0.45,
        "02 · THE RATING GAP",
        "Now, according to his December 2026 FIDE rating, Levy currently sits at 2318. That means he needs "
        "another 182 rating points just to reach the rating requirement. And here's where things get interesting. "
        "His highest-ever classical rating was 2421, which he achieved back in 2018, when he was just 22 years old. "
        "So even at his absolute peak, he was still 79 points away from the required rating.",
    ),
    (
        "vo_04.mp3",
        0.45,
        "03 · THE MATH",
        "But let's calculate how long it could take. Imagine Levy improves by 20 rating points every year. "
        "At that rate, gaining 182 points would take approximately 9 years. If he improves by just 10 points "
        "per year, it would take more than 18 years. And that's assuming he keeps improving consistently, "
        "which is extremely difficult at this level.",
    ),
    (
        "vo_05.mp3",
        0.45,
        "04 · THE NORMS",
        "But rating isn't even the biggest problem. Remember those three Grandmaster norms? Levy needs to "
        "perform at a Grandmaster level in three separate qualifying tournaments. Even reaching 2500 doesn't "
        "automatically make someone a Grandmaster.",
    ),
    (
        "vo_06.mp3",
        0.55,
        "05 · THE STATISTICS",
        "Now, let's look at some statistics. A Chess.com analysis examined 281 International Masters who were "
        "between 28 and 32 years old and rated between 2280 and 2370. These players were in a similar position "
        "to Levy. And guess how many became Grandmasters within the following five years? Just one.",
    ),
    (
        "vo_07.mp3",
        0.50,
        "05 · THE STATISTICS",
        "That's approximately a 0.36% success rate, or roughly one in 281.",
    ),
    (
        "vo_08.mp3",
        0.45,
        "05 · THE STATISTICS",
        "Of course, this doesn't mean Levy personally has exactly a 0.36% chance. He's an individual with "
        "different circumstances, training opportunities and competitive experience. But it does show just "
        "how difficult this journey can be.",
    ),
    (
        "vo_09.mp3",
        0.50,
        "06 · OCTOBER 2026",
        "And there's one more interesting detail. In an October 2026 interview, Levy himself reportedly "
        "admitted that he probably would never become a Grandmaster, mentioning how difficult it is to "
        "compete with younger players who have enormous amounts of energy and time to dedicate to chess.",
    ),
    (
        "vo_10.mp3",
        OUTRO_TAIL_S,
        "07 · VERDICT",
        "So, what's the final verdict? Mathematically, becoming a Grandmaster is still possible for Levy. "
        "But based on his current rating, the remaining requirements and the statistics of similar players, "
        "the odds are clearly against him. And honestly, even if Levy never gets that Grandmaster title, "
        "there's something pretty ironic about the fact that a man who has taught millions of people chess "
        "might never officially become one of the strongest titles in the game.",
    ),
]

# Keywords rendered in restrained warm gold inside lower-third captions
HIGHLIGHT_WORDS = {
    "2500", "2600", "2318", "182", "2421", "2018", "22", "79",
    "20", "9", "10", "18", "281", "28", "32", "2280", "2370",
    "0.36%", "2026", "grandmaster", "grandmasters", "international",
    "one", "three", "never", "ironic", "millions",
}


def _probe_duration(path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path,
        ],
        text=True,
    ).strip()
    return float(out)


def build_audio_layout(use_ffprobe: bool = False):
    """Return (layout_list, total_duration_s) with exact segment start/end times."""
    cached = {}
    if os.path.exists(TIMING_JSON):
        with open(TIMING_JSON, "r", encoding="utf-8") as f:
            cached = json.load(f)

    layout = []
    cur = LEAD_IN_S
    for idx, (fname, pause_after, chapter, text) in enumerate(SEGMENTS):
        fpath = os.path.join(AUDIO_DIR, fname)
        if not use_ffprobe and fname in cached:
            dur = float(cached[fname]["dur"])
            pauses = cached[fname].get("pauses", [])
        else:
            dur = _probe_duration(fpath)
            pauses = cached.get(fname, {}).get("pauses", [])
        layout.append({
            "idx": idx,
            "file": fname,
            "path": fpath,
            "start": round(cur, 4),
            "end": round(cur + dur, 4),
            "duration": round(dur, 4),
            "pause_after": pause_after,
            "chapter": chapter,
            "text": text,
            "pauses": pauses,
        })
        cur += dur + pause_after

    total_dur = round(cur, 4)
    return layout, total_dur
