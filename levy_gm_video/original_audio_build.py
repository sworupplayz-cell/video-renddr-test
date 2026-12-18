"""Prepare the original video's mixed audio and its matching subtitle cues."""
import argparse, json, os, re, subprocess
from timeline import TOTAL_DURATION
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
        cues.append({'start': timestamp(start), 'end': timestamp(end), 'text': ' '.join(lines[2:])})
    assert cues and cues[-1]['end'] < TOTAL_DURATION
    with open(a.out_cues, 'w', encoding='utf-8') as f:
        json.dump({'cues':cues}, f, ensure_ascii=False)
    with open(a.out_srt, 'w', encoding='utf-8') as f:
        f.write(text)
    # The original audio already contains a music mix. Preserve it instead of doubling music.
    subprocess.run(['ffmpeg','-y','-v','error','-i',src,'-t',str(TOTAL_DURATION),
                    '-af',f'afade=t=out:st={TOTAL_DURATION-1.5}:d=1.5',
                    '-ar','48000','-ac','2',a.out_wav], check=True)
    print(f'Prepared original soundtrack and {len(cues)} subtitle cues.')

if __name__ == '__main__':
    main()
