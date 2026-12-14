"""4000 Elo. Render from the chess/ directory to share the series art direction."""
import os,sys,math,json
from pathlib import Path
from functools import lru_cache
import subprocess as sp
import cv2 as cv
import numpy as np
from PIL import Image,ImageFont,ImageDraw,ImageOps
ROOT=Path(__file__).resolve().parent
STYLE=ROOT.parent/'chess'
os.chdir(STYLE)
sys.path.insert(0,str(STYLE))
import render as r
from render import W,H,px,box,ff,gold,txt,line,ease,crop,icon
parts=json.loads((ROOT/'cuts.json').read_text())
words=[s.split() for s in (ROOT/'accents.txt').read_text().splitlines()]
END=15*30
parts[-1][1].append([parts[-1][0],'end',''])
parts[-1][0]+=END
words[-1].append('')
for (_,cues),keys in zip(parts,words,strict=True):
 for (_,_,s),key in zip(cues,keys,strict=True):assert key in s


class Shot(r.Reel):
 def __init__(self,key,seconds):
  self.cap=cv.VideoCapture(str(ROOT/'shots'/f'{key}.mp4'))
  self.rate=self.cap.get(cv.CAP_PROP_FPS);self.pos=-1;self.start=0;self.speed=min(.95,(self.cap.get(cv.CAP_PROP_FRAME_COUNT)-1)/(seconds*self.rate))
  self.estimator=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
  self.a=None; self.b=self.read()
  self.lut=r.balance(self.b,key[0]=='M')

black='#201e1a'; red='#bc3020'; white='#fff9e9'; paper='#ede5d1'

@lru_cache(192)
def typeface(style, size):
 fonts={'print':STYLE/'anton.ttf','note':ROOT/'type/caveat.ttf',
        'serif':ROOT/'type/dm-serif-display.ttf','type':ROOT/'type/courier-prime.ttf'}
 return ImageFont.truetype(str(fonts[style]),px(size))

def write(x,y,value,size,style='print',color=black,width=1700,angle=0):
 # Centre the ink itself, including italic overhang and descenders.
 size=round(size);font=typeface(style,size)
 if font.getlength(value)>px(width):font=typeface(style,int(size*px(width)/font.getlength(value)))
 l,u,b,v=font.getbbox(value)
 if angle:
  layer=Image.new('RGBA',(b-l+12,v-u+12))
  ImageDraw.Draw(layer).text((6-l,6-u),value,color,font)
  layer=layer.rotate(angle,Image.Resampling.BICUBIC,expand=True)
  r.im.paste(layer,(px(x)-layer.width//2,px(y)-layer.height//2),layer)
 else:r.d.pen.text((px(x)-(l+b)//2,px(y)-(u+v)//2),value,color,font)

def mark(x,y,width,q,height=0,color=red):
 # A rough graphite stroke with a second, lighter pass at the end.
 if q<=0:return
 for j in range(2):
  path=[]
  for i in range(1+int(136*min(1,q))):
   u=i/136
   if height:
    a=u*6.49-1.9
    dx=width*.5*math.cos(a);dy=height*.5*math.sin(a)-dx*.065
   else:dx=width*(u-.5);dy=-11*math.sin(3.14*u)-u*10
   path.append((x+dx+j*5+1.5*math.sin(i*.4),y+dy+j*(6+6*math.cos(i/12))+math.sin(i*.25)))
  if len(path)>1:line(path,color,9 if not j else 3)

def score(gap):return 1/(1+10**(-gap/400))
ratings=[3500.]
for _ in range(100):ratings.append(ratings[-1]+10*(1-score(ratings[-1]-2700)))

@lru_cache(1)
def backdrop():
 rng=np.random.default_rng(74)
 noise=rng.normal(0,3,(H,W)).astype('f')
 for dim in [8,72,275]:
  noise+=cv.resize(rng.normal(0,1.7,(dim,dim*2)).astype('f'),(W,H),interpolation=cv.INTER_CUBIC)
 img=Image.fromarray(np.clip(np.array([240,232,213],dtype='f')+noise[:,:,None],0,255).astype('uint8'))
 pen=ImageDraw.Draw(img)
 for x,y in rng.integers([0,0],[W,H],(1600,2)).tolist():
  pen.line((x,y,x+int(rng.integers(-5,6)),y+2),fill=(205,192,165))
 return img

@lru_cache(12)
def still(key):
 cap=cv.VideoCapture('n.mp4' if key=='giant' else str(ROOT/'shots'/f'{key}.mp4'))
 cap.set(1,1323 if key=='giant' else 16);ok,a=cap.read();cap.release();assert ok
 return a

@lru_cache(12)
def photo(key,w,h):
 a=crop(still(key),1.03,w=px(w),h=px(h))
 grey=cv.cvtColor(a,cv.COLOR_BGR2GRAY)
 # Warm offset-print reproduction rather than a UI panel.
 grey=cv.createCLAHE(clipLimit=1.6,tileGridSize=(6,6)).apply(grey)
 return ImageOps.colorize(Image.fromarray(grey),'#201c18','#fff4d4',blackpoint=13,whitepoint=232)

@lru_cache(24)
def edge(w,h,side):
 rng=np.random.default_rng(424)
 offset=np.zeros(h)
 for period,amount in [(4,12),(45,4),(300,2),(h,1)]:
  offset+=np.interp(np.arange(h),np.linspace(0,h,period),rng.normal(0,amount,period))
 ends=w-55+offset+np.linspace(-22,22,h)
 mask=Image.fromarray(((np.arange(w)[None,:]<ends[:,None])*255).astype('uint8'))
 return mask if side=='left' else ImageOps.mirror(mask)

def tear(key,side='left',w=890,shift=0):
 layer=photo(key,w,1080);x=0 if side=='left' else W-layer.width
 r.im.paste(layer,(x+px(shift),0),edge(*layer.size,side))

@lru_cache(1)
def thumb():
 a=crop(still('giant'),1.02,w=px(800),h=px(450));a=cv.cvtColor(a,cv.COLOR_BGR2RGB)
 return Image.fromarray(cv.convertScaleAbs(a,alpha=.66))

def image(key,shot,tick,p,k):
 if not shot:return backdrop().copy()
 a=cv.LUT(shot.frame(tick/2),shot.lut)
 if key.startswith('M'):
  view=backdrop().copy();a=crop(a,1.01+.04*p,w=px(1050),h=px(950))
  pic=Image.fromarray(cv.cvtColor(a,cv.COLOR_BGR2RGB))
  pic=ImageOps.expand(pic,px(21),'#fffaf0').convert('RGBA').rotate(-3,Image.Resampling.BILINEAR,expand=True)
  view.paste(pic,box((834,36)),pic.getchannel('A') if 'A' in pic.getbands() else None)
  return view
 if key=='B409':a=a[175:935,155:1760]
 if key=='C127':a=a[95:,110:1861]
 if key=='B200':a=a[0:960]
 if key=='B209':a=a[:815,110:1560]
 a=crop(a,1.015+.06*p,.5,.48)
 if k in ('hook','title','rules','limit','goal','three','higher'):
  small=cv.resize(a,(768,432),interpolation=cv.INTER_AREA)
  blur=np.zeros_like(small,dtype='f')
  for scale in np.linspace(1,1.045+.12*(1-ease(tick/24)),10):blur+=crop(small,scale,w=768,h=432)
  blur=cv.resize(cv.GaussianBlur(blur*.1,(5,5),1.2).astype('uint8'),(W,H))
  a=cv.addWeighted(blur,.31,a,.22,0)
 elif k in ('skill','field','rivals'):a=cv.convertScaleAbs(a,alpha=.58)
 a=cv.multiply(a,r.shade(False),scale=1/255)
 return Image.fromarray(cv.cvtColor(a,cv.COLOR_BGR2RGB))

def draw(k,key,t,p):
 e=ease(t/.38);drift=42*(1-e)
 if k=='hook':
  write(960,432,'4000 ELO',330+30*e+8*p,color=gold)
  if t>.14:write(960,719+drift,'Can anyone get there?',104,'serif',white)
 elif k in ('title','rules','three','higher','goal','limit'):
  a,b={'title':('Nobody will ever reach','4000 ELO'),'rules':('How does','ELO WORK?'),
       'three':('Imagine a player at','3000 ELO'),'higher':('Now try','3500 ELO'),
       'goal':('','4000 ELO'),'limit':('Is there a ceiling at','4000 ELO?')}[k]
  if a:write(960,244,a,112,'serif',white)
  write(960,(540 if a else 454)+drift,b,280,color=gold if k in ('title','goal') else white,width=1560)
  if k not in ('title','goal'):mark(962,758,750,ease((t-.26)/.53),color='#ff5039')
 elif key.startswith('M'):
  a,b={'M189':('Just one','point.'),'M163':('Carlsen','Kasparov'),'M127':('Who can','keep up?')}[key]
  if key=='M163':
   write(417,342,a,145,'serif',width=706);write(412,482,'vs.',112,'note',red,angle=6);write(417,630,b,145,'serif',width=726)
  else:
   write(425,365,a,134,'serif',width=725);write(423,577+drift,b,173,'print',width=717)
   mark(420,725,496,ease((t-.3)/.46))
 elif k=='ladder':
  tear('A78','right',879)
  for j,v in enumerate([2400,2500,2600,2700,2800]):
   if t>=j*.21:write(310+j*136,754-j*155,str(v),137,'print',red if j==4 else black)
  mark(855,145,387,ease((t-1)/.44),192)
 elif k=='point':
  tear('T7',w=806,shift=-50*(1-e))
  write(1306,226,'One more point',97,'serif',width=984)
  write(1297,504,'2800' if t<.62 else '2801',306,width=940)
  if t>.61:
   mark(1545,508,198,ease((t-.61)/.36),395);write(1317,749,'+1',143,'note',red,angle=6)
 elif k=='pair':
  tear('A15',w=575);tear('T7','right',574)
  write(960,187,'A 300-point gap',89,'serif',width=852)
  write(928,375,'3000',182,angle=2);write(957,502,'vs.',105,'note',red,angle=6)
  if t>.34:write(989,662,'2700',182,angle=-2)
 elif k in ('win','loss'):
  win=k=='win';tear('T23' if win else 'B738','left' if win else 'right',760,(-70 if win else 70)*(1-e))
  x=1290 if win else 620
  write(x,155,'3000 vs 2700    K=10',54,'type',width=990)
  write(x,314,'A win earns' if win else 'A loss costs',118,'serif',width=980)
  diff=10*(int(win)-score(300));value=('+' if win else '-')+f'{abs(diff)*ease(t/.63):.2f}'
  write(x,579,value,290,'print',black if win else red,width=1020)
  if win:mark(x,775,700,ease((t-.65)/.55))
  elif t>.85:write(x,766,'Over 5 wins gone!',93,'note',red,angle=3)
 elif k=='pool':
  tear('A65','right',880,60*(1-e))
  write(533,174,'Who else is at',111,'serif',width=940)
  write(533,429,'3000?',268,width=915)
  if t>.63:
   for j in range(6):
    if t<.86+j*.31 or j==0:txt(190+j*137,707,'♟',154,black if j else red,2)
  if t>2.4:write(450,704,'Just you?',100,'note',red,angle=4)
 elif k=='curve':
  write(960,150,'What’s a win worth?',123,'serif')
  for j,gap in enumerate([0,300,800]):
   y=344+j*156;q=ease((t-.25*j)/.37)
   if q>0:
    write(660-80*(1-q),y,['Even match','300 ahead','800 ahead'][j],80,'type',width=797)
    write(1370,y,f'+{10*(1-score(gap)):.2f}',116,'print',red if j==2 else black)
  mark(1367,651,424,ease((t-1.03)/.5),176);write(534,765,'Elo model, K=10',47,'type')
 elif k=='empty':
  tear('M163',w=824);write(1308,269,'3500',191);write(1308,453,'Who’s',102,'serif');write(1310,655,'left?',235,'note',red,angle=6)
 elif k=='streak':
  n=round(100*ease(t/2.45));write(924,127,'3500 vs 2700    K=10',60,'type')
  # Tally marks drawn in irregular groups of five, like a tournament notebook.
  for j in range(n):
   group,slot=divmod(j,5);x=132+(group%5)*171+slot*25;y=208+(group//5)*125
   if slot==4:line([(x-132,y+85),(x+1,y+4)],red,10)
   else:line([(x+9*math.sin(j),y+7*math.cos(j)),(x-12,y+91+4*math.sin(j))],black,10)
  write(510,777,f'{n} wins',96,'note',red,angle=3)
  write(1392,394,f'+{ratings[n]-3500:.2f}',237,width=820)
  write(1392,620,'Elo points',117,'serif');mark(1392,727,552,ease((t-1.7)/.55))
 elif k in ('relative','shift'):
  delta=round(500*ease(t/.8)) if k=='shift' else 0
  write(960,153,'The gap stays at 300.',121,'serif')
  write(960,329,'Expected score',61,'type')
  for x,val,odd in [(504,2500+delta,'84.9%'),(1416,2200+delta,'15.1%')]:
   write(x,514,str(val),191);write(x,726,odd,136,'note',red,angle=3)
  write(960,509,'vs.',102,'serif')
 elif k=='ceiling':
  tear('A39',w=790);write(1292,198,'The limit?',122,'serif')
  write(1292,472,'4000',259);q=ease((t-.38)/.55)
  if q>0:line([(967,617),(967+688*q,617-288*q)],red,20)
  if t>.85:write(1320,749,'No fixed ceiling.',112,'note',red,angle=4)
 elif k in ('skill','field','rivals'):
  b={'skill':'Chess ability','field':'Strong competition','rivals':'Close rivals'}[k]
  write(960,590+drift,b,151,'serif',white,1630)
 elif k=='final':
  if t>.48:write(960,258+40*(1-ease((t-.55)/.45)),'Finding an opponent.',134,'serif',white,1580)
 elif k=='end':
  write(960,179,'Your move.',186,'serif');mark(1014,330,641,ease((t-.4)/.64))
  write(576,405,'Watch next',85,'note',red,angle=4)
  r.im.paste(thumb(),box((175,475)));write(575,652,'GIANT CHESS',112,'print',white,700)
  write(575,790,'220 kg pieces?!',67,'serif',white)
  icon('chess-king',1435,724,304,black)
  write(1435,846,'Subscribe',107,'note',red,angle=4)
  mark(1435,850,540,ease((t-.85)/.67),169)

def frames(idx,preview=False):
 n,cues=parts[idx];shots=[(f,s) for f,s,_ in cues if s]+[(n,'')];last=None
 for j,((start,s),(end,_)) in enumerate(zip(shots,shots[1:])):
  k,_,key=s.partition('@')
  if k[0].isupper():key,k=k,''
  shot=Shot(key,(end-start)/30) if key else None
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
 cmd=ff+['-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','60','-i','-','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-crf','18','-maxrate','30M','-bufsize','45M','-g','120',str(ROOT/f'part{idx}.mp4')]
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
