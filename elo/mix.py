"""Voice and short, picture-synchronised foley only. No music bed."""
import numpy as np
import subprocess as sp
import wave

R = 48000
MARKS = {'ladder': 1, 'point': .62, 'win': .65, 'loss': .85, 'curve': 1.03,
         'ceiling': .38, 'end': .85, 'rules': .26, 'three': .26, 'higher': .26,
         'limit': .26, 'M189': .3, 'M127': .3}


def soundtrack(ff, parts):
    voice = np.zeros(sum(n for n, _ in parts) * 1600, dtype='f')
    fx = np.zeros_like(voice)
    rng = np.random.default_rng(47)

    def pencil(pos, duration=.34):
        t = np.arange(round(duration * R)) / R
        scratch = np.convolve(rng.normal(size=len(t)), [.25,.48,.18,-.28,-.45,-.18], 'same')
        envelope = np.sin(np.pi*t/duration)**1.4 * (.7+.25*np.sin(93*t)+.15*np.sin(276*t))
        fx[pos:pos+len(t)] += .015 * scratch * envelope

    def piece(pos):
        t = np.arange(round(.13*R))/R
        wood = np.sin(2*np.pi*407*t) + .4*np.sin(2*np.pi*723*t)
        fx[pos:pos+len(t)] += .063 * (wood+.36*rng.normal(size=len(t))) * np.exp(-57*t)

    offset = 0
    for i, (frames, cues) in enumerate(parts):
        cmd = ff + ['-i', f'{i}.flac', '-ar', str(R), '-ac', '1', '-f', 'f32le', '-']
        take = np.frombuffer(sp.check_output(cmd), '<f4')
        assert len(take) <= frames*1600
        voice[offset:offset+len(take)] = take * (.142 / np.sqrt(np.mean(take**2)))
        for f, shot, _ in cues:
            key = shot.split('@')[0]
            pos = offset + f*1600
            if key in MARKS:
                pencil(pos+round(MARKS[key]*R))
            if key == 'streak':
                for j in range(8):
                    pencil(pos+round(.21*j*R), .11)
            if key in ('point','pair','shift','empty','B743'):
                piece(pos+round((.62 if key=='point' else .35)*R))
        offset += frames*1600
    # Keep speech centered and leave the tail quiet after the final annotation.
    mix = .94*np.tanh(1.11*(voice+fx))
    with wave.open('mix.wav','wb') as out:
        out.setparams((2,2,R,0,'NONE',''))
        out.writeframes(np.repeat((mix*32767).astype('<i2'),2).tobytes())

def stitch(ff,parts):
 soundtrack(ff,parts)
 with open('list.txt','w') as file:
  for j in range(len(parts)):file.write(f'file part{j}.mp4\n')
 cmd=ff+['-f','concat','-safe','0','-i','list.txt','-i','mix.wav','-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart','Nobody-Will-Ever-Reach-4000-Elo.mp4']
 sp.run(cmd,check=True)
 # Validate the complete export, not just the first rendered part.
 import cv2 as cv
 capture=cv.VideoCapture('Nobody-Will-Ever-Reach-4000-Elo.mp4')
 actual=tuple(round(capture.get(p)) for p in (cv.CAP_PROP_FRAME_WIDTH,cv.CAP_PROP_FRAME_HEIGHT,cv.CAP_PROP_FPS,cv.CAP_PROP_FRAME_COUNT))
 capture.release()
 expected=(2560,1440,60,2*sum(n for n,_ in parts))
 assert actual==expected,(actual,expected)
 print('Verified QHD master:',actual)
 sp.run(ff+['-i','Nobody-Will-Ever-Reach-4000-Elo.mp4','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-preset','veryfast','-b:v','4850k','-maxrate','8500k','-bufsize','12M','-c:a','copy','-movflags','+faststart','Elo-Review.mp4'],check=True)
