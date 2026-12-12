import subprocess, imageio_ffmpeg
import pocketsphinx as ps,re,wave,json
nums={'27':'twenty seventh','2009':'two thousand nine','5.89':'five point eight nine','19':'nineteen','119':'one hundred and nineteen','870':'eight hundred and seventy','2022':'twenty twenty two','11.5':'eleven point five','1.8':'one point eight','220':'two hundred and twenty','800':'eight hundred','1972':'nineteen seventy two'}
extra={'playable':'P L EY AH B AH L','megachess':'M EH G AH CH EH S','bjergsted':'B Y ER G S T EH D','stavanger':'S T AH V AE NG ER','chessboard':'CH EH S B AO R D','chessboards':'CH EH S B AO R D Z','setups':'S EH T AH P S','centimetres':'S EH N T AH M IY T ER Z','metres':'M IY T ER Z','recognised':'R EH K AH G N AY Z D','tyres':'T AY ER Z','spassky':'S P AE S K IY','carlsen':'K AA R L S AH N','viswanathan':'V IH SH W AH N AA TH AH N','anand':'AH N AA N D'}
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
 cuts[0][0]=0;end=round(n*30/16000)+[4,5,6,6,10,6,5,6,7,40][i];print(i,[(a[1],round((b[0]-a[0])/30,1)) for a,b in zip(cuts,cuts[1:]+[[end]])]);allcuts.append([end,cuts])
json.dump(allcuts,open('cuts.json','w'),indent=1)

def stamp(frame):
 seconds,ms=divmod(round(frame*1000/30),1000)
 return f'00:{seconds//60:02}:{seconds%60:02},{ms:03}'

start=0
index=0
with open('GiantChess.srt','w') as out:
 for n,cues in allcuts:
  for (f,_,cap),(end,*_) in zip(cues,cues[1:]+[[n]]):
   assert end>f
   index+=1
   print(index,stamp(start+f)+' --> '+stamp(start+end),cap.replace('Doctor Bill','Dr. Bill'),'',file=out,sep='\n')
  start+=n
print(index,start,start/30)
