"""4000 Elo. Render from the chess/ directory to share the series art direction."""
import os,sys,math,json
from pathlib import Path
from functools import lru_cache
import subprocess as sp
import cv2 as cv
import numpy as np
from PIL import Image,ImageFont,ImageDraw,ImageFilter
ROOT=Path(__file__).resolve().parent
STYLE=ROOT.parent/'chess'
os.chdir(STYLE)
sys.path.insert(0,str(STYLE))
import render as r
from render import W,H,px,box,ff,gold,cream,ink,teal,txt,line,ease,crop,icon
parts=json.loads((ROOT/'cuts.json').read_text())
words=[s.split() for s in (ROOT/'accents.txt').read_text().splitlines()]
END=15*30
parts[-1][1].append([parts[-1][0],'end',''])
parts[-1][0]+=END
words[-1].append('')
for (_,cues),keys in zip(parts,words,strict=True):
 for (_,_,s),key in zip(cues,keys,strict=True):assert key in s
red='#ff8469';mint='#83dfbd';grey='#a7c1c2';grid='#355058'

class Shot(r.Reel):
 def __init__(self,key):
  self.cap=cv.VideoCapture(str(ROOT/'shots'/f'{key}.mp4'))
  self.rate=self.cap.get(cv.CAP_PROP_FPS);self.pos=-1;self.start=0;self.speed=.87
  self.estimator=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
  self.a=None; self.b=self.read()
  self.lut=r.balance(self.b,key[0]=='M')

@lru_cache(100)
def face(size):return ImageFont.truetype('anton.ttf',px(size))

def big(x,y,text,size=185,color=gold,width=1630,shadow=False):
 size=int(size)
 while face(size).getlength(text)>px(width):size-=2
 if shadow:r.d.pen.text(box((x,y+9)),text,font=face(size),anchor='mm',fill='#0a161b')
 r.d.pen.text(box((x,y)),text,font=face(size),anchor='mm',fill=color)

def label(x,y,word,color=cream,sz=36):txt(x,y,word,sz,color,1)

def dot(x,y,radius,color):r.d.ellipse((x-radius,y-radius,x+radius,y+radius),color)

def rect(x,y,w,h,c,rad=0):r.d.rounded_rectangle((x,y,x+w,y+h),rad,c)

def header(sub,title,e):
 txt(134,100,sub,33,gold,1,'lm');line([(134,154),(134+1652*e,154)],grid,3)
 txt(130,241,title,99,cream,0,'lm')

def score(gap):return 1/(1+10**(-gap/400))
ratings=[3500.]
for _ in range(100):ratings.append(ratings[-1]+10*(1-score(ratings[-1]-2700)))

@lru_cache(1)
def backdrop():
 y,x=np.mgrid[0:360,0:640].astype('f');tone=np.exp(-((x-210)**2+(y-45)**2)/85000)
 bg=np.uint8([8,23,29]+tone[:,:,None]*[17,36,37]);bg=cv.resize(bg,(W,H))
 grain=np.random.default_rng(19).normal(0,1.6,(H,W,1)).astype('int16')
 return Image.fromarray(np.clip(bg+grain,0,255).astype('uint8'))

@lru_cache(1)
def thumb():
 video=cv.VideoCapture('n.mp4');video.set(1,1323);ok,img=video.read();video.release();assert ok
 a=crop(img,1.02,w=px(800),h=px(450));a=cv.cvtColor(a,cv.COLOR_BGR2RGB)
 return Image.fromarray(cv.convertScaleAbs(a,alpha=.66))

def image(key,shot,tick,p,k):
 if not shot:return backdrop().copy()
 a=cv.LUT(shot.frame(tick/2),shot.lut)
 if key.startswith('M'):
  view=backdrop().copy();a=crop(a,1.015+.045*p,w=px(865),h=px(730))
  view.paste(Image.fromarray(cv.cvtColor(a,cv.COLOR_BGR2RGB)),box((913,105)));return view
 if key=='B409':a=a[175:935,155:1760]
 if key=='C127':a=a[95:,110:1861]
 if key=='B200':a=a[0:960]
 if key=='B209':a=a[:815,110:1560]
 z=1.015+.06*p
 a=crop(a,z,.5,.48)
 if k in ('hook','title','rules','limit','goal','three','higher'):
  # Radial motion shutter, behind type only.
  small=cv.resize(a,(768,432),interpolation=cv.INTER_AREA)
  blur=np.zeros_like(small,dtype='f')
  for scale in np.linspace(1,1.045+.12*(1-ease(tick/24)),10):blur+=crop(small,scale,w=768,h=432)
  blur=cv.resize(cv.GaussianBlur(blur*.1,(5,5),1.2).astype('uint8'),(W,H))
  a=cv.addWeighted(blur,.38,a,.13,0)
 elif k in ('skill','field','rivals'):a=cv.convertScaleAbs(a,alpha=.55)
 a=cv.multiply(a,r.shade(False),scale=1/255)
 return Image.fromarray(cv.cvtColor(a,cv.COLOR_BGR2RGB))

def draw(k,key,t,p):
 e=ease(t/.38);f=ease((t-.15)/.45);drift=42*(1-e)
 if k=='hook':
  # Center the block optically, including the smaller unit.
  sz=round(330+30*e+8*p)
  big(960,416,'4000 ELO',sz,shadow=True)
  line([(960-590*f,651),(960+590*f,651)],gold,6)
  if t>.12:label(960,734+drift,'CAN ANYONE GET THERE?',cream,57)
 elif k in ('title','rules','three','higher','goal','limit'):
  a,b,c={'title':('NOBODY WILL EVER REACH','4000 ELO',''), 'rules':('01   /   THE RATING SYSTEM','HOW ELO WORKS',''), 'three':('02   /   THE RATING LADDER','3000 ELO','HYPOTHETICAL PLAYER'), 'higher':('03   /   THE OPPONENT GAP','3500 ELO','HYPOTHETICAL PLAYER'), 'goal':('THE GOAL','4000 ELO',''), 'limit':('04   /   THE LIMIT','4000 ELO','NOT A MATHEMATICAL LIMIT')}[k]
  label(960,218,a,cream,52);big(960,462+drift,b,264,width=1570,shadow=True)
  line([(960-555*e,666),(960+555*e,666)],gold,6)
  if c:label(960,741,c,cream,40)
 elif key.startswith('M'):
  a,b,c={'M189':('AT THE TOP','ONE POINT','CAN TAKE MANY WINS'),'M163':('FROM THE ARCHIVE','CARLSEN','vs  KASPAROV'),'M127':('ACROSS THE BOARD','TWO SIDES','ONE GAME')}[key]

  txt(115,298,a,31,gold,1,'lm');txt(108,450+drift,b,156,cream,0,'lm');txt(115,603,c,46,cream,1,'lm');line([(115,710),(115+230*e,710)],gold,9)
 elif k=='ladder':
  header('RATING   /   EXAMPLE','Climbing the ladder',e)
  for j,val in enumerate(range(2300,2900,100)):
   x=138+j*282;h=(160+j*59)*ease((t-j*.13)/.4)
   if h>5:
    rect(x,811-h,238,h,gold if j==5 else teal,5);label(x+119,760-h,str(val),cream,42)
 elif k=='point':
  label(960,184,'THE NEXT RATING POINT',cream,46)
  big(960,467,'2800' if t<.62 else '2801',338,cream if t<.62 else gold)
  line([(613,706),(1307,706)],grid,10);line([(613,706),(613+694*min(1,t/.62),706)],gold,10)
  if t>.62:label(960,782,'+1 ELO',gold,47)
 elif k=='pair':
  header('STANDARD ELO MODEL    /    K = 10','Same board. Different stakes.',e)
  for x,v,col in [(505,'3000',gold),(1415,'2700',cream)]:
   icon('chess-king',x,537,203,col);big(x,680,v,169,col)
  label(960,469,'VS',grey,41);label(960,780,'300-POINT GAP',mint,31)
 elif k in ('win','loss'):
  win=k=='win';color=mint if win else red
  header('3000   vs   2700      /      ELO MODEL    •    K = 10','If the favourite '+('wins' if win else 'loses'),e)
  diff=10*(int(win)-score(300));xend=960+85*diff
  value=('+' if win else '−')+f'{abs(diff)*ease(t/.65):.2f}'
  big(960,459,value,205,color);label(960,612,'RATING POINTS',cream,34)
  line([(155,718),(1765,718)],grid,6);line([(960,718),(960+(xend-960)*ease(t/.7),718)],color,43)
  for x,s in [(195,'−9'),(960,'0'),(1725,'+9')]:
   line([(x,682),(x,748)],cream,4);label(x,793,s,grey,30)
 elif k=='pool':
  header('THE OPPONENT POOL   /   ILLUSTRATION','Who else is at 3000?',e)
  for x,v,n in [(205,3000,1),(205,2800,4),(205,2600,9),(205,2400,14)]:
   y=365+(3000-v)*.67;label(x,y,str(v),gold if n==1 else cream,41)
   for j in range(n):
    if t>j*.052+(v-2400)*.0012:txt(437+j*96,y-4,'♟',88,gold if n==1 else '#87bbb1',2)
  if t>1.2:txt(540,365,'YOU',33,gold,1,'lm')
 elif k=='curve':
  header('PER WIN    /    ELO MODEL    •    K = 10','Bigger gap, smaller gain',e)
  for j,gap in enumerate([0,300,800]):
   value=10*(1-score(gap));y=384+j*166
   txt(135,y,f'{gap} pts apart',49,cream,1,'lm');q=ease((t-.14*j)/.65)
   line([(598,y),(1437,y)],grid,51);line([(598,y),(598+168*value*q,y)],gold,51);txt(1520,y,f'+{value:.2f}',81,gold,0,'lm')
 elif k=='empty':
  label(960,168,'FIND AN OPPONENT',cream,42)
  icon('chess-king',547,585,330,gold);big(547,719,'3500',144)
  for j in range(3):dot(875+j*85,474,13+6*math.sin(t*7-j),grey)
  big(1392,439,'?',273,cream);label(1392,722,'WHO?',cream,51)
 elif k=='streak':
  header('3500   vs   2700     /     K = 10     /     OPPONENT FIXED','100 straight wins',e)
  n=round(100*ease(t/2.45))
  for j in range(100):
   x=143+76*(j%10);y=335+49*(j//10);rect(x,y,62,36,gold if j<n else grid,4)
  big(1325,464,f'+{ratings[n]-3500:.2f}',202);label(1325,627,'RATING POINTS',cream,42);label(1325,745,f'{n} / 100 WINS',mint,34)
 elif k in ('relative','shift'):
  header('THE RELATIVE SCALE','Same gap, same expected score',e)
  delta=round(500*ease(t/.8)) if k=='shift' else 0
  for x,val,col in [(480,2500+delta,gold),(1440,2200+delta,cream)]:big(x,457,str(val),171,col)
  label(960,458,'300 pts',grey,39);rect(163,638,1594,64,cream);rect(163,638,1594*score(300),64,gold)
  txt(164,764,'84.9%',60,gold,1,'lm');txt(1756,764,'15.1%',60,cream,1,'rm')
 elif k=='ceiling':
  header('THEORY   /   THE RATING SCALE','No fixed ceiling',e)
  for j in range(9):
   y=805-j*53;line([(135,y),(1785,y)],grid,2)
  line([(135,593),(1785,593)],gold,5);txt(136,527,'4000',78,gold,0,'lm')
  q=min(1,p*1.26);pts=[(303+1350*i/100,786-456*(i/100)**1.7) for i in range(1+round(q*100))];line(pts,cream,9);dot(*pts[-1],16,cream)
 elif k in ('skill','field','rivals'):
  num,b={'skill':('01','EXCEPTIONAL SKILL'),'field':('02','STRONG COMPETITION'),'rivals':('03','CLOSE RIVALS')}[k]
  big(245,639,num,135,gold);line([(380,545),(380,749)],gold,6);txt(442,638+drift,b,130,cream,0,'lm',3)
 elif k=='final':
  label(960,180,'THE HARDEST PART?',gold,40)
  if t>.55:big(960,341+40*(1-ease((t-.55)/.45)),'FINDING AN OPPONENT',126,cream,1560,True)
 elif k=='end':
  big(960,166,'YOUR MOVE',134);line([(960-805*e,297),(960+805*e,297)],grid,4)
  label(575,391,'WATCH NEXT',cream,44);label(1435,391,'MORE CHESS',cream,44)
  r.im.paste(thumb(),box((175,475)));r.d.rectangle((175,475,975,925),outline=cream,width=4)
  big(575,662,'GIANT CHESS',109,gold,694,True);label(575,787,'220 kg PIECES?!',cream,40)
  radius=135+4*math.sin(t*2);dot(1435,630,radius,gold);dot(1435,630,radius-6,teal);icon('chess-king',1435,710,169,cream)
  rect(1195,818,480,104,gold,52);label(1435,865,'SUBSCRIBE',ink,49)

def frames(idx,preview=False):
 n,cues=parts[idx];shots=[(f,s) for f,s,_ in cues if s]+[(n,'')];last=None
 for j,((start,s),(end,_)) in enumerate(zip(shots,shots[1:])):
  k,_,key=s.partition('@')
  if k[0].isupper():key,k=k,''
  shot=Shot(key) if key else None
  ticks=(end-start)*2
  for i in ([ticks//2] if preview else range(ticks)):
   t=i/60;p=i/ticks
   r.im=image(key,shot,i,p,k);r.d=r.Canvas(r.im);draw(k,key,t,p)
   if last is not None and i<10 and (k in ('title','streak','curve','end','limit','final','empty','three','higher') or j%5==0):r.im=Image.blend(last,r.im,(i+1)/10)
   if i==ticks-1:last=r.im.copy()
   m=next(m for m in reversed(range(len(cues))) if 2*cues[m][0]<=2*start+i)
   if cues[m][2]:
    sub=r.subtitle(cues[m][2],words[idx][m]);r.im.paste(sub,(W//2-sub.width//2,px(909)-sub.height//2),sub)
   if k=='end' and ticks-i<39:r.im=Image.blend(Image.new('RGB',(W,H)),r.im,(ticks-i)/39)
   yield r.im

def encode(idx):
 cmd=ff+['-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','60','-i','-','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-crf','16','-maxrate','30M','-bufsize','45M','-g','120',str(ROOT/f'part{idx}.mp4')]
 with sp.Popen(cmd,stdin=sp.PIPE) as enc:
  for frame in frames(idx):enc.stdin.write(frame.tobytes())
  enc.stdin.close();assert enc.wait()==0

if __name__=='__main__':
 if sys.argv[1]=='stitch':
  os.chdir(ROOT);from mix import stitch
  stitch(ff,parts)
 elif sys.argv[1]=='check':
  a=Image.new('RGB',(1360,1910));j=0
  for i in range(7):
   for im in frames(i,True):
    a.paste(im.resize((272,153)),(272*(j%5),153*(j//5)));j+=1
  a.crop((0,0,1360,((j+4)//5)*153)).save(ROOT/'media/check.jpg',quality=94);print(j)
 else:encode(int(sys.argv[1]))
