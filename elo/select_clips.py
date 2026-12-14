"""Extract only the picture ranges used by the edit. Original sound is excluded."""
from pathlib import Path
import json, subprocess, imageio_ffmpeg
from PIL import Image, ImageDraw
ff=[imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-loglevel','error','-y']
reels={k:next(Path('../google_drive').glob(stem+'*')) for k,stem in zip('ABCTM',['Amazing-HDR','Best-Chess','Clips-that','The-Chess-Game','Magnus-Carlsen'])}
folder=Path('shots');folder.mkdir(exist_ok=True)
sheet=Image.new('RGB',(960,4000));d=ImageDraw.Draw(sheet);row=0
for n,cues in json.load(open('cuts.json')):
 shots=[(f,s.split('@')[-1]) for f,s,_ in cues if s]+[(n,'')]
 for (start,key),(end,_) in zip(shots,shots[1:]):
  if key[0] not in reels:continue
  length=(end-start)/30;path=folder/(key+'.mp4');speed=.87
  if not path.exists():
   subprocess.run(ff+['-ss',key[1:],'-i',str(reels[key[0]]),'-t',str(length*speed+.1),'-an','-vf','crop=1920:790' if key[0]=='T' else 'crop=880:720' if key[0]=='M' else 'null','-c:v','libx264','-crf','16','-preset','veryfast',str(path)],check=True)
  for j in range(4):
   subprocess.run(ff+['-ss',str(length*speed*(j+.1)/4),'-i',str(path),'-frames:v','1','-vf','scale=224:112','media/example.jpg'],check=True)
   sheet.paste(Image.open('media/example.jpg'),(j*224,row*114));d.text((898,row*114+44),key)
  row+=1
sheet.crop((0,0,960,row*114)).save('media/select.jpg')
