import subprocess, imageio_ffmpeg
import pocketsphinx as ps,re,wave,json
nums={'4000':'four thousand','3000':'three thousand','3500':'thirty five hundred'}
extra={'elo':'EH L OW','grandmasters':'G R AE N D M AE S T ER Z'}
allcuts=[]
for i,block in enumerate(open('edit.txt').read().strip().split('\n\n')):
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-i',f'{i}.flac','-ar','16000',f'{i}.wav'],check=True)
 d=ps.Decoder(lm=None,loglevel='ERROR',beam=1e-75,wbeam=1e-60); words=[]; cuts=[]
 for line in block.splitlines():
  shot,text=line.split(' ',1)
  for j,cap in enumerate(text.split('|')):
   cuts.append([len(words),shot if not j else '',cap]);
   for w in cap.lower().replace('-',' ').split():
    w=w.strip('.,?!');words.extend(nums.get(w,w).split())
 for w in set(words):
  if not d.lookup_word(w):
   if w not in extra:print('unknown',w)
   d.add_word(w,extra.get(w,'AH'))
 d.set_align_text(' '.join(words));f=wave.open(f'{i}.wav');n=f.getnframes();d.start_utt();d.process_raw(f.readframes(n),full_utt=True);d.end_utt();s=[x for x in d.seg() if not x.word.startswith('<')];assert len(s)==len(words),(i,len(s),len(words));
 for c in cuts:c[0]=round(s[c[0]].start_frame*.3)
 cuts[0][0]=0;end=round(n*30/16000)+[9,7,8,11,7,9,24][i];print(i,[(a[1],round((b[0]-a[0])/30,1)) for a,b in zip(cuts,cuts[1:]+[[end]])]);allcuts.append([end,cuts])
json.dump(allcuts,open('cuts.json','w'),indent=1)

def stamp(frame):
 seconds,ms=divmod(round(frame*1000/30),1000)
 return f'00:{seconds//60:02}:{seconds%60:02},{ms:03}'

start=0
index=0
with open('Elo4000.srt','w') as out:
 for n,cues in allcuts:
  for (f,_,cap),(end,*_) in zip(cues,cues[1:]+[[n]]):
   assert end>f
   index+=1
   print(index,stamp(start+f)+' --> '+stamp(start+end),cap.replace('Doctor Bill','Dr. Bill'),'',file=out,sep='\n')
  start+=n
print(index,start,start/30)
