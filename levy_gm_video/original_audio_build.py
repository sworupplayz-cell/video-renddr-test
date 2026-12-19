"""Prepare the original video's mixed audio and its matching subtitle cues."""
import argparse, json, os, re, subprocess, wave, math, random, array
from timeline import build_timeline
from timeline import TOTAL_DURATION, CUTS, edit_time
from script_manifest import BASE_DIR

def timestamp(s):
    h, m, sec = s.replace(',', '.').split(':')
    return int(h)*3600 + int(m)*60 + float(sec)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out-wav', required=True)
    p.add_argument('--out-cues', required=True)
    p.add_argument('--out-srt', required=True)
    a = p.parse_args()
    src = os.path.join(BASE_DIR, 'original', 'original_audio.m4a')
    srt = os.path.join(BASE_DIR, 'original', 'original.en.srt')
    with open(srt, encoding='utf-8') as f:
        text = f.read()
    cues = []
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = block.splitlines()
        if len(lines) < 3:
            continue
        start, end = lines[1].split(' --> ')
        start, end = timestamp(start), timestamp(end)
        # Keep captions synchronized with the corresponding source-audio cuts.
        if any(start >= cut_start and end <= cut_end for cut_start, cut_end in CUTS):
            continue
        cue_text = ' '.join(lines[2:])
        cues.append({'start': edit_time(start), 'end': edit_time(end), 'text': cue_text})
    assert cues and cues[-1]['end'] < TOTAL_DURATION
    with open(a.out_cues, 'w', encoding='utf-8') as f:
        json.dump({'cues':cues}, f, ensure_ascii=False)
    def srt_time(value):
        ms = round(value*1000)
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        sec, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{sec:02},{ms:03}"
    with open(a.out_srt, 'w', encoding='utf-8') as f:
        for i, cue in enumerate(cues, 1):
            f.write(f"{i}\n{srt_time(cue['start'])} --> {srt_time(cue['end'])}\n{cue['text']}\n\n")
    # Remaining original narration and music are preserved. Very low-level synthetic
    # transition swishes are mixed underneath, then the complete mix is limited.
    sr = 48000
    samples = array.array('h', [0]) * int(TOTAL_DURATION * sr)
    rng = random.Random(42)
    _, shots, _ = build_timeline()
    for sh in shots[1:]:
        start = max(0, int((sh['start'] - .18) * sr))
        length = min(int(.22 * sr), len(samples)-start)
        for i in range(length):
            t = i / sr
            env = math.sin(math.pi * i / length) ** 2
            swish = rng.uniform(-1, 1) * .004
            pop = math.sin(2 * math.pi * (210*t - 180*t*t)) * .006 * math.exp(-t*25)
            samples[start+i] = max(-32768, min(32767, round((swish+pop)*env*32767)))
    effects_path = a.out_wav + '.effects.wav'
    with wave.open(effects_path, 'wb') as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(sr)
        out.writeframes(samples.tobytes())
    # Concatenate retained original-audio ranges with short fades at edits.
    # Speech and original music are mixed together in the source.
    starts = [0.0] + [end for _, end in CUTS]
    ends = [start for start, _ in CUTS] + [209.2]
    pieces = []
    for i, (start, end) in enumerate(zip(starts, ends)):
        length = end - start
        pieces.append(f"[0:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS,"
                      f"afade=t=in:st=0:d=0.03,afade=t=out:st={length-.03}:d=0.03[a{i}]")
    pieces.append(''.join(f"[a{i}]" for i in range(len(starts))) +
                  f"concat=n={len(starts)}:v=0:a=1[voice]")
    pieces.append("[voice][1:a]amix=inputs=2:duration=first:normalize=0,"
                  "loudnorm=I=-17:TP=-3:LRA=11,"
                  f"afade=t=out:st={edit_time(207.7)}:d=1.5,"
                  f"apad=whole_dur={TOTAL_DURATION}[out]")
    filters = ';'.join(pieces)
    subprocess.run(['ffmpeg','-y','-v','error','-i',src,'-i',effects_path,
                    '-filter_complex',filters,'-map','[out]','-t',str(TOTAL_DURATION),
                    '-ar',str(sr),'-ac','2',a.out_wav], check=True)
    os.remove(effects_path)
    print(f'Prepared original soundtrack and {len(cues)} subtitle cues.')

if __name__ == '__main__':
    main()
