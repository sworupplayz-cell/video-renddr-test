"""Shot list in cuts.json; all timeline positions are integral 30 fps frames."""
from functools import lru_cache
import json,sys,subprocess as sp,math
import cv2 as cv,numpy as np,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
cv.setNumThreads(2)
ff=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y']
parts=json.load(open('cuts.json'))
W,H=1920,1080
cream='#fff8e7'; gold='#ffcb48'; ink='#112329'; teal='#286455'
@lru_cache(None)
def font(size,face):return ImageFont.truetype(['barlow-condensed.ttf','montserrat.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'][face],size)
def txt(x,y,s,size,color=cream,face=0,anchor='mm',stroke=0):
 d.text((int(x),int(y)),s,color,font(size,face),anchor=anchor,stroke_width=stroke,stroke_fill='#091417')
def line(points,c=cream,w=4):d.line(points,c,w)
def ease(x):return 1-(1-min(1,max(0,x)))**3
@lru_cache(None)
def asset(k):return cv.imread(k)
@lru_cache(None)
def mask(k,h):
 m=Image.open(k+'.png').getchannel('A');return m.resize((int(m.width*h/m.height),h),Image.Resampling.LANCZOS)
def icon(k,x,y,h,c):
 m=mask(k,h);a=x-m.width//2;b=y-h;im.paste(c,(a,b,a+m.width,y),m)
def crop(a,z=1,x=.5,y=.5,w=W,h=H):
 s=min(a.shape[1]/w,a.shape[0]/h)/z
 return cv.warpAffine(a,np.float32([[s,0,(a.shape[1]-w*s)*x],[0,s,(a.shape[0]-h*s)*y]]),(w,h),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,borderMode=cv.BORDER_REPLICATE)
class Reel:
 def __init__(self,k,n):
  self.cap=cv.VideoCapture(k[0]+'.mp4');self.pos=-1;self.start=int(k[1:]);self.rate=self.cap.get(5)
  self.cap.set(1,round(self.start*self.rate)+2); self.speed=min(.91,(self.rate*(57.35-self.start) if k[0]=='n' else self.rate*{32:2.7,35:5,37:4,106:6,110:3,113:2,114:3,115:2.6,116:1.8,117:.7,138:4,14:3.4}.get(self.start,5))/n*30/self.rate)
 def frame(self,i):
  while self.pos<round(i*self.speed*self.rate/30):
   ok,a=self.cap.read();self.pos+=1
   if ok and (not hasattr(self,"a") or a[::24,::24].mean()>3):self.a=a
  return self.a

def board(x,y,r,move=None):
 q=r/8
 for i in range(8):
  for j in range(8):
   X=x+i*q;Y=y+j*q
   d.rectangle((X,Y,X+q,Y+q),cream if (i+j)%2==0 else '#4f8875')
 if move is not None:
  for i,j,k in [(4,7,'♔'),(4,0,'♚'),(3,6,'♕'),(6,2,'♞'),(1,5,'♙'),(6,6,'♙'),(5,1,'♟')]:
   if k=='♕':i+=2*move;j-=2*move
   txt(x+(i+.5)*q,y+(j+.46)*q,k,int(q*.89),ink,2)

def measure(x,y,r,label):
 board(x,y,r); b=x+r*ease(t/.62)
 line([(x,y-26),(b,y-26)],gold,6)
 for u in [x,b]:line([(u,y-43),(u,y-10)],gold,6)
 txt(x+r/2,y-107,label,93,gold)

def tag(label,kicker=''):
 size=125 if len(label)<13 else 87; x=104-int(48*(1-e));y=748
 if kicker:txt(x,y-106,kicker,32,gold,1,'lm',2)
 txt(x,y,label,size,cream,0,'lm',4);line([(x,844),(x+int(238*e),844)],gold,10)

def draw(k,label,p):
 if label:tag(label.replace('_',' '),{'870_LB':'TOTAL WEIGHT','220_KG':'THE KING','MEDICINE_HAT':'ALBERTA  /  CANADA','MEGACHESS':'BJERGSTED PARK','STAVANGER':'NORWAY','27_MAY_2009':'RECORD DATE','19_FT_4_IN':'EACH SIDE','47_INCHES':'KING HEIGHT','4_JUNE_2022':'NORWAY CHESS'}.get(label,''))
 if k in ['wood','air','tyres']:
  txt(1850,60,{'wood':'Aaaatu   /   CC BY-SA 4.0','air':'Godztian & Aqwis   /   CC BY-SA 3.0','tyres':'Spielvogel   /   CC0'}[k],23,cream,1,'rm',2)
  if k=='air':tag('STAVANGER','NORWAY    /    JUNE 2022')
  if k=='tyres' and not label:tag(f'{round(800*ease(t/.65))} TYRES','RECYCLED RUBBER')
 if k=='split':
  line([(960,0),(960,H)],cream,6)
  for a,name,num in [(480,'MEDICINE HAT','5.89 m'),(1440,'STAVANGER','11.5 m')]:
   txt(a,681,name,43,cream,1,stroke=3);txt(a,782+40*(1-e),num,143,gold,stroke=4)
 if k in ('height','small','child','bike'):
  for j in range(10):line([(100,830-j*72),(1820,830-j*72)],'#284049',2)
  h=476 if k in ('small','child') else 720
  icon('chess-king',590,830,h,gold);icon('person' if k!='bike' else 'motorcycle',1380,830,400 if k=='child' else 720 if k!='bike' else 375,cream)
  b=830-h*ease(t/.65);line([(182,830),(182,b)],gold,5)
  for y in [830,b]:line([(164,y),(200,y)],gold,5)
  txt(590,881,{'height':'1.80 m','bike':'220 kg'}.get(k,'119 cm'),65,gold)
  txt(1380,881,{'bike':'LARGE MOTORCYCLE','child':'1 m CHILD'}.get(k,'1.80 m ADULT'),56)
  if h==476:txt(590,239,'MEDICINE HAT',67)
  if k=='bike':txt(960,549,'≈',130,gold,2)
 if k in ['board','large']:
  name,num,sq=('MEDICINE HAT','5.89 m','74 cm') if k=='board' else ('STAVANGER','11.5 m','1.44 m')
  measure(1030,222,648,num);txt(160,315,name,49,gold,1,'lm');txt(155,465,num,210,cream,0,'lm');txt(160,635,'ONE SQUARE',38,cream,1,'lm');txt(155,734,'~ '+sq,107,gold,0,'lm')
  if p>.42:d.rectangle((1030,789,1111,870),outline=gold,width=9)
 if k=='compare':
  measure(245,530,328,'5.89 m');measure(1030,218,640,'11.5 m');txt(742,322,'1.95×',128,gold);txt(742,417,'AS WIDE',39,cream,1)
 if k=='map':
  # Natural Earth, equirectangular crop
  def pt(u):return (int((260+1393*u-960)*z+960),int((627-158*u-229*math.sin(math.pi*u)-540)*z+540))
  path=[pt(i/200) for i in range(int(200*min(1,p*1.22))+1)];line(path,gold,7)
  for x,y in [path[0],path[-1]]:d.ellipse((x-17,y-17,x+17,y+17),gold,cream,5)
  for u,city,country in [(0,'MEDICINE HAT','CANADA'),(1,'STAVANGER','NORWAY')]:
   if u and p<.69:continue
   x,y=pt(u);x=max(229,min(1690,x));txt(x,y+78,city,65,cream,stroke=3);txt(x,y+146,country,33,gold,1,stroke=2)
  txt(960,702,'N O R T H   A T L A N T I C',25,'#9bb9be',1)
 if k in ('history','duel','title','award','subscribe','end'):
  top,big,bot={'history':('WORLD CHESS CHAMPIONSHIP','1972','REYKJAVÍK  /  ICELAND'),'duel':('WORLD CHESS CHAMPIONSHIP','FISCHER  vs  SPASSKY','1972'),'title':("THE WORLD’S LARGEST",'CHESS SETUPS','ARE ABSOLUTELY MASSIVE!'),'award':('GUINNESS WORLD RECORD','LARGEST CHESS SET','MEDICINE HAT   /   2009'),'subscribe':('MORE CHESS','LIKE & SUBSCRIBE',''),'end':('','SEE YOU NEXT TIME!','')}[k]
  txt(960,272,top,58,cream,1);txt(960,479+55*(1-e),big,min(306,int(3510/len(big))),gold);line([(960-588*e,668),(960+588*e,668)],gold,6);txt(960,753,bot,52,cream,1)
 if k in ['phone','screen','blunder']:
  r=648 if k!='phone' else 440;x=960-r//2;y=494-r//2
  if k=='phone':d.rounded_rectangle((702,63,1218,913),69,'#081215',cream,6);d.rounded_rectangle((882,102,1038,117),8,cream);txt(960,203,'WHITE TO MOVE',29,gold,1)
  if k=='screen':d.rounded_rectangle((284,113,1636,871),24,'#081215',cream,6);line([(812,894),(1108,894)],cream,12)
  board(x,y,r,ease((t-.5)/.52) if k=='blunder' else 0)
  if k=='blunder' and t>.94:txt(1440,516,'??',208,'#ff694b')

@lru_cache(None)
def shade(level):
 a=np.interp(np.arange(H),[0,440,830,1080],[.9,1,.55 if level else .94,.23]);return np.tile(np.uint8(a[:,None,None]*255),(1,W,3))
def frames(idx,preview=False):
 global im,d,t,e,z
 length,cues=parts[idx];shots=[(f,s) for f,s,_ in cues if s]+[(length,'')];last=None
 for j,((start,s),(end,_)) in enumerate(zip(shots,shots[1:])):
  k,_,label=s.partition(':');n=end-start
  src={'split':['c36','n9'],'title':['n46'],'award':['c35'],'subscribe':['n48'],'end':['c128']}.get(k,[k] if k[0] in 'cn' and k[1:].isdigit() else [])
  reels=[Reel(q,n) for q in src];previous=last
  for i in ([n//2] if preview else range(n)):
   p=i/n;t=i/30;e=ease(t/.34);z=1.13-.115*math.sin(p*math.pi)
   if reels:
    views=[crop(r.frame(i),1.02+.09*(p if j%2 else 1-p),.5,.49,W//len(src)) for r in reels];a=np.hstack(views) if len(src)>1 else views[0]
   elif k in ['wood','tyres','air']:a=crop(asset(k+'.jpg'),1+.16*p,.4+p*.2)
   elif k=='map':a=crop(asset('atlas.png'),z)
   elif k in ["history","duel"]:a=crop(asset('wood.jpg'),1.35-.2*p)
   else:a=None
   if a is None:im=Image.new('RGB',(W,H),ink)
   else:
    dark=k in ['title','history','duel','award','subscribe','end'];a=cv.convertScaleAbs(a,alpha=.32 if dark else 1.054,beta=-4 if not dark else 0)
    a=cv.multiply(a,shade(bool(label or k in ['split','tyres','air'])),scale=1/255);im=Image.fromarray(cv.cvtColor(a,cv.COLOR_BGR2RGB))
   d=ImageDraw.Draw(im);draw(k,label,p)
   if previous is not None and i<6 and (not reels or k=='split' or j%4==0):im=Image.blend(previous,im,(i+1)/6)
   if i==n-1:last=im.copy()
   d=ImageDraw.Draw(im);cap=next(c for f,_,c in reversed(cues) if f<=start+i)
   size=58
   while font(size,1).getlength(cap)>1720:size-=2
   txt(960,973,cap,size,'white',1,stroke=5)
   if idx==9 and end-start-i<25 and end==length:im=Image.blend(Image.new('RGB',im.size),im,(n-i)/25)
   yield im

def render(idx):
 cmd=ff+['-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-crf','18',f'part{idx}.mp4']
 with sp.Popen(cmd,stdin=sp.PIPE) as enc:
  for im in frames(idx):enc.stdin.write(im.tobytes())
  enc.stdin.close();assert enc.wait()==0
if __name__=='__main__':
 if sys.argv[1]=='stitch':
  from score import stitch
  stitch(ff,parts)
 else:render(int(sys.argv[1]))
