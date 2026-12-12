"""Shot list in cuts.json; all timeline positions are integral 30 fps frames."""
from functools import lru_cache
import json,sys,subprocess as sp,math
import cv2 as cv,numpy as np,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
cv.setNumThreads(2)
ff=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y']
from timeline import parts,accents,caption_end,cards,reminder
from PIL import ImageFilter
# Keep the edit decision list and audio cues in 30 Hz units. Rasterize
# each half-tick independently using the 1080-line layout as design units.
W,H,FPS=2560,1440,60
def px(value):return round(value*H/1080)
def box(coords):return tuple(px(v) for v in coords)
class Canvas:
 def __init__(self,image):self.pen=ImageDraw.Draw(image)
 def rectangle(self,coords,fill=None,outline=None,width=1):
  self.pen.rectangle(box(coords),fill,outline,px(width))
 def rounded_rectangle(self,coords,radius,fill,outline=None,width=1):
  self.pen.rounded_rectangle(box(coords),px(radius),fill,outline,px(width))
 def ellipse(self,coords,fill=None,outline=None,width=1):
  self.pen.ellipse(box(coords),fill,outline,px(width))

cream='#fff8e7'; gold='#ffcb48'; ink='#112329'; teal='#286455'
@lru_cache(None)
def font(size,face):return ImageFont.truetype(['barlow-condensed.ttf','montserrat.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'][face],size)
def txt(x,y,s,size,color=cream,face=0,anchor='mm',stroke=0):
 d.pen.text(box((x,y)),s,color,font(px(size),face),anchor=anchor,stroke_width=px(stroke),stroke_fill='#091417')
def line(points,c=cream,w=4):d.pen.line([box(pt) for pt in points],c,px(w))
def ease(x):return 1-(1-min(1,max(0,x)))**3
@lru_cache(None)
def asset(k):return cv.imread(k)
@lru_cache(None)
def mask(k,h):
 m=Image.open(k+'.png').getchannel('A');return m.resize((int(m.width*h/m.height),h),Image.Resampling.LANCZOS)
def icon(k,x,y,h,c):
 x,y,h=box((x,y,h));m=mask(k,h);a=x-m.width//2;b=y-h;im.paste(c,(a,b,a+m.width,y),m)
def crop(a,z=1,x=.5,y=.5,w=W,h=H):
 s=min(a.shape[1]/w,a.shape[0]/h)/z
 return cv.warpAffine(a,np.float32([[s,0,(a.shape[1]-w*s)*x],[0,s,(a.shape[0]-h*s)*y]]),(w,h),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,borderMode=cv.BORDER_REPLICATE)
class Reel:
 def __init__(self,k,n):
  self.cap=cv.VideoCapture(k[0]+'.mp4');self.pos=-1;self.start=int(k[1:]);self.rate=self.cap.get(5)
  self.cap.set(1,round(self.start*self.rate)+2); self.speed=min(.91,(self.rate*(57.35-self.start) if k[0]=='n' else self.rate*{32:2.7,35:5,37:4,106:6,110:3,113:2,114:3,115:2.6,116:1.8,117:.7,138:4,14:3.4}.get(self.start,5))/n*30/self.rate)
  self.estimator=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
  self.a=None
  self.b=self.read()
 def read(self):
  ok,a=self.cap.read()
  if not ok or a[::24,::24].mean()<=3:
   if self.a is not None:return self.a
   if not ok:raise ValueError('Missing source at '+str(self.start))
  if a.shape[1]<1000:a=cv.addWeighted(a,1.32,cv.GaussianBlur(a,(5,5),1),-.32,0)
  return a
 def frame(self,i):
  # Interpolate before compositing. Skip hard cuts and unstable large motions.
  position=i*self.speed*self.rate/30
  while self.pos<math.floor(position):
   self.pos+=1;self.a=self.b;self.b=self.read();self.flow=None
  u=position-self.pos
  if u<.035 or self.a is self.b:return self.a
  if u>.965:return self.b
  h,w=self.a.shape[:2]
  if self.flow is None:
   a,b=[cv.cvtColor(cv.resize(frame,(448,252),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY) for frame in (self.a,self.b)]
   if cv.absdiff(a,b).mean()>31:self.flow=False
   else:
    field=self.estimator.calc(a,b,None)
    field*=np.float32([w/448,h/252])
    self.flow=field
  if self.flow is False:return self.a if u<.5 else self.b
  # Warp from the nearer exposure to avoid double edges on moving pieces.
  near=self.a if u<.5 else self.b
  offset=-u if u<.5 else 1-u
  grid=cv.resize(self.flow*offset,(w,h))
  grid[:,:,0]+=np.arange(w,dtype='f');grid[:,:,1]+=np.arange(h,dtype='f')[:,None]
  return cv.remap(near,grid,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)

def board(x,y,r,move=None,pawn=0):
 q=r/8
 for i in range(8):
  for j in range(8):
   X=x+i*q;Y=y+j*q
   d.rectangle((X,Y,X+q,Y+q),cream if (i+j)%2==0 else '#4f8875')
 if move is not None:
  for i,j,k in [(4,7,'♔'),(4,0,'♚'),(3,6,'♕'),(6,2,'♞'),(1,5,'♙'),(6,6,'♙'),(5,1,'♟')]:
   if k=='♙':j-=pawn
   if k=='♕':i+=2*move;j-=2*move
   txt(x+(i+.5)*q,y+(j+.46)*q,k,int(q*.89),ink,2)

def measure(x,y,r,label):
 board(x,y,r); b=x+r*ease(t/.62)
 line([(x,y-26),(b,y-26)],gold,6)
 for u in [x,b]:line([(u,y-43),(u,y-10)],gold,6)
 txt(x+r/2,y-107,label,93,gold)

def tag(label,kicker=''):
 size=125 if len(label)<13 else 87; x=104-int(48*(1-e));y=687
 if kicker:txt(x,y-106,kicker,32,gold,1,'lm',2)
 txt(x,y,label,size,cream,0,'lm',4);line([(x,777),(x+int(238*e),777)],gold,10)

def draw(k,label,p):
 if label:tag(label.replace('_',' '),{'870_LB':'TOTAL WEIGHT','220_KG':'THE KING','MEDICINE_HAT':'ALBERTA  /  CANADA','MEGACHESS':'BJERGSTED PARK','STAVANGER':'NORWAY','27_MAY_2009':'RECORD DATE','19_FT_4_IN':'EACH SIDE','47_INCHES':'KING HEIGHT','4_JUNE_2022':'NORWAY CHESS'}.get(label,''))
 if k in ['wood','air','tyres']:
  txt(1850,60,{'wood':'Aaaatu   /   CC BY-SA 4.0','air':'Godztian & Aqwis   /   CC BY-SA 3.0','tyres':'Spielvogel   /   CC0'}[k],23,cream,1,'rm',2)
  if k=='air':tag('BJERGSTED PARK','STAVANGER    /    JUNE 2022')
  if k=='tyres' and not label:tag(f'{round(800*ease(t/.65))} TYRES','RECYCLED RUBBER')
 if k=='split':
  line([(960,0),(960,1080)],cream,6)
  for a,name,num in [(480,'MEDICINE HAT','5.89 m'),(1440,'STAVANGER','11.5 m')]:
   txt(a,618,name,43,cream,1,stroke=3);txt(a,716+40*(1-e),num,143,gold,stroke=4)
 if k in ('height','small','child','bike'):
  for j in range(10):line([(100,830-j*72),(1820,830-j*72)],'#284049',2)
  h=476 if k in ('small','child') else 720
  icon('chess-king',590,830,h,gold);icon('person' if k!='bike' else 'motorcycle',1380,830,400 if k=='child' else 720 if k!='bike' else 375,cream)
  b=830-h*ease(t/.65);line([(182,830),(182,b)],gold,5)
  for y in [830,b]:line([(164,y),(200,y)],gold,5)
  if t>.25:txt(590,881,{'height':'1.80 m','bike':'220 kg'}.get(k,'119 cm'),65,gold)
  if t>.4:txt(1380,881,{'bike':'LARGE MOTORCYCLE','child':'1 m CHILD'}.get(k,'1.80 m ADULT'),56)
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
 if k in cards:
  top,big,bot={
   'history':('WORLD CHESS CHAMPIONSHIP','1972','REYKJAVÍK   /   ICELAND'),
   'duel':('WORLD CHESS CHAMPIONSHIP','FISCHER  vs  SPASSKY','1972'),
   'title':("THE WORLD’S LARGEST",'CHESS SETUPS','ARE ABSOLUTELY MASSIVE!'),
   'award':('GUINNESS WORLD RECORD','LARGEST CHESS SET','MEDICINE HAT   /   2009'),
   'canada':('01    /    CANADA','MEDICINE HAT','ALBERTA'),
   'norway':('02    /    NORWAY','MEGACHESS','STAVANGER'),
   'sting':('','GIANT CHESS','CANADA    /    NORWAY')}[k]
  if k=='sting':icon('chess-king',960,300,188,cream)
  txt(960,260,top,52,cream,1)
  size=min(273,int(3570/len(big)))
  while font(px(size),0).getlength(big)>px(1710):size-=2
  txt(960,462+64*(1-e),big,size,gold)
  line([(960-530*e,635),(960+530*e,635)],gold,7)
  txt(960,715+30*(1-e),bot,48,cream,1)
 if k=='weight':
  for i in range(32):
   x=245+i%8*205;y=161+i//8*158
   txt(x,y,'♜♞♝♛♚♝♞♜'[i%8] if i//8 in (0,3) else '♟',142,gold if i<32*ease(t/.85) else teal,2)
  txt(960,788,'32 PIECES',88,cream)
 if k=='local':
  x,y=520,493
  for r in [72,32,14]:d.ellipse((x-r,y-r,x+r,y+r),fill=gold if r==14 else None,outline=gold,width=4)
  txt(744,417,'ALBERTA   /   CANADA',37,cream,1,'lm');txt(735,527,'MEDICINE HAT',126,gold,0,'lm')
 if k in ('mini','overhead'):
  board(620,136,680,0,ease((t-.45)/.5))
  txt(960,83,'WHITE TO MOVE' if k=='mini' else 'MEDICINE HAT    /    64 SQUARES',34,gold,1)
 if k=='wheels':
  d.rectangle((1110,0,1920,1080),ink);line([(1110,0),(1110,1080)],gold,6)
  txt(1510,173,'HOW IT MOVES',73,gold);txt(1510,248,'ILLUSTRATION',25,cream,1)
  x=1405+round(186*ease(t/1.65));icon('chess-king',x,643,321,cream)
  line([(1180,718),(1850,718)],cream,4)
  for cx in [x-97,x+97]:
   d.ellipse((cx-35,645,cx+35,715),gold)
   angle=5*ease(t/1.65);line([(cx,680),(cx+28*math.sin(angle),680-28*math.cos(angle))],ink,7)
  txt(1510,777,'WHEELS UNDER THE BASE',34,gold,1)
 if k=='outro':
  txt(960,145,'YOUR MOVE',128,gold)
  line([(960-782*e,251),(960+782*e,251)],cream,3)
  txt(576,334,'WATCH NEXT',44,cream,1)
  d.rounded_rectangle((172,391,980,849),18,teal,cream,4)
  board(212,454,332)
  for i,j,v in [(7,0,'♚'),(5,2,'♔'),(6,3,'♕')]:txt(232+i*41.5,474+j*41.5,v,38,ink,2)
  txt(750,542,'MATE',134);txt(750,686,'IN ONE',117,gold)
  txt(1430,334,'MORE CHESS',44,cream,1)
  r=135+int(5*math.sin(2.4*t));d.ellipse((1430-r,564-r,1430+r,564+r),teal,gold,6)
  icon('chess-king',1430,650,178,cream)
  d.rounded_rectangle((1190,743,1670,845),51,gold);txt(1430,789,'SUBSCRIBE',50,ink,1)
 if k in ['phone','screen','blunder']:
  r=648 if k!='phone' else 440;x=960-r//2;y=494-r//2
  if k=='phone':d.rounded_rectangle((702,63,1218,913),69,'#081215',cream,6);d.rounded_rectangle((882,102,1038,117),8,cream);txt(960,203,'WHITE TO MOVE',29,gold,1)
  if k=='screen':d.rounded_rectangle((284,113,1636,871),24,'#081215',cream,6);line([(812,894),(1108,894)],cream,12)
  pawn=ease((t-.6)/.48) if k=='phone' else int(k=='screen')
  board(x,y,r,ease((t-.5)/.52) if k=='blunder' else 0,pawn)
  if k=='phone' and pawn==1:
   d.rectangle((727,169,1193,239),'#081215');txt(960,203,'BLACK TO MOVE',29,gold,1)
  if k=='blunder' and t>.94:txt(1440,516,'??',208,'#ff694b')

@lru_cache(None)
def blurred():return cv.GaussianBlur(asset('wood.jpg'),(0,0),5)

def balance(raw,canadian):
 # Per-shot balance from near-neutral midtones, never per-frame pumping.
 sample=raw[::9,::9].reshape(-1,3).astype(float)
 neutral=sample[(np.ptp(sample,axis=1)<32)&(sample.mean(1)>65)&(sample.mean(1)<225)]
 rgb=neutral.mean(0) if len(neutral)>15 else np.ones(3)
 gain=np.clip(rgb.mean()/rgb,.95,1.05)*[.983,1,1.019]
 ramp=(np.arange(256)[:,None]-122)*(1.09 if canadian else 1.035)+125
 return np.clip(ramp*gain,4,251).astype('uint8').reshape(256,1,3)

@lru_cache(maxsize=12)
def subtitle(cap,key):
 size=px(56)
 while font(size,1).getlength(cap)>px(1700):size-=1
 ft=font(size,1); w=int(ft.getlength(cap))+px(92)
 layer=Image.new('RGBA',(w,px(132)));pen=ImageDraw.Draw(layer)
 pen.rounded_rectangle((20,25,w-20,155),28,(0,6,9,180));layer=layer.filter(ImageFilter.GaussianBlur(8))
 pen=ImageDraw.Draw(layer);pen.rounded_rectangle((25,24,w-25,147),23,(7,19,21,194))
 x=px(46)
 lit=False
 for token in cap.split():
  pen.text((round(x),px(61)),token,font=ft,anchor='lm',fill=gold if not lit and token.strip('.,?!')==key else 'white',stroke_width=1,stroke_fill='#11191a')
  lit=lit or token.strip('.,?!')==key
  x+=ft.getlength(token+' ')
 return layer

@lru_cache(None)
def shade(level):
 a=np.interp(np.arange(H)*1080/H,[0,440,830,1080],[.9,1,.55 if level else .94,.23]);return np.tile(np.uint8(a[:,None,None]*255),(1,W,3))
@lru_cache(1)
def hook_type():
 # Align by the visible glyph bounds, not by the fonts' line heights.
 def lettering(text,face,px,color):
  f=ImageFont.truetype(face+'.ttf',round(px*H/1080))
  x,y,r,b=f.getbbox(text)
  layer=Image.new('RGBA',(r-x,b-y))
  ImageDraw.Draw(layer).text((-x,-y),text,font=f,fill=color)
  return layer
 number=lettering('220','anton',361,gold)
 unit=lettering('kg','anton',202,gold)
 question=lettering('CHESS PIECES?!','montserrat',105,'white')
 lock=Image.new('RGBA',box((1240,650)))
 x=(lock.width-number.width-unit.width-px(32))//2
 lock.alpha_composite(number,(x,px(72)))
 lock.alpha_composite(unit,(x+number.width+px(32),px(72)+number.height-unit.height))
 lock.alpha_composite(question,((lock.width-question.width)//2,px(114)+number.height))
 shadow=Image.new('RGBA',lock.size,(5,16,21,0))
 shadow.putalpha(lock.getchannel('A').filter(ImageFilter.GaussianBlur(13)))
 layer=Image.new('RGBA',lock.size)
 layer.alpha_composite(shadow,(0,10));layer.alpha_composite(lock)
 return layer

def opening(scene,seconds,cut_time):
 # Integrate a radial zoom shutter on the footage only, before titles/subtitles.
 strength=ease((4.8-seconds)/.28)
 aperture=(.08+.15*(1-ease(cut_time/.35)))*strength
 base=cv.resize(np.asarray(scene),(768,432),interpolation=cv.INTER_AREA)
 base=cv.GaussianBlur(base,(0,0),2.6)
 blur=np.zeros_like(base,dtype=np.float32)
 for scale in np.linspace(1,1+aperture,14):
  blur+=crop(base,scale,w=768,h=432)
 blurred=cv.convertScaleAbs(blur,alpha=.49/14,beta=4)
 bg=Image.fromarray(cv.resize(blurred,(W,H),interpolation=cv.INTER_LINEAR))
 if strength<1:bg=Image.blend(scene,bg,strength)
 layer=hook_type();scale=.91+.09*ease(seconds/.24)+.025*seconds/4.8
 layer=layer.resize((round(layer.width*scale),round(layer.height*scale)),Image.Resampling.LANCZOS)
 if strength<1:layer.putalpha(layer.getchannel('A').point(lambda a:round(a*strength)))
 bg.paste(layer,((W-layer.width)//2,px(555)-layer.height//2),layer)
 return bg

def frames(idx,preview=False):
 global im,d,t,e,z
 length,cues=parts[idx];shots=[(f,s) for f,s,_ in cues if s]+[(length,'')];last=None
 for j,((start,s),(end,_)) in enumerate(zip(shots,shots[1:])):
  k,_,label=s.partition(':');n=end-start
  src={'split':['c37','n10'] if idx==5 else (['c109','n50'] if j==0 else ['c128','n6']),'title':['n46'],'award':['c38'],'canada':['c108'],'norway':['n26'],'crowd':['n27'],'wheels':['n38']}.get(k,[k] if k[0] in 'cn' and k[1:].isdigit() else [])
  reels=[Reel(q,n) for q in src];previous=last; looks=[None]*len(src)
  for tick in ([n] if preview else range(2*n)):
   i=tick/2
   p=i/n;t=i/30;e=ease(t/.34);z=1.13-.115*math.sin(p*math.pi)
   if reels:
    views=[]
    for v,r in enumerate(reels):
     raw=r.frame(i);canadian=src[v][0]=='c'
     if looks[v] is None:looks[v]=balance(raw,canadian)
     if canadian and r.start in (44,54,55,69,71,101):
      view=crop(raw[:,:640],1.01+.045*p,.5,.19)
     elif canadian:
      # Keep the action below the top 15% broadcast strip.
      view=crop(raw[70:],1.005+.063*p,.5,.32,W//len(src))
     elif k=='wheels':view=crop(raw,1.64+.08*p,.40,1.,px(1110))
     elif k=='crowd':view=crop(raw,1.64+.09*p,.64,.15)
     else:view=crop(raw,1.01+.067*(p if j%2 else 1-p),.5,.49,W//len(src))
     views.append(cv.LUT(view,looks[v]))
    a=np.hstack(views) if len(src)>1 else views[0]
    if k=='wheels':a=cv.copyMakeBorder(a,0,0,0,px(810),cv.BORDER_CONSTANT)
   elif k in ['wood','tyres','air']:a=crop(asset(k+'.jpg'),1+.12*p,.4+p*.2)
   elif k=='map':a=crop(asset('atlas.png'),z)
   elif k=='local':
    scale=2.0+.14*p
    a=crop(asset('atlas.png'),scale,(260*scale-520)/(1920*(scale-1)),(627*scale-493)/(1080*(scale-1)))
   elif k in ['history','duel']:a=crop(blurred(),1.3-.14*p)
   else:a=None
   if a is None:im=Image.new('RGB',(W,H),ink)
   else:
    if k in cards or k=='local':a=cv.addWeighted(a,.29,np.full_like(a,(41,35,17)),.6,0)
    a=cv.multiply(a,shade(bool(label or k in ['split','tyres','air'] or (idx==0 and start<150))),scale=1/255)
    im=Image.fromarray(cv.cvtColor(a,cv.COLOR_BGR2RGB))
   d=Canvas(im);draw(k,label,p)
   if k in ['height','bike','small','child','phone','screen','compare','board','large','blunder']:
    im=im.resize(box((1766,994)),Image.Resampling.LANCZOS); canvas=Image.new('RGB',(W,H),ink);canvas.paste(im,box((77,-18)));im=canvas
   d=Canvas(im);now=(sum(a for a,_ in parts[:idx])+start+i)/30
   if reminder<=now<reminder+1.7:
    x=1480+int(460*(1-ease((now-reminder)/.23)))
    d.rounded_rectangle((x,69,x+354,157),44,gold);txt(x+177,110,'SUBSCRIBE',38,ink,1)
   if previous is not None and i<6 and (not reels or k=='split' or j%4==0):im=Image.blend(previous,im,(i+.5)/6)
   if tick==2*n-1:last=im.copy()
   if now<4.8:im=opening(im,now,t)
   if idx!=9 or start+i<caption_end:
    which=next(m for m in reversed(range(len(cues))) if cues[m][0]<=start+i)
    sub=subtitle(cues[which][2],accents[idx][which]);im.paste(sub,(W//2-sub.width//2,px(909)-sub.height//2),sub)
   yield im

def render(idx):
 cmd=ff+['-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-crf','16','-maxrate','30M','-bufsize','45M','-g','120',f'part{idx}.mp4']
 with sp.Popen(cmd,stdin=sp.PIPE) as enc:
  for im in frames(idx):enc.stdin.write(im.tobytes())
  enc.stdin.close();assert enc.wait()==0
if __name__=='__main__':
 if sys.argv[1]=='stitch':
  from score import stitch
  stitch(ff,parts)
 else:render(int(sys.argv[1]))
