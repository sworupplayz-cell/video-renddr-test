#!/usr/bin/env python3
from __future__ import annotations
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parent
NARRATION=json.loads((ROOT/'narration.json').read_text())

# Every shot changes at ~3 seconds. A mix of real B-roll, sourced stills and
# purposeful data graphics; no random effects or neon overlays.
SECTIONS={
 'hook': [('title',0,None),('levy_intro',0,'LEVY ROZMAN • GOTHAMCHESS'),('stock_board',0,None),('dark_knight',0,None),('stream_board',0,'ONLINE • GOTHAMCHESS'),('comparison',0,None),('levy_face',0,None)],
 'requirements': [('requirements',0,None),('dark_pieces',0,None),('norms',0,None),('warm_pieces',0,None),('requirements',0,None),('stream_alt',0,'CHESS ANALYSIS • GOTHAMCHESS'),('norms',0,None)],
 'rating': [('rating',0,None),('warm_board',0,None),('rating',1,None),('peak',0,None),('rating',2,None),('levy_face',0,'LEVY ROZMAN • FIDE CLASSICAL'),('rating',2,None)],
 'projection': [('projection',0,None),('dark_knight',0,None),('projection',0,None),('norms',0,None),('stream_board',0,'CONSISTENCY IS THE PROBLEM'),('warm_pieces',0,None),('norms',0,None),('warm_board',0,None),('projection',0,None),('dark_pieces',0,None),('stock_board',0,None),('projection',0,None)],
 'statistics': [('cohort',0,None),('percent',0,None),('stock_board',0,None),('cohort',0,None),('percent',0,None),('individual',0,None),('dark_pieces',0,None),('warm_board',0,None)],
 'interview': [('quote',0,None),('levy_face',0,'EL MUNDO • OCTOBER 2026'),('quote',1,None),('warm_board',0,None),('quote',0,None)],
 'verdict': [('verdict',0,None),('comparison',0,None),('dark_knight',0,None),('legacy',0,None),('levy_close',0,None),('stock_board',0,None),('verdict',0,None),('levy_face',0,None),('end',0,None)],
}

FOOTAGE={'levy_intro','levy_face','levy_close','stream_board','stream_alt','tournament','dark_knight','dark_pieces','warm_board','warm_pieces'}
STOCK={'stock_board':'unsplash-chess.jpg','stock_king':'pexels-king.jpg','stock_pieces':'pexels-board.jpg'}


def load_timings(path: Path) -> list[dict]:
    if path.exists(): return json.loads(path.read_text())
    # Fallback is only for a plan preview; final renders require aligned timings.
    return [{'id':n['id'],'start':i*28,'duration':28,'end':i*28+28,'words':[]} for i,n in enumerate(NARRATION)]


def plan(timings: list[dict], target: float=3.15, fps: int=30) -> dict:
    shots=[]; sections=[]; cursor=0.0
    for n in NARRATION:
        item=next((x for x in timings if x['id']==n['id']),None)
        if not item: raise ValueError(f'Missing timing: {n["id"]}')
        start=float(item['start']); end=float(item['end']); duration=end-start
        if duration<=0: raise ValueError(f'Bad timing for {n["id"]}')
        count=max(1,round(duration/target))
        # Avoid tiny last shots and enforce 2–4s where possible.
        if count>1 and duration/count<2.0: count=math.floor(duration/2.0)
        if count<1: count=1
        if duration/count>4.0: count=math.ceil(duration/4.0)
        seq=SECTIONS[n['section']]
        section={'id':n['id'],'section':n['section'],'start':start,'end':end,'shots':[]}
        for i in range(count):
            # Quantize cumulative boundaries, not each shot independently: otherwise
            # every boundary can accumulate a frame of drift across parallel chunks.
            fa=round((start+duration*i/count)*fps); fb=round((start+duration*(i+1)/count)*fps)
            a=fa/fps; b=fb/fps
            mode,variant,label=seq[i%len(seq)]
            if n['section']=='statistics' and mode=='stock_board' and i>=8: variant=1
            # First and last shots have deliberate fades; internal shots are clean cuts.
            transition='fade_in' if i==0 and n['section']!='hook' else ('fade_out' if n['id']=='07-verdict' and i==count-1 else 'cut')
            shot={'index':len(shots),'section':n['section'],'mode':mode,'variant':variant,'label':label,'start':a,'end':b,'duration':b-a,'frame_start':fa,'frame_end':fb,'frames':fb-fa,'transition':transition}
            shots.append(shot); section['shots'].append(shot['index'])
        sections.append(section); cursor=max(cursor,end)
    return {'fps':30,'width':1920,'height':1080,'duration':cursor,'shots':shots,'sections':sections}


def chunks(plan_data: dict, count: int=8) -> list[dict]:
    shots=plan_data['shots']; count=max(1,min(count,len(shots)))
    groups=[]; base,rem=divmod(len(shots),count); pos=0
    for i in range(count):
        n=base+(1 if i<rem else 0); group=shots[pos:pos+n]; pos+=n
        groups.append({'index':i,'start':group[0]['start'],'end':group[-1]['end'],'frame_start':group[0].get('frame_start',round(group[0]['start']*plan_data.get('fps',30))),'frame_end':group[-1].get('frame_end',round(group[-1]['end']*plan_data.get('fps',30))),'shots':[s['index'] for s in group]})
    return groups


def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--timings',type=Path,default=ROOT/'assets'/'private'/'timings.json'); p.add_argument('--out',type=Path,default=ROOT/'.cache'/'plan.json'); p.add_argument('--chunks',type=int,default=8); p.add_argument('--matrix',action='store_true'); args=p.parse_args(); data=plan(load_timings(args.timings)); data['chunks']=chunks(data,args.chunks); args.out.parent.mkdir(parents=True,exist_ok=True); args.out.write_text(json.dumps(data,indent=2)); print(json.dumps({'include':data['chunks']}) if args.matrix else json.dumps({'duration':data['duration'],'shots':len(data['shots']),'chunks':len(data['chunks'])}))

if __name__=='__main__': main()
