#!/usr/bin/env python3
"""Reference-inspired chess documentary graphics: footage, paper, ink and red notes."""
from __future__ import annotations
from pathlib import Path
import math
import os
import shutil
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps

ROOT=Path(__file__).resolve().parent
W,H=1920,1080
INK='#10100E'; WHITE='#FFFDF4'; PAPER='#EAE5D0'; RED='#B82D25'; GOLD='#F2CC3D'; MUTED='#575146'
PHOTO_W=840; PAPER_W=W-PHOTO_W
FONTS=ROOT/'assets'/'fonts'; STOCK=ROOT/'assets'/'stock'; FOOTAGE=ROOT/'assets'/'private'/'footage'

# Paper/footage split layouts. The renderer replaces the poster half with real
# motion from the same supplied clip; the poster is also a clean preview fallback.
SPLIT={'comparison':('left','levy_face'),'requirements':('left','warm_board'),'rating':('right','warm_board'),
       'peak':('left','levy_face'),'cohort':('left','warm_board'),'individual':('right','levy_face'),
       'quote':('left','levy_face'),'legacy':('right','levy_close')}
DYNAMIC={'title':'dark_knight','verdict':'dark_pieces'}


def media_for(mode,variant=0):
    if mode in SPLIT:
        side,name=SPLIT[mode]
        choices={'rating':{1:'dark_knight',2:'warm_pieces'},'cohort':{1:'dark_pieces',2:'warm_pieces',3:'dark_knight',4:'warm_board'},
                 'quote':{1:'levy_close',2:'levy_intro'},'individual':{1:'levy_close'},
                 'peak':{1:'levy_side'},'requirements':{1:'warm_pieces'},'legacy':{1:'levy_intro'}}
        return side,choices.get(mode,{}).get(variant,name)
    if mode in DYNAMIC:
        choices={'title':{1:'dark_pieces'},'verdict':{1:'dark_knight'}}
        return choices.get(mode,{}).get(variant,DYNAMIC[mode])
    return None


def font(size:int,kind:str='sans')->ImageFont.FreeTypeFont:
    names={'display':'Anton-Regular.ttf','serif':'PlayfairDisplay-Italic.ttf','hand':'Caveat.ttf',
           'sans':'Montserrat-Bold.ttf','bold':'Montserrat-ExtraBold.ttf'}
    f=ImageFont.truetype(str(FONTS/names.get(kind,names['sans'])),size)
    if kind=='serif': f.set_variation_by_axes([740])
    if kind=='hand': f.set_variation_by_axes([600])
    return f


def text(d,xy,value,size=60,fill=INK,kind='sans',anchor='lt',stroke=0,stroke_fill=INK):
    d.text(xy,value,font=font(size,kind),fill=fill,anchor=anchor,stroke_width=stroke,stroke_fill=stroke_fill)


def line(d,points,fill=INK,width=4): d.line(points,fill=fill,width=width,joint='curve')


def underline(d,x,y,width,color=RED,thick=7):
    line(d,[(x,y),(x+width*.22,y-3),(x+width*.53,y+2),(x+width*.78,y-2),(x+width,y)],color,thick)
    line(d,[(x+8,y+6),(x+width*.56,y+4),(x+width-8,y+7)],color,max(2,thick//3))


def circle(d,box,color=RED,width=7):
    x1,y1,x2,y2=box
    d.ellipse((x1,y1,x2,y2),outline=color,width=width)
    d.arc((x1-3,y1+2,x2+4,y2-2),start=18,end=340,fill=color,width=max(2,width//2))


def arrow(d,start,end,color=RED,width=7):
    x1,y1=start; x2,y2=end
    line(d,[(x1,y1),(x1+(x2-x1)*.48,y1+(y2-y1)*.35-10),(x2,y2)],color,width)
    a=math.atan2(y2-y1,x2-x1); size=27
    for off in (-.55,.55):
        x=x2-size*math.cos(a+off); y=y2-size*math.sin(a+off); line(d,[(x2,y2),(x,y)],color,width)


def paper():
    im=Image.new('RGB',(W,H),PAPER)
    p=STOCK/'paper.jpg'
    if p.exists():
        tex=ImageOps.fit(Image.open(p).convert('L'),(W,H),method=Image.Resampling.LANCZOS,centering=(.5,.48))
        tex=ImageEnhance.Contrast(tex).enhance(1.35)
        tex=ImageOps.colorize(tex,'#D2C49B','#FFF8E6')
        im=Image.blend(im,tex,.32)
    # Very fine deterministic grain avoids a flat, template-like fill.
    rng=np.random.default_rng(42); a=np.array(im).astype(np.int16); noise=rng.normal(0,1.15,(H,W,1)); a=np.clip(a+noise,0,255).astype(np.uint8)
    return Image.fromarray(a,'RGB').convert('RGBA')


def photo(path:Path,box=(0,0,W,H),focus=(.5,.5),dark=0.0):
    if not path.exists(): return Image.new('RGBA',(box[2]-box[0],box[3]-box[1]),'#171717')
    im=Image.open(path).convert('RGB'); tw,th=box[2]-box[0],box[3]-box[1]; ratio=tw/th
    if im.width/im.height>ratio:
        nw=int(im.height*ratio); x=int((im.width-nw)*focus[0]); crop=(x,0,x+nw,im.height)
    else:
        nh=int(im.width/ratio); y=int((im.height-nh)*focus[1]); crop=(0,y,im.width,y+nh)
    im=im.crop(crop).resize((tw,th),Image.Resampling.LANCZOS)
    if dark: im=ImageEnhance.Brightness(im).enhance(1-dark)
    return im.convert('RGBA')


def poster(name):
    p=FOOTAGE/(name+'.jpg')
    if not p.exists():
        v=FOOTAGE/(name+'.mp4')
        if v.exists():
            binary=os.environ.get('FFMPEG') or shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()
            subprocess.run([binary,'-y','-hide_banner','-loglevel','error','-ss','0.5','-i',str(v),'-frames:v','1','-q:v','2',str(p)],check=True)
    return p


def split_base(side,name,transparent=False):
    im=paper(); x=PAPER_W if side=='left' else 0
    if transparent:
        im.paste((0,0,0,0),(x,0,x+PHOTO_W,H))
    else:
        focus=.60 if name in {'levy_face','levy_close','levy_side'} else .52
        im.paste(photo(poster(name),(x,0,x+PHOTO_W,H),(focus,.5)),(x,0))
    d=ImageDraw.Draw(im); edge=PAPER_W if side=='left' else PHOTO_W
    d.rectangle((edge-3,0,edge+3,H),fill='#1A1712'); return im,d,(0 if side=='left' else PHOTO_W)


def dark_base(name,transparent=False):
    if transparent: im=Image.new('RGBA',(W,H),(0,0,0,0))
    else: im=photo(poster(name),dark=.20)
    overlay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(overlay)
    for x in range(W):
        # Preserve title contrast without burying the color and detail in the B-roll.
        a=round(72+42*(1-abs(x-W/2)/(W/2))); d.line((x,0,x,H),fill=(0,0,0,a))
    return Image.alpha_composite(im,overlay)


def small(d,x,y,value,fill=MUTED,anchor='lt'):
    text(d,(x,y),value,28,fill,'sans',anchor)


def tally(d,x,y,count=27,scale=1.0,color=INK):
    step=42*scale; group=0
    for i in range(count):
        col=i%5; g=i//5; xx=x+g*step*6+col*step; yy=y
        if col<4: line(d,[(xx,yy),(xx-3,yy+82*scale)],color,max(3,int(6*scale)))
        else: line(d,[(xx-4*step-8,yy+69*scale),(xx+10,yy+9*scale)],color,max(3,int(6*scale)))


def graphic(mode:str,variant:int=0,transparent:bool=False,layer:str='composite')->Image.Image:
    """Render a card or one of its motion-ready layers.

    ``background`` is the paper/vignette panel, while ``foreground`` is its
    transparent type-and-drawing layer. ``main`` and ``accent`` split the
    foreground so the red handwriting and gold callouts can animate on after
    the primary typography.
    """
    if layer in {'main','accent'}:
        fg=graphic(mode,variant,transparent=True,layer='foreground')
        arr=np.asarray(fg).copy(); r=arr[:,:,0].astype(np.int16); g=arr[:,:,1].astype(np.int16); b=arr[:,:,2].astype(np.int16)
        red=(r>g*1.30)&(r>b*1.25)&((r-g)>42)
        gold=(r>165)&(g>105)&(b<145)&((r-g)>16)&((g-b)>28)
        accent=(red|gold)&(arr[:,:,3]>0)
        arr[:,:,3]=np.where(accent,arr[:,:,3] if layer=='accent' else 0,0 if layer=='accent' else arr[:,:,3]).astype(np.uint8)
        return Image.fromarray(arr,'RGBA')
    if layer=='background':
        if mode in DYNAMIC: return dark_base(media_for(mode,variant),True)
        if mode in SPLIT:
            side,name=media_for(mode,variant); return split_base(side,name,True)[0]
        return paper()
    if layer=='foreground':
        im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
        if mode in SPLIT:
            side,_=media_for(mode,variant); px=0 if side=='left' else PHOTO_W; cx=px+PAPER_W//2
        else: px=0; cx=960
    elif mode in DYNAMIC:
        im=dark_base(media_for(mode,variant),transparent); d=ImageDraw.Draw(im)
    elif mode in SPLIT:
        side,name=media_for(mode,variant); im,d,px=split_base(side,name,transparent); cx=px+PAPER_W//2
    else:
        im=paper(); d=ImageDraw.Draw(im); px=0; cx=960

    if mode=='title':
        if variant==1:
            text(d,(960,265),'GRANDMASTER?',220,GOLD,'display','mt',3,'#111111')
            text(d,(960,625),'Before he dies?',110,WHITE,'serif','mt',2,'#111111')
            underline(d,650,790,620,GOLD,8)
        else:
            text(d,(960,130),'WILL LEVY ROZMAN',92,WHITE,'display','mt',2,'#111111')
            text(d,(960,290),'BECOME A GRANDMASTER',150,GOLD,'display','mt',3,'#111111')
            text(d,(960,530),'Before he dies?',102,WHITE,'serif','mt',2,'#111111')
            underline(d,680,685,560,GOLD,8)
    elif mode=='still_im':
        text(d,(960,170),'Still an',80,INK,'serif','mt')
        text(d,(960,315),'INTERNATIONAL MASTER',132,INK,'display','mt')
        text(d,(960,515),'IM',250,INK,'display','mt')
        text(d,(960,760),'not yet a Grandmaster',76,RED,'hand','mt')
        underline(d,650,850,620,RED,7)
    elif mode=='comparison':
        text(d,(cx,165),'The title gap',70,INK,'serif','mt')
        text(d,(px+270,335),'IM',190,INK,'display','mt')
        text(d,(px+810,335),'GM',190,INK,'display','mt')
        arrow(d,(px+410,460),(px+670,460),RED,8)
        small(d,px+270,585,'2018 / CURRENT',INK,'mt'); small(d,px+810,585,'2500 + NORMS',INK,'mt')
        text(d,(cx,745),'same player, different title',68,RED,'hand','mt')
    elif mode=='requirements':
        text(d,(cx,155),'Two things. One title.',66,INK,'serif','mt')
        if variant==1:
            text(d,(cx,320),'27',245,INK,'display','mt'); text(d,(cx,620),'GAMES',95,INK,'display','mt')
            text(d,(cx,770),'usually three norms',66,RED,'hand','mt')
        else:
            text(d,(px+270,325),'2500',180,INK,'display','mt'); text(d,(px+810,325),'27',180,INK,'display','mt')
            small(d,px+270,570,'FIDE CLASSICAL',INK,'mt'); small(d,px+810,570,'GAMES / NORMS',INK,'mt')
            text(d,(cx,720),'rating + norms',78,RED,'hand','mt'); underline(d,px+255,830,570,RED,6)
    elif mode=='norms':
        if variant==2:
            text(d,(960,140),'27 games.',96,INK,'serif','mt'); tally(d,280,360,27,1.05); text(d,(960,720),'qualifying events',80,RED,'hand','mt')
        elif variant==1:
            text(d,(960,155),'A strong field matters.',88,INK,'serif','mt'); text(d,(960,320),'2600+',245,INK,'display','mt')
            text(d,(960,670),'performance, not just wins',76,RED,'hand','mt'); underline(d,530,800,860,RED,7)
        else:
            text(d,(960,145),'Not just a tournament win.',86,INK,'serif','mt')
            for x,n in [(320,'01'),(960,'02'),(1600,'03')]:
                small(d,x,315,'NORM '+n,INK,'mt'); text(d,(x,385),'2600+',150,INK,'display','mt'); small(d,x,610,'PERFORMANCE',INK,'mt')
            line(d,[(620,320),(620,650)],'#7C7057',3); line(d,[(1300,320),(1300,650)],'#7C7057',3)
            text(d,(960,760),'27 games on the usual route',72,RED,'hand','mt')
    elif mode=='rating':
        if variant==3:
            small(d,cx,160,'THE RATING REQUIREMENT',INK,'mt'); text(d,(cx,300),'2500',230,INK,'display','mt'); text(d,(cx,620),'FIDE classical',78,INK,'serif','mt'); text(d,(cx,770),'minimum rating',72,RED,'hand','mt')
        elif variant==1:
            small(d,cx,160,'HIGHEST CLASSICAL RATING',INK,'mt'); text(d,(cx,300),'2421',230,INK,'display','mt'); text(d,(cx,620),'2018 peak',78,INK,'serif','mt'); text(d,(cx,770),'22 years old',72,RED,'hand','mt')
        elif variant==2:
            small(d,cx,160,'THE GAP TO 2500',INK,'mt'); text(d,(cx,300),'182',245,INK,'display','mt'); text(d,(cx,635),'points to go',78,INK,'serif','mt'); circle(d,(px+220,320,px+860,650),RED,8)
        else:
            small(d,cx,160,'FIDE CLASSICAL',INK,'mt'); text(d,(cx,300),'2318',230,INK,'display','mt'); text(d,(cx,620),'Levy today',78,INK,'serif','mt'); text(d,(cx,770),'December 2026',70,RED,'hand','mt')
    elif mode=='peak':
        text(d,(cx,155),'Even at his best…',68,INK,'serif','mt')
        if variant==1:
            text(d,(cx,320),'79',245,INK,'display','mt'); text(d,(cx,635),'points below 2500',66,INK,'serif','mt'); underline(d,px+220,770,640,RED,7)
        else:
            text(d,(cx,320),'2421',220,INK,'display','mt'); text(d,(cx,635),'August 2018',68,INK,'serif','mt'); text(d,(cx,765),'79 short',78,RED,'hand','mt')
    elif mode=='projection':
        text(d,(960,145),'If he improves every year…',82,INK,'serif','mt')
        if variant==1:
            text(d,(960,320),'+10',235,INK,'display','mt'); text(d,(960,625),'18.2 years',115,INK,'display','mt'); text(d,(960,780),'not guaranteed',78,RED,'hand','mt'); circle(d,(570,590,1350,760),RED,8)
        elif variant==2:
            text(d,(960,320),'182 ÷ 20',175,INK,'display','mt'); text(d,(960,590),'9.1 years',140,INK,'display','mt'); text(d,(960,780),'a thought experiment',76,RED,'hand','mt')
        else:
            text(d,(340,350),'+20',145,INK,'display','mt'); text(d,(1260,350),'9.1 years',140,INK,'display','mt'); arrow(d,(620,450),(820,450),RED,8)
            text(d,(340,620),'+10',145,INK,'display','mt'); text(d,(1260,620),'18.2 years',140,INK,'display','mt'); arrow(d,(620,720),(820,720),RED,8)
            text(d,(960,785),'constant improvement is not guaranteed',64,RED,'hand','mt')
    elif mode=='cohort':
        if variant==4:
            text(d,(cx,155),'The rating range',75,INK,'serif','mt'); text(d,(cx,340),'2280–2370',150,INK,'display','mt'); text(d,(cx,640),'FIDE classical',68,INK,'serif','mt'); text(d,(cx,780),'similar position',72,RED,'hand','mt')
        elif variant==3:
            text(d,(cx,155),'The age range',80,INK,'serif','mt'); text(d,(cx,320),'28–32',220,INK,'display','mt'); text(d,(cx,650),'years old',72,INK,'serif','mt'); text(d,(cx,780),'International Masters',66,RED,'hand','mt')
        elif variant==1:
            text(d,(cx,155),'Just one.',82,INK,'serif','mt'); text(d,(cx,320),'1',260,RED,'display','mt'); text(d,(cx,650),'became GM',72,INK,'serif','mt'); text(d,(cx,780),'in five years',72,RED,'hand','mt')
        elif variant==2:
            text(d,(cx,155),'The five-year window',65,INK,'serif','mt'); text(d,(cx,320),'281',230,INK,'display','mt'); text(d,(cx,630),'International Masters',62,INK,'serif','mt'); text(d,(cx,780),'how many became GM?',72,RED,'hand','mt')
        else:
            text(d,(cx,155),'The cited cohort',72,INK,'serif','mt'); text(d,(cx,320),'281',230,INK,'display','mt'); text(d,(cx,630),'International Masters',62,INK,'serif','mt'); small(d,cx,740,'AGES 28–32 / 2280–2370',INK,'mt'); text(d,(cx,780),'five years',68,RED,'hand','mt')
    elif mode=='percent':
        if variant==1:
            text(d,(960,170),'1 in 281',100,INK,'serif','mt'); text(d,(960,330),'0.36%',250,INK,'display','mt'); text(d,(960,700),'not a personal probability',76,RED,'hand','mt')
        else:
            text(d,(960,140),'The cited statistic',88,INK,'serif','mt'); text(d,(960,320),'0.36%',260,INK,'display','mt'); text(d,(960,700),'not lifetime odds',80,RED,'hand','mt'); underline(d,600,810,720,RED,7)
        small(d,960,825,'CITED CHESS.COM ANALYSIS / NOT INDEPENDENTLY VERIFIED',MUTED,'mt')
    elif mode=='individual':
        text(d,(cx,155),'Not Levy’s odds',70,INK,'serif','mt')
        if variant==1:
            text(d,(cx,340),'An individual.',95,INK,'display','mt'); text(d,(cx,520),'Different circumstances.',62,INK,'serif','mt'); text(d,(cx,740),'training • opportunities • experience',62,RED,'hand','mt')
        else:
            for y,v in [(345,'TRAINING'),(505,'OPPORTUNITIES'),(665,'EXPERIENCE')]: text(d,(cx,y),v,88,INK,'display','mt')
            underline(d,px+180,460,600,RED,6); underline(d,px+120,620,720,RED,6); underline(d,px+190,780,580,RED,6)
    elif mode=='quote':
        if variant==1:
            text(d,(cx,155),'Younger players.',75,INK,'serif','mt'); text(d,(cx,340),'MORE TIME',112,INK,'display','mt'); text(d,(cx,505),'& ENERGY.',112,INK,'display','mt'); text(d,(cx,740),'— Levy Rozman',64,RED,'hand','mt')
        elif variant==2:
            text(d,(cx,155),'His own words.',75,INK,'serif','mt'); text(d,(cx,330),'OCTOBER',120,INK,'display','mt'); text(d,(cx,500),'2026',160,INK,'display','mt'); text(d,(cx,740),'El Mundo interview',66,RED,'hand','mt')
        else:
            text(d,(cx,155),'“I probably will never',66,INK,'serif','mt'); text(d,(cx,280),'be a GM.”',100,INK,'serif','mt'); underline(d,px+240,430,600,RED,7)
            small(d,cx,560,'— LEVY ROZMAN',INK,'mt'); text(d,(cx,730),'October 2026 / El Mundo',64,RED,'hand','mt')
    elif mode=='verdict':
        text(d,(960,150),'The verdict',92,WHITE,'serif','mt',2,'#111111')
        if variant==1:
            text(d,(960,340),'STILL POSSIBLE.',155,WHITE,'display','mt',3,'#111111'); text(d,(960,590),'NOT LIKELY.',170,GOLD,'display','mt',3,'#111111')
        else:
            text(d,(960,340),'POSSIBLE.',175,WHITE,'display','mt',3,'#111111'); text(d,(960,600),'NOT LIKELY.',175,GOLD,'display','mt',3,'#111111')
    elif mode=='legacy':
        if variant==1:
            text(d,(cx,155),'The title?',82,INK,'serif','mt'); text(d,(cx,330),'NOT THE',125,INK,'display','mt'); text(d,(cx,500),'LEGACY.',145,INK,'display','mt'); text(d,(cx,720),'His impact is bigger.',76,RED,'hand','mt'); underline(d,px+210,830,660,RED,7)
        else:
            text(d,(cx,155),'The irony',75,INK,'serif','mt'); text(d,(cx,330),'MILLIONS',125,INK,'display','mt'); text(d,(cx,490),'TAUGHT.',145,INK,'display','mt'); text(d,(cx,720),'Title ≠ impact.',82,RED,'hand','mt'); underline(d,px+250,830,580,RED,7)
    elif mode=='end':
        text(d,(960,190),'THE GM QUESTION.',145,INK,'display','mt'); text(d,(960,440),'What do you think?',100,INK,'serif','mt'); underline(d,620,590,680,RED,7)
        small(d,960,710,'LEVY ROZMAN / GOTHAMCHESS',INK,'mt'); small(d,960,805,'FIDE • EL MUNDO • CITED CHESS.COM ANALYSIS',MUTED,'mt')
    else:
        text(d,(960,400),'LEVY ROZMAN',150,INK,'display','mt')
    return im if transparent or layer=='foreground' else im.convert('RGB')


def overlay_label(value:str)->Image.Image:
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im); width=min(760,len(value)*18+56)
    d.rounded_rectangle((72,74,72+width,142),radius=8,fill=(0,0,0,190)); text(d,(100,93),value.upper(),28,WHITE,'sans'); return im


def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,default=ROOT/'.cache'/'graphics'); a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    for mode in ['title','still_im','comparison','requirements','norms','rating','peak','projection','cohort','percent','individual','quote','verdict','legacy','end']:
        variants=5 if mode=='cohort' else (4 if mode=='rating' else (3 if mode in {'norms','projection','quote'} else (2 if mode in {'title','requirements','peak','percent','individual','verdict','legacy'} else 1)))
        for v in range(variants): graphic(mode,v).save(a.out/f'{mode}-{v}.png')
    print(a.out)

if __name__=='__main__': main()
