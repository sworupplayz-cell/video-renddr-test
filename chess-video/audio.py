#!/usr/bin/env python3
"""Create an original, restrained score and master the narration beneath it."""
from __future__ import annotations
import argparse
import math
from pathlib import Path
import subprocess
import shutil
import os
import wave
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly

ROOT=Path(__file__).resolve().parent


def ffmpeg():
    if os.environ.get('FFMPEG'): return os.environ['FFMPEG']
    return shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()


def duration(path: Path) -> float:
    if path.suffix.lower()=='.wav':
        with wave.open(str(path),'rb') as w: return w.getnframes()/w.getframerate()
    import re
    p=subprocess.run([ffmpeg(),'-hide_banner','-i',str(path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    m=re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)',p.stderr)
    if not m: raise RuntimeError(f'Cannot probe {path}')
    return int(m.group(1))*3600+int(m.group(2))*60+float(m.group(3))


def wav(path: Path, data: np.ndarray, sr=24000):
    data=np.clip(data,-0.98,0.98)
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((data*32767).astype('<i2').tobytes())


def score(path: Path, seconds: float, events: list[float] | None = None):
    sr=24000; n=int(math.ceil(seconds*sr)); out=np.zeros(n,dtype=np.float64); rng=np.random.default_rng(42)
    bpm=84; beat=60/bpm; chords=[(146.83,174.61,220.00),(116.54,146.83,174.61),(130.81,164.81,196.00),(130.81,155.56,196.00)]
    # Soft, detuned pad; low pulse; sparse felt-like plucks. No copyrighted music.
    for chord_index in range(int(seconds/(beat*4))+1):
        start=chord_index*beat*4; chord=chords[chord_index%len(chords)]; length=min(beat*4+1.4,seconds-start)
        if length<=0: break
        t=np.arange(int(length*sr))/sr; env=np.minimum(t/0.65,1)*np.minimum((length-t)/0.8,1); env=np.clip(env,0,1)
        pad=np.zeros_like(t)
        for j,f in enumerate(chord):
            pad += (np.sin(2*np.pi*f*t+0.12*j)+0.22*np.sin(2*np.pi*(f*1.002)*t)+0.10*np.sin(2*np.pi*f*2*t))*0.035
        i=int(start*sr); take=min(len(t),n-i); out[i:i+take] += (pad*env)[:take]
        for b in range(4):
            a=start+b*beat; l=min(0.72,seconds-a)
            if l<=0: continue
            tt=np.arange(int(l*sr))/sr; f=chord[(b+chord_index)%3]*2
            pluck=(np.sin(2*np.pi*f*tt)+0.22*np.sin(2*np.pi*f*2*tt))*np.exp(-tt*7.0)*0.055
            j=int(a*sr); out[j:j+len(tt)] += pluck
            if b in (0,2):
                kick=np.sin(2*np.pi*(52*tt+3*(1-np.exp(-tt*18))))*np.exp(-tt*13)*0.055
                out[j:j+len(tt)] += kick
    # Very quiet filtered texture and short, low, cinematic transition ticks.
    noise=rng.standard_normal(n); sos=butter(2,1200,fs=sr,btype='low',output='sos'); noise=sosfilt(sos,noise)*0.002
    out += noise
    for event in (events or []):
        if event<0 or event>=seconds: continue
        length=min(0.22,seconds-event); tt=np.arange(int(length*sr))/sr
        tick=(np.sin(2*np.pi*(120*tt-150*tt*tt))+0.18*rng.standard_normal(len(tt)))*np.exp(-tt*24)*0.065
        i=int(event*sr); out[i:i+len(tick)] += tick
    fade=int(sr*1.2); out[:fade]*=np.linspace(0,1,fade); out[-fade:]*=np.linspace(1,0,fade)
    wav(path,out,sr)


def master(narration: list[Path], pauses: list[float], output: Path, music: Path) -> float:
    output.parent.mkdir(parents=True,exist_ok=True)
    # Concatenate PCM directly. The concat demuxer can insert packet gaps when
    # mixing 44.1 kHz mono speech with 48 kHz silence; sample-accurate assembly
    # keeps every caption aligned to the selected narration.
    parts=[]; total=0.0; events=[]; target=48000
    for i,(path,pause) in enumerate(zip(narration,pauses)):
        if not path.exists(): raise FileNotFoundError(path)
        with wave.open(str(path),'rb') as w:
            sr=w.getframerate(); ch=w.getnchannels(); raw=w.readframes(w.getnframes())
        data=np.frombuffer(raw,dtype='<i2').astype(np.float32)/32768
        if ch>1: data=data.reshape(-1,ch)[:, :2]
        else: data=np.repeat(data[:,None],2,axis=1)
        if sr!=target:
            g=math.gcd(sr,target); data=resample_poly(data,target//g,sr//g,axis=0)
        events.append(total+0.04); parts.append(data); total+=len(data)/target
        if pause>0:
            silence=np.zeros((round(pause*target),2),dtype=np.float32); parts.append(silence); total+=len(silence)/target
    voice=output.parent/'voice-continuous.wav'; joined=np.concatenate(parts,axis=0)
    with wave.open(str(voice),'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(target); w.writeframes((np.clip(joined,-1,1)*32767).astype('<i2').tobytes())
    score(music,total,events)
    # Gentle ducking: the score is already quiet; the sidechain keeps speech clear.
    filt='[0:a]loudnorm=I=-16:TP=-1.5:LRA=11,asplit=2[v1][v2];[1:a]volume=0.21,aformat=channel_layouts=stereo[m];[m][v1]sidechaincompress=threshold=0.025:ratio=3:attack=35:release=350[md];[v2][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.92[out]'
    subprocess.run([ffmpeg(),'-y','-hide_banner','-loglevel','error','-i',str(voice),'-i',str(music),'-filter_complex',filt,'-map','[out]','-ar','48000','-ac','2',str(output)],check=True)
    return total


def main():
    p=argparse.ArgumentParser(); p.add_argument('--voice-dir',type=Path,default=ROOT/'assets'/'private'/'voice'); p.add_argument('--out',type=Path,default=ROOT/'.cache'/'master.wav'); args=p.parse_args(); import json
    data=json.loads((ROOT/'narration.json').read_text()); paths=[args.voice_dir/(n['id']+'.wav') for n in data]; pauses=[n['pause_after'] for n in data]; total=master(paths,pauses,args.out,args.out.parent/'score.wav'); print(total)

if __name__=='__main__': main()
