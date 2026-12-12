"""Continuous 48kHz soundtrack with a plucked motif, bass and wood percussion."""
import numpy as np, subprocess as sp, wave
from timeline import cards, figures, reminder
R=48000
def soundtrack(ff,parts):
 length=sum(n for n,_ in parts)*1600
 voice=np.zeros(length,'f');music=np.zeros((length,2),'f');rng=np.random.default_rng(37)
 def add(pos,a,pan=0):
  i=round(pos*R); b=music[i:i+len(a)];b[:,0]+=a[:len(b)]*(1-pan);b[:,1]+=a[:len(b)]*(1+pan)
 def time(sec):return np.arange(round(sec*R))/R
 def note(pos,midi,vol,dur,pan=0,pad=False):
  t=time(dur);q=2*np.pi*t*440*2**((midi-69)/12)
  a=np.sin(q)+.34*np.sin(2.001*q)+.14*np.sin(3*q)+.15*np.sin(q*1.004)
  env=np.sin(np.pi*t/dur)**2 if pad else np.minimum(1,t*185)*np.exp(-6*t/dur)
  add(pos,vol*a*env,pan)
 def kick(pos,v):
  t=time(.57);add(pos,v*np.sin(310*t+26*(1-np.exp(-29*t)))*np.exp(-10*t))
 def click(pos,v,tone):
  t=time(.19);a=np.sin(t*tone*6.28)+.48*np.sin(t*tone*10.3)+.19*rng.normal(size=len(t));add(pos,v*a*np.exp(-42*t))
 def sweep(pos,v):
  t=time(.68);a=np.convolve(rng.normal(size=len(t)),np.ones(33)/6,'same');add(max(0,pos-.51),v*a*np.sin(np.pi*t/.68)**3)
 fx=music; lifts=[]
 offset=0; breaks=[];quiet_cues=[]
 for i,(frames,cues) in enumerate(parts):
  a=np.frombuffer(sp.check_output(ff+['-i',f'{i}.flac','-ar','48000','-ac','1','-f','f32le','-']),'<f4');assert len(a)<=frames*1600
  voice[offset:offset+len(a)]=a*(.117/np.sqrt(np.mean(a*a)))
  for f,s,_ in cues:
   if not s:continue
   pos=offset/R+f/30;k=s.split(':')[0]
   if k in ('map','blunder'):quiet_cues.append(pos)
   if k in cards or k in figures or ':' in s or k in ('map','outro','tyres','air'):
    strong=k in cards or k in ('outro','map','compare','bike')
    sweep(pos,.026 if strong else .012)
    click(pos+.09,.071 if strong else .047,530+20*(f%13))
    if strong:kick(pos+.04,.13);breaks.append(pos)
    if k in figures:lifts.append(pos)
   if k in ('height','child','small','bike','compare','split'):
    click(pos+.25,.096,680);click(pos+.4,.081,935)
    if k in ('bike','compare'):kick(pos+.25,.135)
   if k in ('phone','mini','overhead'):click(pos+(1.08 if k=='phone' else .95),.122,395)
   if k=='sting':
    for j,m in enumerate([62,69,74]):note(pos+.105*j,m,.052,.84)
   if k=='blunder':click(pos+.93,.15,380);note(pos+1,49,.07,1);note(pos+1.21,42,.08,1.5)
   if i==0 and f<152:click(pos,.104,420+f)
  offset+=frames*1600
 kick(0,.16);sweep(reminder,.014);click(reminder+.16,.098,760)
 music=np.zeros_like(fx)
 # 120 bpm, eight-bar cycles with a quieter middle eight
 chords=[(38,53,57,64,65),(34,53,58,62,69),(41,53,60,65,69),(36,52,55,62,67)]
 for bar,start in enumerate(np.arange(0,length/R-1.8,2.)):
  root,*notes=chords[bar//2%4];quiet=bar%16 in [7,14,15] or any(pos-2<start<pos+3 for pos in quiet_cues)
  for j,m in enumerate(notes):note(start,m,.0065,2.45,(-1)**j*.38,True)
  for j in ([0,5] if quiet else [0,3,4,7]):note(start+.25*j,root+(12 if j==7 else 0),.035,1.18)
  for j in ([0,3,6] if bar%4<2 else [0,2,3,5,6,7]):
   note(start+.25*j,notes[(j+bar//4)%4]+(12 if bar%8>=4 else 0),.016,.85,(-1)**j*.32)
  if not quiet:
   kick(start,.07);kick(start+1.25,.047)
   for q in [.5,1.5]:click(start+q,.029,305)
   for q in range(8):
    t=time(.075);add(start+q*.25,np.diff(rng.normal(size=len(t)+1))*np.exp(-78*t)*(.008 if q%2 else .004),.36)
 for pos in breaks:
  i=int(pos*R);music[max(0,i-12000):i]*=np.linspace(1,.33,min(i,12000))[:,None]
 music[-2*R:]*=np.linspace(1,0,2*R)[:,None]
 # Set the bed ~18 dB below voice while talking. Hold through breaths.
 blocks=np.pad(voice,(0,(-length)%480)).reshape(-1,480)
 active=(np.mean(blocks**2,axis=1)>.0003).astype(float)
 envelope=np.minimum(1,np.convolve(active,np.ones(65)/14,mode='same'))
 times=np.arange(len(active))*.01
 lift=np.zeros_like(times)
 for pos in lifts:lift=np.maximum(lift,np.interp(times-pos,[-.15,.2,1.7,2.3],[0,2,2,0]))
 gain=10**((-18*envelope+lift)/20)
 # Ease into the music-only tail without a large level jump.
 gain=np.minimum(gain,.41)
 music*=.117/np.sqrt(np.mean(music**2))
 music*=np.interp(np.arange(length),np.arange(len(gain))*480,gain)[:,None]
 mix=np.tanh(1.34*(voice[:,None]+music+fx))*.93
 with wave.open('mix.wav','wb') as out:
  out.setparams((2,2,R,0,'NONE',''));out.writeframes((mix*32767).astype('<i2').tobytes())
def stitch(ff,parts):
 soundtrack(ff,parts)
 with open('list.txt','w') as file:
  for j in range(len(parts)):file.write(f'file part{j}.mp4\n')
 cmd=ff+['-f','concat','-safe','0','-i','list.txt','-i','mix.wav','-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart','GiantChess-HQ.mp4']
 sp.run(cmd,check=True)
 # Validate the complete export, not just the first rendered part.
 import cv2 as cv
 capture=cv.VideoCapture('GiantChess-HQ.mp4')
 actual=tuple(round(capture.get(p)) for p in (cv.CAP_PROP_FRAME_WIDTH,cv.CAP_PROP_FRAME_HEIGHT,cv.CAP_PROP_FPS,cv.CAP_PROP_FRAME_COUNT))
 capture.release()
 expected=(2560,1440,60,2*sum(n for n,_ in parts))
 assert actual==expected,(actual,expected)
 print('Verified QHD master:',actual)
