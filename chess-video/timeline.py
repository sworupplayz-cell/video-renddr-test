#!/usr/bin/env python3
"""Semantic frame-quantized edit with motion-led cards and selective wipes."""
from __future__ import annotations
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
NARRATION=json.loads((ROOT/'narration.json').read_text())

# Each tuple is (spoken anchor, visual mode, variant). Anchors come from the
# aligned narration. The 72-shot cut averages ~2.97 seconds, with short 1.5–2s
# emphasis cuts and occasional 4s holds, matching the supplied reference pacing.
EDIT={
 'hook': [(0,'title',0),(3.6,'levy_intro',0),(6.8,'levy_side',0),(9.3,'warm_pieces',0),(11.4,'still_im',0),(14.3,'comparison',0),(17.0,'levy_face',0),(19.3,'title',1)],
 'requirements': [(22.058367346938773,'requirements',0),(24.7,'dark_knight',0),(27.0,'requirements',0),(29.3,'rating',3),(32.3,'norms',2),(35.2,'warm_board',0),(37.6,'norms',0),(40.2,'stream_face',0),(43.6,'norms',1),(47.0,'dark_close',0)],
 'rating': [(51.26365079365079,'rating',0),(54.0,'levy_face',0),(57.1,'rating',0),(59.2,'rating',2),(62.4,'warm_board',0),(65.4,'levy_side',0),(67.5,'rating',1),(71.7,'peak',0),(75.0,'levy_close',0),(79.5,'peak',1)],
 'projection': [(83.33659863945579,'projection',0),(85.7,'warm_pieces',0),(89.7,'projection',2),(93.0,'dark_knight',0),(95.8,'projection',1),(98.8,'dark_close',0),(101.6,'projection',0),(105.0,'warm_board',0),(107.3,'norms',0),(110.0,'stream_board',0),(112.2,'requirements',1),(115.2,'warm_pieces',0),(118.6,'requirements',0)],
 'statistics': [(121.33419501133787,'cohort',0),(124.6,'dark_pieces',0),(127.5,'cohort',0),(131.6,'cohort',3),(135.5,'cohort',4),(139.8,'levy_face',0),(142.7,'cohort',2),(146.7,'cohort',1),(149.0,'percent',0),(152.1,'percent',1),(155.0,'individual',0),(158.5,'percent',1),(161.0,'individual',1),(163.7,'levy_close',0),(166.5,'dark_knight',0)],
 'interview': [(169.66018140589568,'quote',2),(172.2,'levy_face',0),(174.7,'quote',0),(177.5,'levy_close',0),(180.2,'quote',1),(183.0,'warm_board',0)],
 'verdict': [(186.07126984126984,'verdict',0),(188.6,'dark_pieces',0),(191.5,'verdict',1),(194.2,'comparison',0),(197.3,'dark_knight',0),(200.4,'levy_face',0),(203.0,'legacy',0),(206.0,'levy_intro',0),(209.0,'legacy',1),(211.5,'end',0)],
}

FOOTAGE={'levy_intro','levy_face','levy_close','levy_side','stream_board','stream_face','stream_alt','tournament','dark_knight','dark_pieces','warm_board','warm_pieces','dark_close','warm_close'}
STOCK={'stock_board':'unsplash-chess.jpg','stock_king':'pexels-king.jpg','stock_pieces':'pexels-board.jpg'}
GRAPHIC_MODES={'title','still_im','comparison','requirements','norms','rating','peak','projection','cohort','percent','individual','quote','verdict','legacy','end'}


def load_timings(path: Path) -> list[dict]:
    if path.exists(): return json.loads(path.read_text())
    return [{'id':n['id'],'start':i*28,'duration':28,'end':i*28+28,'words':[]} for i,n in enumerate(NARRATION)]


def plan(timings: list[dict], target: float=3.0, fps: int=30) -> dict:
    shots=[]; sections=[]; cursor=0.0
    for n in NARRATION:
        item=next((x for x in timings if x['id']==n['id']),None)
        if not item: raise ValueError(f'Missing timing: {n["id"]}')
        start=float(item['start']); end=float(item['end']); duration=end-start
        if duration<=0: raise ValueError(f'Bad timing for {n["id"]}')
        seq=EDIT[n['section']]; boundaries=[start]+[a for a,_,_ in seq[1:]]+[end]
        if any(a>=b for a,b in zip(boundaries,boundaries[1:])): raise ValueError(f'Non-increasing edit anchors in {n["id"]}')
        section={'id':n['id'],'section':n['section'],'start':start,'end':end,'shots':[]}
        for i,(_,mode,variant) in enumerate(seq):
            fa=round(boundaries[i]*fps); fb=round(boundaries[i+1]*fps); a=fa/fps; b=fb/fps
            if fb<=fa: raise ValueError(f'Empty frame range in {n["id"]}: {i}')
            shot_index=len(shots); previous=shots[-1] if shots else None
            both_graphic=bool(previous and previous['mode'] in GRAPHIC_MODES and mode in GRAPHIC_MODES)
            if previous is None: transition_in=None
            elif previous['section']!=n['section']:
                section_wipes={'requirements':'wiperight','rating':'wipeleft','projection':'smoothup','statistics':'wiperight','interview':'wipedown','verdict':'smoothleft'}
                style=('wipeleft' if shot_index%2 else 'wiperight') if both_graphic else section_wipes.get(n['section'],'wiperight')
                transition_in={'type':style,'frames':10}
            elif shot_index%5==2:
                if both_graphic:
                    style='wipeleft' if shot_index%2 else 'wiperight'; duration=8
                else:
                    styles=['smoothleft','smoothright','wipeup','wipedown','dissolve']
                    style=styles[(shot_index//5)%len(styles)]; duration=9
                transition_in={'type':style,'frames':duration}
            else: transition_in=None
            transition='fade_out' if n['id']=='07-verdict' and i==len(seq)-1 else 'cut'
            shot={'index':shot_index,'section':n['section'],'mode':mode,'variant':variant,'label':None,'start':a,'end':b,'duration':b-a,'frame_start':fa,'frame_end':fb,'frames':fb-fa,'transition':transition,'transition_in':transition_in}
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
