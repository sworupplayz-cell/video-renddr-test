#!/usr/bin/env python3
"""Verify a rendered MP4 using the bundled FFmpeg; no apt/ffprobe dependency."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def ffmpeg():
    if os.environ.get('FFMPEG'): return os.environ['FFMPEG']
    return shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()


def verify(path: Path, output: Path | None = None):
    if not path.exists(): raise FileNotFoundError(path)
    info=subprocess.run([ffmpeg(),'-hide_banner','-i',str(path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stderr
    d=re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)',info)
    v=re.search(r'Stream .*Video: ([^ ,(]+).*? (\d{3,4})x(\d{3,4})(?!\d).*?([\d.]+) fps',info)
    a=re.search(r'Stream .*Audio: ([^ ,(]+).*?(\d+) Hz, (stereo|mono)',info)
    if not d or not v or not a: raise RuntimeError(f'Could not parse streams: {info}')
    duration=int(d.group(1))*3600+int(d.group(2))*60+float(d.group(3))
    width,height=int(v.group(2)),int(v.group(3)); fps=float(v.group(4)); sample=int(a.group(2)); channels=2 if a.group(3)=='stereo' else 1
    decode=subprocess.run([ffmpeg(),'-hide_banner','-v','error','-xerror','-nostats','-progress','pipe:1','-i',str(path),'-map','0:v:0','-map','0:a:0','-f','null','-'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    if decode.returncode or decode.stderr.strip(): raise RuntimeError(decode.stderr)
    frames=[int(n) for n in re.findall(r'^frame=(\d+)',decode.stdout,re.M)]
    if not frames: raise RuntimeError('No decoded video frames')
    data={'streams':[{'codec_name':v.group(1),'width':width,'height':height,'r_frame_rate':f'{int(fps)}/1','nb_frames':str(frames[-1])},{'codec_name':a.group(1),'sample_rate':str(sample),'channels':channels}],'format':{'duration':str(duration),'size':str(path.stat().st_size)}}
    if output:
        output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(data,indent=2)+'\n')
    assert (width,height,fps)==(1920,1080,30.0), data
    assert (sample,channels)==(48000,2), data
    assert 213.9<=duration<=214.2, data
    assert frames[-1]==6422, data
    print(json.dumps(data,indent=2))


def main():
    p=argparse.ArgumentParser(); p.add_argument('video',type=Path); p.add_argument('--out',type=Path); args=p.parse_args(); verify(args.video,args.out)

if __name__=='__main__': main()
