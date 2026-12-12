#!/usr/bin/env python3
"""Place the eight selected VO takes over an original CC0 cue, exactly on the edit."""
import json
from pathlib import Path
import subprocess

P=Path(__file__).resolve().parent
D=json.loads((P/'timeline.json').read_text())
end=round(D['chapter_starts'][-1]+D['chapter_durations'][-1],3)
args=['ffmpeg','-hide_banner','-loglevel','warning','-y','-i',str(P/'assets/music/score.mp3')]
for i in range(1,9):args+=['-i',str(P/f'assets/voice/{i:02}.wav')]
f=['[0:a]aresample=48000,volume=0.23,atrim=duration='+str(end)+'[bed]']
streams=['[bed]']
for i,start in enumerate(D['chapter_starts'],1):
    delay=round(start*1000)
    f.append(f'[{i}:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,pan=stereo|c0=c0|c1=c0,adelay={delay}|{delay}[v{i}]')
    streams.append(f'[v{i}]')
f.append(''.join(streams)+f'amix=inputs=9:duration=longest:dropout_transition=0:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9,alimiter=limit=0.94:level=disabled,atrim=duration={end},asetpts=N/SR/TB[aout]')
out=Path('master-audio.m4a')
args+=['-filter_complex',';'.join(f),'-map','[aout]','-t',str(end),'-vn','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(out)]
print(f'Voice + CC0 instrumental master: {end:.3f} seconds, 48 kHz stereo, loudness target −16 LUFS / −1.5 dBTP.',flush=True)
subprocess.run(args,check=True)
print(out, out.stat().st_size,'bytes')
