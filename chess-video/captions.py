#!/usr/bin/env python3
"""Forced-align the narration and generate clean ASS/SRT captions."""
from __future__ import annotations
import argparse
import json
import re
import subprocess
import shutil
import os
from pathlib import Path
import wave

ROOT=Path(__file__).resolve().parent
NARRATION=json.loads((ROOT/'narration.json').read_text())
REPLACE={
 '2500':'twenty five hundred','2600':'twenty six hundred','2318':'twenty three eighteen','2421':'twenty four twenty one',
 '182':'one hundred eighty two','79':'seventy nine','20':'twenty','10':'ten','9':'nine','18':'eighteen','27':'twenty seven',
 '281':'two hundred eighty one','28':'twenty eight','32':'thirty two','2280':'twenty two eighty','2370':'twenty three seventy',
 '0.36%':'zero point three six percent','2018':'twenty eighteen','2026':'twenty twenty six','22':'twenty two',
 'FIDE':'fee day','Chess.com':'chess dot com',
}
CUSTOM={'grandmasters':'G R AE N D M AE S T ER Z','gothamchess':'G AA TH AH M CH EH S','fide':'F IY D EY','levy':'L EH V IY','rozman':'R AA Z M AH N'}


def ffmpeg():
    if os.environ.get('FFMPEG'): return os.environ['FFMPEG']
    return shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()


def token_words(token: str) -> list[str]:
    core=token.strip('.,!?;:()"“”')
    if core in REPLACE: raw=REPLACE[core]
    elif core.lower() in {'fide','chess.com'}: raw=REPLACE.get(core,REPLACE.get(core.upper(),REPLACE.get('Chess.com','')))
    else: raw=core.replace('—',' ').replace('–',' ').replace('-',' ')
    raw=raw.lower().replace('’',"'")
    return re.findall(r"[a-z]+(?:'[a-z]+)?",raw)


def speech_text(text: str) -> str:
    out=[]
    for token in text.split():
        core=token.strip('.,!?;:()"“”'); tail=token[len(token.rstrip('.,!?;:()"“”')):]
        if core in REPLACE: out.append(REPLACE[core]+tail)
        elif core.lower()=='fide': out.append('fee-day'+tail)
        elif core.lower()=='chess.com': out.append('Chess dot com'+tail)
        else: out.append(token)
    return ' '.join(out)


def normalize(text: str) -> list[str]:
    return [w for token in text.split() for w in token_words(token)]


def audio_duration(path: Path) -> float:
    if path.suffix.lower()=='.wav':
        with wave.open(str(path),'rb') as w: return w.getnframes()/w.getframerate()
    p=subprocess.run([ffmpeg(),'-hide_banner','-i',str(path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    m=re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)',p.stderr)
    if not m: raise RuntimeError(f'Cannot probe {path}')
    return int(m.group(1))*3600+int(m.group(2))*60+float(m.group(3))


def align(path: Path, text: str) -> list[tuple[str,float,float]]:
    from pocketsphinx import Decoder
    words=normalize(speech_text(text))
    tmp=ROOT/'.cache'/(path.stem+'-16k.wav'); tmp.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([ffmpeg(),'-y','-hide_banner','-loglevel','error','-i',str(path),'-ac','1','-ar','16000',str(tmp)],check=True)
    with wave.open(str(tmp),'rb') as w:
        raw=w.readframes(w.getnframes()); sr=w.getframerate(); dur=w.getnframes()/sr
    dec=Decoder(lm=None,samprate=sr,loglevel='ERROR')
    for word in sorted(set(words)):
        if not dec.lookup_word(word):
            if word in CUSTOM: dec.add_word(word,CUSTOM[word],True)
            else: raise RuntimeError(f'No pronunciation for {word!r}; add it to CUSTOM')
    dec.set_align_text(' '.join(words)); dec.start_utt(); dec.process_raw(raw,full_utt=True); dec.end_utt()
    seg=[s for s in dec.seg() if s.word not in {'<sil>','<s>','</s>','[SIL]'}]
    if len(seg)!=len(words):
        print(f'warning: {path.name}: aligned {len(seg)}/{len(words)} words; using proportional fallback')
        return fallback(words,dur)
    result=[]
    for expected,s in zip(words,seg):
        observed=re.sub(r'\(\d+\)$','',s.word.lower())
        if observed!=expected:
            print(f'warning: {path.name}: expected {expected}, got {s.word}; using proportional fallback')
            return fallback(words,dur)
        result.append((expected,max(0,s.start_frame/100),min(dur,s.end_frame/100)))
    # Guard against pathological alignment; retain the acoustic timing when sane.
    if not result or result[-1][2] < dur*0.70 or any(e<=s for _,s,e in result):
        return fallback(words,dur)
    return result


def fallback(words: list[str], dur: float) -> list[tuple[str,float,float]]:
    weights=[max(0.22,len(w)*0.045+0.10) for w in words]; total=sum(weights); cur=0.0; out=[]
    for w,weight in zip(words,weights):
        d=dur*weight/total; out.append((w,cur,cur+d)); cur+=d
    return out


def entries(text: str, aligned: list[tuple[str,float,float]], offset: float) -> list[dict]:
    out=[]; pos=0
    for token in text.split():
        ws=token_words(token); group=aligned[pos:pos+len(ws)]; pos+=len(ws)
        if not group: continue
        out.append({'text':token,'start':offset+group[0][1],'end':offset+group[-1][2]})
    return out


def cues(words: list[dict], max_words=6, max_chars=42) -> list[dict]:
    out=[]; cur=[]
    def flush():
        if not cur: return
        out.append({'text':' '.join(x['text'] for x in cur),'start':cur[0]['start'],'end':cur[-1]['end']}); cur.clear()
    for w in words:
        cand=' '.join(x['text'] for x in cur+[w])
        if cur and (len(cur)>=max_words or len(cand)>max_chars): flush()
        cur.append(w)
        if re.search(r'[.!?;:]$',w['text']) or (len(cur)>=4 and re.search(r'[,—]$',w['text'])): flush()
    flush()
    merged=[]
    for c in out:
        if merged and (c['end']-c['start']<0.60) and c['start']-merged[-1]['end']<0.35 and len(merged[-1]['text']+' '+c['text'])<=48:
            merged[-1]['text']+=' '+c['text']; merged[-1]['end']=c['end']
        else: merged.append(c)
    for i,c in enumerate(merged[:-1]): c['end']=min(c['end']+0.08,max(c['start']+0.12,merged[i+1]['start']-0.035))
    return merged


def ass_time(t: float) -> str:
    cs=int(round(max(0,t)*100)); return f'{cs//360000}:{(cs//6000)%60:02d}:{(cs//100)%60:02d}.{cs%100:02d}'


def srt_time(t: float) -> str:
    ms=int(round(max(0,t)*1000)); return f'{ms//3600000:02d}:{(ms//60000)%60:02d}:{(ms//1000)%60:02d},{ms%1000:03d}'

HIGHLIGHT={'grandmaster':2,'grandmasters':2,'2500':1,'2600':1,'2318':1,'2421':1,'182':1,'79':1,'281':1,'0.36%':1,'one':3,'im':4,'gm':4,'fide':6,'2018':5,'2026':5,'not':3,'never':3,'still':4,'possible':4,'odds':4,'difficult':4,'highest':4,'27':1,'20':1,'10':1,'9':1,'18':1,'28':1,'32':1,'2280':1,'2370':1,'22':1}


def emphasized(text: str) -> set[int]:
    tokens=text.split(); options=[]
    for i,token in enumerate(tokens):
        clean=token.strip('.,!?;:()"“”').lower()
        if clean in HIGHLIGHT: options.append((HIGHLIGHT[clean],i))
    return {i for _,i in sorted(options)[:2]}


def ass_text(text: str) -> str:
    out=[]; selected=emphasized(text)
    for i,token in enumerate(text.split()):
        if i in selected: out.append(r'{\c&H003DC8F2&}'+token+r'{\c&H00F4F4F4&}')
        else: out.append(token)
    return ' '.join(out)


def write_ass(path: Path, cues_: list[dict], offset=0.0, end=None):
    header='''[Script Info]
Title: Levy Rozman - The GM Question
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Montserrat ExtraBold,56,&H00F4F4F4,&H003DC8F2,&H00101010,&H00101010,1,0,0,0,100,100,0,0,3,12,0,2,90,90,120,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    lines=[header]
    for c in cues_:
        a=max(offset,c['start']); b=min(end if end is not None else c['end'],c['end'])
        if b-a<0.08: continue
        lines.append(f'Dialogue: 0,{ass_time(a-offset)},{ass_time(b-offset)},Default,,0,0,0,,{ass_text(c["text"])}\n')
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text(''.join(lines))


CAPTION_WIDTH=1920
CAPTION_HEIGHT=140
CAPTION_TOP=840


def caption_sprite(path: Path, cues_: list[dict], offset: float, end: float, fps=30) -> tuple[int,str]:
    """One vertical sprite strip per cue; a single FFmpeg crop switches strips.

    This makes real rounded dark pills with a transparent canvas, without 12
    simultaneous 1080p PNG inputs per render chunk.
    """
    from PIL import Image, ImageDraw, ImageFont
    total=round((end-offset)*fps); rows=[]
    for c in cues_:
        a=max(offset,c['start']); b=min(end,c['end'])
        if b-a<0.08: continue
        fa=max(0,round((a-offset)*fps)); fb=min(total,round((b-offset)*fps))
        if fb>fa: rows.append((fa,fb,c['text']))
    sprite=Image.new('RGBA',(CAPTION_WIDTH,CAPTION_HEIGHT*(len(rows)+1)),(0,0,0,0)); d=ImageDraw.Draw(sprite)
    f=ImageFont.truetype(str(ROOT/'assets'/'fonts'/'Montserrat-ExtraBold.ttf'),56)
    for row,(_,_,value) in enumerate(rows,1):
        tokens=value.split(); selected=emphasized(value); space=f.getlength(' '); widths=[f.getlength(t) for t in tokens]; total_width=sum(widths)+space*(len(tokens)-1)
        x=(CAPTION_WIDTH-total_width)/2; y=row*CAPTION_HEIGHT+42
        left=max(16,int(x-24)); right=min(CAPTION_WIDTH-16,int(x+total_width+24))
        d.rounded_rectangle((left,row*CAPTION_HEIGHT+22,right,row*CAPTION_HEIGHT+118),radius=18,fill=(18,18,15,220))
        for i,(token,width) in enumerate(zip(tokens,widths)):
            d.text((x,y),token,font=f,fill='#F2CC3D' if i in selected else '#F6F6F1',anchor='lt',stroke_width=0)
            x+=width+space
    path.parent.mkdir(parents=True,exist_ok=True); sprite.save(path)
    expr='0'
    for i,(fa,fb,_) in enumerate(rows,1):
        expr=f'if(between(n,{fa},{fb-1}),{i*CAPTION_HEIGHT},{expr})'
    return len(rows),expr


def write_srt(path: Path, cues_: list[dict]):
    lines=[]
    for i,c in enumerate(cues_,1): lines.append(f'{i}\n{srt_time(c["start"])} --> {srt_time(c["end"])}\n{c["text"]}\n')
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text('\n'.join(lines))


def main():
    p=argparse.ArgumentParser(); p.add_argument('--voice-dir',type=Path,default=ROOT/'assets'/'private'/'voice'); p.add_argument('--out',type=Path,default=ROOT/'assets'/'private'/'timings.json'); p.add_argument('--speech-only',action='store_true'); args=p.parse_args()
    if args.speech_only:
        for n in NARRATION: print(n['id']+'\n'+speech_text(n['text'])+'\n')
        return
    cursor=0.0; timings=[]; all_words=[]
    for n in NARRATION:
        path=args.voice_dir/(n['id']+'.wav'); dur=audio_duration(path); aligned=align(path,n['text']); words=entries(n['text'],aligned,cursor); all_words.extend(words); pause=n['pause_after']; timings.append({'id':n['id'],'start':cursor,'duration':dur+pause,'speech_duration':dur,'end':cursor+dur+pause,'words':words}); cursor+=dur+pause
    args.out.parent.mkdir(parents=True,exist_ok=True); args.out.write_text(json.dumps(timings,indent=2)); cs=cues(all_words); (args.out.parent/'cues.json').write_text(json.dumps(cs,indent=2)); write_ass(args.out.parent/'captions.ass',cs); write_srt(args.out.parent/'captions.srt',cs); print(f'{len(cs)} cues; {cursor:.2f}s')

if __name__=='__main__': main()
