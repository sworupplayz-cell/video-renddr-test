#!/usr/bin/env python3
"""Editorial graphics: charcoal, warm white, muted gold; no neon/glitch effects."""
from __future__ import annotations
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps

ROOT = Path(__file__).resolve().parent
W, H = 1920, 1080
BG = '#101318'
BG2 = '#171C23'
PANEL = '#1C232C'
WHITE = '#F4EFE3'
MUTED = '#A8AEA9'
GOLD = '#F2C94C'
TEAL = '#73B6A4'
RED = '#D87963'
LINE = '#34404A'
FONTS = ROOT / 'assets' / 'fonts'
STOCK = ROOT / 'assets' / 'stock'
FOOTAGE = ROOT / 'assets' / 'private' / 'footage'


def font(size: int, weight: str = 'bold') -> ImageFont.FreeTypeFont:
    names = {'bold':'Montserrat-Bold.ttf','extra':'Montserrat-ExtraBold.ttf','black':'Montserrat-Black.ttf'}
    path = FONTS / names.get(weight, names['bold'])
    if not path.exists():
        path = ROOT.parent / 'ANIME NEPALI video_toolkit' / 'assets' / 'fonts' / names.get(weight, names['bold'])
    return ImageFont.truetype(str(path), size)


def text(draw, xy, value, size=48, fill=WHITE, weight='bold', anchor='lt', stroke=0):
    draw.text(xy, value, font=font(size, weight), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=BG)


def lines(draw, xy, values, size=48, gap=12, **kwargs):
    x,y=xy
    for value in values:
        text(draw,(x,y),value,size=size,**kwargs)
        y += size + gap


def label(draw,x,y,value,color=GOLD):
    text(draw,(x,y),value.upper(),26,color,'extra')


def rule(draw,x1,y1,x2,y2,color=LINE,width=2):
    draw.line((x1,y1,x2,y2),fill=color,width=width)


def card(draw, box, fill=PANEL, outline=LINE, radius=22):
    draw.rounded_rectangle(box,radius=radius,fill=fill,outline=outline,width=2)


def king(draw,x,y,s=1,color=WHITE):
    # Original geometric chess king icon; deliberately flat, not a neon glyph.
    def p(a,b): return (int(x+a*s),int(y+b*s))
    draw.rectangle((p(43,0),p(57,53)),fill=color)
    draw.rectangle((p(25,17),p(75,31)),fill=color)
    draw.polygon([p(20,52),p(80,52),p(70,100),p(30,100)],fill=color)
    draw.rounded_rectangle((p(15,100),p(85,120)),radius=int(9*s),fill=color)
    draw.rectangle((p(7,125),p(93,143)),fill=color)
    draw.rounded_rectangle((p(0,145),p(100,164)),radius=int(8*s),fill=color)


def board(draw,x,y,size=360,opacity=255):
    cell=size//8
    for row in range(8):
        for col in range(8):
            c = '#27313A' if (row+col)%2==0 else '#111820'
            draw.rectangle((x+col*cell,y+row*cell,x+(col+1)*cell,y+(row+1)*cell),fill=c)
    draw.rectangle((x,y,x+size,y+size),outline=LINE,width=3)


def photo(path: Path, focus=(0.5,0.60), dark=0.28) -> Image.Image:
    im=Image.open(path).convert('RGB')
    ratio=W/H
    if im.width/im.height > ratio:
        new_w=int(im.height*ratio); x=int((im.width-new_w)*focus[0]); box=(x,0,x+new_w,im.height)
    else:
        new_h=int(im.width/ratio); y=int((im.height-new_h)*focus[1]); box=(0,y,im.width,y+new_h)
    im=im.crop(box).resize((W,H),Image.Resampling.LANCZOS)
    if dark:
        im=ImageEnhance.Brightness(im).enhance(1-dark)
    return im.convert('RGBA')



def shade(im: Image.Image, left: int=145, right: int=45) -> Image.Image:
    # Alpha compositing preserves the photograph; drawing RGBA directly on an
    # RGBA image replaces pixels and would make the entire photo almost black.
    overlay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(overlay)
    for x in range(W):
        a=round(left+(right-left)*x/(W-1)); d.line((x,0,x,H),fill=(10,13,18,a))
    return Image.alpha_composite(im,overlay)


def base(mode: str='dark') -> Image.Image:
    im=Image.new('RGBA',(W,H),BG)
    d=ImageDraw.Draw(im)
    # A quiet editorial frame, not a HUD.
    rule(d,72,72,1848,72,LINE,2)
    rule(d,72,1008,1848,1008,LINE,2)
    return im


def footer(draw, value='THE GM QUESTION  /  LEVY ROZMAN'):
    text(draw,(76,1028),value,20,MUTED,'bold')
    text(draw,(1844,1028),'CHESS  /  2026',20,MUTED,'bold','rt')


def graphic(mode: str, variant: int=0) -> Image.Image:
    im=base(); d=ImageDraw.Draw(im)
    if mode=='title':
        stock=STOCK/'unsplash-chess.jpg'
        if stock.exists():
            im=photo(stock,(0.52,0.67),0.10); im=shade(im,155,65); d=ImageDraw.Draw(im)
        label(d,110,120,'GOTHAMCHESS  /  THE GM QUESTION')
        text(d,(105,235),'WILL LEVY ROZMAN',95,WHITE,'black')
        text(d,(105,345),'BECOME A',110,WHITE,'black')
        text(d,(105,460),'GRANDMASTER',110,WHITE,'black')
        text(d,(105,585),'BEFORE HE DIES?',95,GOLD,'black')
        text(d,(110,760),'A rating. A title. A very difficult question.',42,MUTED,'bold')
        rule(d,110,835,620,835,GOLD,8)
        king(d,1514,319,2.05,'#15191F')
        king(d,1510,315,2.05,'#D6B565')
        text(d,(1450,745),'IM → GM?',42,GOLD,'extra')
    elif mode=='requirements':
        label(d,110,115,'THE USUAL ROUTE  /  FIDE')
        text(d,(105,185),'TWO THINGS. ONE TITLE.',72,WHITE,'black')
        card(d,(105,320,900,730)); card(d,(1020,320,1815,730))
        label(d,145,355,'01  /  RATING')
        text(d,(145,430),'2500',150,GOLD,'black')
        text(d,(150,620),'FIDE CLASSICAL',34,WHITE,'extra')
        label(d,1060,355,'02  /  NORMS')
        text(d,(1060,430),'27',150,GOLD,'black')
        text(d,(1320,520),'GAMES',58,WHITE,'black')
        text(d,(1060,620),'TYPICALLY 3 NORMS',34,WHITE,'extra')
        text(d,(110,790),'A 2600+ performance in qualifying events. Direct-title routes also exist.',34,MUTED,'bold')
    elif mode=='norms':
        label(d,110,115,'THE HARD PART  /  GRANDMASTER NORMS')
        text(d,(105,180),'NOT JUST A TOURNAMENT WIN.',70,WHITE,'black')
        for i in range(3):
            x=110+i*575; card(d,(x,340,x+520,720))
            label(d,x+32,375,f'NORM 0{i+1}')
            text(d,(x+32,450),'2600+',78,GOLD,'black')
            text(d,(x+32,565),'PERFORMANCE',29,WHITE,'extra')
            text(d,(x+32,620),'STRONG / INTERNATIONAL',22,MUTED,'bold')
        text(d,(110,790),'27 games in total on the usual route. 2500 alone is not enough.',36,MUTED,'bold')
    elif mode=='rating':
        label(d,110,115,'FIDE CLASSICAL  /  DECEMBER 2026')
        text(d,(105,180),'THE GAP TO GRANDMASTER.',72,WHITE,'black')
        x1,x2=170,1750; y=540
        rule(d,x1,y,x2,y,LINE,14)
        for value,color in [(2318,WHITE),(2421,TEAL),(2500,GOLD)]:
            x=x1+(value-2200)/(2500-2200)*(x2-x1)
            d.ellipse((x-18,y-18,x+18,y+18),fill=color)
            text(d,(x,y-110),str(value),70,color,'black','mt')
        for value,caption in [(2318,'CURRENT'),(2421,'2018 PEAK'),(2500,'TARGET')]:
            x=x1+(value-2200)/(2500-2200)*(x2-x1)
            text(d,(x,650),caption,27,MUTED,'bold','mt')
        if variant==0:
            text(d,(110,790),'2318  /  LEVY TODAY',54,WHITE,'black')
        elif variant==1:
            text(d,(110,790),'2421  /  HIS PEAK IN 2018',54,WHITE,'black')
        else:
            text(d,(110,790),'182 POINTS TO 2500',62,GOLD,'black')
            text(d,(1150,805),'79 FROM HIS PEAK',34,TEAL,'extra')
    elif mode=='peak':
        label(d,110,115,'THE PEAK  /  2018')
        text(d,(105,185),'EVEN AT HIS BEST…',76,WHITE,'black')
        card(d,(105,340,900,740)); card(d,(1020,340,1815,740))
        label(d,145,375,'AUGUST 2018')
        text(d,(145,455),'2421',145,TEAL,'black')
        text(d,(145,635),'HIGHEST CLASSICAL RATING',29,WHITE,'extra')
        label(d,1060,375,'STILL SHORT')
        text(d,(1060,455),'79',155,GOLD,'black')
        text(d,(1060,635),'POINTS BELOW 2500',31,WHITE,'extra')
    elif mode=='projection':
        label(d,110,115,'A THOUGHT EXPERIMENT  /  NOT A FORECAST')
        text(d,(105,180),'IF HE IMPROVES EVERY YEAR…',72,WHITE,'black')
        for idx,(points,years,width) in enumerate([(20,'9.1',475),(10,'18.2',950)]):
            y=365+idx*215
            text(d,(110,y),f'+{points}',72,GOLD,'black')
            text(d,(360,y+17),'POINTS / YEAR',31,WHITE,'extra')
            rule(d,760,y+45,760+width,y+45,GOLD if idx==0 else TEAL,18)
            text(d,(760,y+82),f'{years} YEARS',43,WHITE,'black')
        text(d,(110,840),'182 points / annual gain. Constant improvement is not guaranteed.',32,MUTED,'bold')
    elif mode=='cohort':
        label(d,110,115,'THE CITED COHORT  /  5 YEARS')
        text(d,(105,180),'281 INTERNATIONAL MASTERS.',72,WHITE,'black')
        startx,starty=115,335; gap=45; cols=28
        for i in range(281):
            x=startx+(i%cols)*gap; y=starty+(i//cols)*gap
            c=GOLD if i==140 else '#38434C'
            d.ellipse((x,y,x+22,y+22),fill=c)
        text(d,(1450,340),'1',155,GOLD,'black')
        text(d,(1450,535),'BECAME GM',36,WHITE,'extra')
        text(d,(1450,610),'IN 5 YEARS',28,MUTED,'bold')
        text(d,(110,845),'Cited Chess.com analysis; original not independently located.',28,MUTED,'bold')
    elif mode=='percent':
        label(d,110,115,'THE CITED STATISTIC  /  NOT A PERSONAL PROBABILITY')
        text(d,(105,230),'0.36%',210,GOLD,'black')
        text(d,(115,535),'1 IN 281',76,WHITE,'black')
        text(d,(115,650),'A five-year cohort result, not Levy’s lifetime odds.',38,MUTED,'bold')
        rule(d,115,755,900,755,GOLD,8)
        text(d,(115,815),'Source: cited Chess.com analysis; original not independently located.',28,MUTED,'bold')
    elif mode=='individual':
        label(d,110,115,'WHY THIS IS NOT LEVY’S PERSONAL ODDS')
        text(d,(105,180),'ONE PLAYER. DIFFERENT CIRCUMSTANCES.',67,WHITE,'black')
        card(d,(105,340,900,750)); card(d,(1020,340,1815,750))
        label(d,145,375,'THE COHORT')
        lines(d,(145,460),['AGES 28–32','RATING 2280–2370','5-YEAR WINDOW'],43,17,fill=WHITE,weight='extra')
        label(d,1060,375,'LEVY')
        lines(d,(1060,460),['TRAINING','OPPORTUNITIES','COMPETITIVE EXPERIENCE'],39,22,fill=GOLD,weight='extra')
        text(d,(110,820),'A cohort result does not assign an exact probability to one person.',32,MUTED,'bold')
    elif mode=='quote':
        p=FOOTAGE/'levy_face.jpg'
        if p.exists(): im=photo(p,(0.52,0.50),0.18); im=shade(im,145,35); d=ImageDraw.Draw(im)
        label(d,110,115,'EL MUNDO  /  18 OCTOBER 2026')
        if variant==1:
            text(d,(105,270),'YOUNGER PLAYERS.',76,WHITE,'black')
            text(d,(105,380),'MORE TIME & ENERGY.',70,GOLD,'black')
            text(d,(110,540),'— LEVY ROZMAN',38,WHITE,'extra')
            text(d,(110,630),'On the challenge of competing at the highest level.',35,MUTED,'bold')
        else:
            text(d,(105,270),'“I probably will never',76,WHITE,'black')
            text(d,(105,380),'be a GM.”',76,GOLD,'black')
            text(d,(110,540),'— LEVY ROZMAN',38,WHITE,'extra')
            text(d,(110,630),'On competing with younger players and their energy.',35,MUTED,'bold')
        rule(d,110,740,650,740,GOLD,8)
    elif mode=='verdict':
        label(d,110,115,'THE VERDICT')
        text(d,(105,235),'POSSIBLE.',142,WHITE,'black')
        text(d,(105,425),'NOT LIKELY.',142,GOLD,'black')
        text(d,(110,675),'No lifetime probability can be inferred from a five-year cohort.',36,MUTED,'bold')
        rule(d,110,790,850,790,GOLD,8)
    elif mode=='comparison':
        label(d,110,115,'THE TITLE  /  THE JOURNEY')
        card(d,(105,300,900,760)); card(d,(1020,300,1815,760))
        label(d,145,345,'INTERNATIONAL MASTER')
        text(d,(145,445),'IM',150,WHITE,'black')
        text(d,(145,650),'2018  /  CURRENT TITLE',31,MUTED,'extra')
        label(d,1060,345,'GRANDMASTER')
        text(d,(1060,445),'GM',150,GOLD,'black')
        text(d,(1060,650),'2500 + QUALIFYING NORMS',29,MUTED,'extra')
    elif mode=='legacy':
        p=FOOTAGE/'levy_close.jpg'
        if p.exists(): im=photo(p,(0.52,0.50),0.18); im=shade(im,145,35); d=ImageDraw.Draw(im)
        label(d,110,115,'THE IRONY')
        text(d,(105,300),'MILLIONS TAUGHT.',108,WHITE,'black')
        text(d,(105,460),'TITLE ≠ IMPACT.',108,GOLD,'black')
        text(d,(110,675),'A title is one measure. His influence is another.',38,MUTED,'bold')
    elif mode=='end':
        label(d,110,115,'SOURCES  /  FACT CHECK')
        text(d,(105,240),'THE GM QUESTION.',100,WHITE,'black')
        text(d,(110,395),'FIDE profile & title regulations  •  El Mundo interview',36,WHITE,'bold')
        text(d,(110,470),'Chess.com cohort: cited in the supplied script; original not located.',31,MUTED,'bold')
        text(d,(110,570),'No lifetime odds are claimed. The 0.36% figure is illustrative.',31,MUTED,'bold')
        rule(d,110,690,850,690,GOLD,8)
        text(d,(110,760),'LEVY ROZMAN  /  GOTHAMCHESS',42,WHITE,'extra')
    else:
        label(d,110,115,'THE GM QUESTION')
        text(d,(105,300),'LEVY ROZMAN',110,WHITE,'black')
        text(d,(110,460),'GOTHAMCHESS',72,GOLD,'black')
    if mode not in {'title','quote','legacy'}:
        footer(d)
    return im.convert('RGB')


def overlay_label(value: str) -> Image.Image:
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((78,82,78+min(700, len(value)*19+65),151),radius=15,fill=(15,19,25,215),outline=GOLD,width=2)
    text(d,(105,101),value.upper(),27,WHITE,'extra')
    return im


def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,default=ROOT/'.cache'/'graphics'); args=p.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    for mode in ['title','requirements','norms','rating','peak','projection','cohort','percent','individual','quote','verdict','comparison','legacy','end']:
        for variant in range(3 if mode=='rating' else 1):
            name=f'{mode}-{variant}.png'; graphic(mode,variant).save(args.out/name)
    print(args.out)


if __name__=='__main__': main()
