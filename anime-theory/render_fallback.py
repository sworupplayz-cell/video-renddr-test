import math, os, sys, subprocess, time, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
ROOT=Path(__file__).resolve().parent
PUBLIC=ROOT/'public'
OUT=ROOT/'out'; OUT.mkdir(exist_ok=True)
WIDTH,HEIGHT,FPS=1920,1080,30
DEST=OUT/'Eren-Theory-1080p-30fps.mp4'
FONT_HEAD=ImageFont.truetype(str(PUBLIC/'ArchivoBlack-Regular.ttf'), 78)
FONT_HEAD_LARGE=ImageFont.truetype(str(PUBLIC/'ArchivoBlack-Regular.ttf'), 88)
FONT_LABEL=ImageFont.truetype(str(PUBLIC/'Inter-Black.ttf'), 21)
FONT_META=ImageFont.truetype(str(PUBLIC/'Inter-Bold.ttf'), 20)
FONT_FOOT=ImageFont.truetype(str(PUBLIC/'Inter-Bold.ttf'), 16)
FONT_CAP=ImageFont.truetype(str(PUBLIC/'Inter-Bold.ttf'), 29)
CREAM=(240,230,209); MUTED=(197,187,166); LINE=(217,208,186)
ACCENTS={'red':(226,81,60),'gold':(220,174,98),'blue':(131,181,194),'pale':(178,196,193)}
# section start/end, title card, emphasized line, artwork motif, accent
S=[
(0,13,1,'THE QUESTION','Was Eren\nEver Free?','THE FUTURE DID NOT FORCE HIM. IT EXPOSED HIM.','cage','red'),
(13,26,1,'THE QUESTION','He saw the\nroad ahead.','AND STILL WALKED TOWARD IT.','mirror','gold'),
(26,39,1,'THE QUESTION','A dream.\nA scarf.\nA choice.','THE CLUE IS THERE FROM THE START.','scarf','red'),
(39,53.76,1,'THE QUESTION','The cage\nwas his, too.','ESCAPE AND CONTROL CAN LOOK ALIKE.','cage','red'),
(53.76,67,2,'THE HORIZON','The walls\nwere not\nthe whole world.','THEN THE SEA BECAME A PROMISE.','horizon','blue'),
(67,80,2,'THE HORIZON','Across the sea,\nnew enemies.','A BIGGER WORLD DID NOT MEAN PEACE.','horizon','gold'),
(80,94,2,'THE HORIZON','Every horizon\nhid a border.','FEAR BUILT WALLS WITHOUT STONE.','border','red'),
(94,110.48,2,'THE HORIZON','The future\nlooked back.','MEMORY AS MIRROR — NOT A MAP.','mirror','pale'),
(110.48,124,3,'THE MIRROR','An empty\npage.','THE WISH WAS NEVER CLEAN OR SIMPLE.','book','gold'),
(124,138,3,'THE MIRROR','A boy who\nwould not stop.','THE MEMORIES GAVE THE WANT A PATH.','ash','red'),
(138,152,3,'THE MIRROR','He knew\nthe cost.','KNOWING DID NOT ERASE THE DESIRE.','mirror','pale'),
(152,166.60,3,'THE MIRROR','That is harder\nto forgive.','FATE IS AN EASY THING TO BLAME.','ash','red'),
(166.60,179,4,'THE CHOICE','Then the story\nturns to Mikasa.','THE LAST ANSWER IS NOT EREN’S.','thread','red'),
(179,193,4,'THE CHOICE','Love is not\nobedience.','SHE CAN LOVE HIM AND SAY NO.','scarf','red'),
(193,207,4,'THE CHOICE','One act\nlet go.','MIKASA’S CHOICE REACHES YMIR.','thread','gold'),
(207,221,4,'THE CHOICE','He could make\nthe crisis.','HE COULD NOT CHOOSE HER ANSWER.','border','blue'),
(221,236.64,4,'THE CHOICE','The future\ncould not take\nthat choice.','MIKASA’S FREEDOM WAS HER OWN.','scarf','red'),
]
TEXTS=[
"Eren Yeager says he wants freedom. But here is the strange part: by the end of the story, he has seen the future, and still walks straight into it. So was he trapped by fate? Or did the future show him what he already wanted? My read is that the memories did not make Eren choose the Rumbling. They showed him the choice he was already moving toward. And that matters, because it changes the story from a simple fight against destiny into something more painful. Eren is not only trying to escape a cage. He is also the one building it. To see why, we need to go back to the first time the story gives us a clue. Not to the final battle. Not even to the basement. To a dream, a scarf, and a boy who cannot stand watching someone else decide what his life will be.",
"As a child, Eren sees the walls as the whole world. Then he learns that the walls are a prison, and the sea becomes a promise. He imagines that crossing it will mean freedom. But when he finally reaches the shore, the view does not feel like a victory. There are people across the water, and they are afraid of him before they even know his name. The world is bigger, but the conflict is still there. This is the first crack in Eren's idea of freedom. He wanted an open horizon. Instead, every new place brings another boundary: walls between nations, fear between people, and memories that lock him to what comes next. The Attack Titan makes that feeling literal. Eren can see memories from the future, but those memories are not a map that forces every step. They are more like a mirror. He sees the choices ahead, and the future he sees grows from the person he already is.",
"That is why Eren's final confession matters. He says he wanted the world outside to look empty, like the pages in Armin's book. This is not a clean political plan. It is an ugly, childish wish that has survived inside him. Eren wanted to be the one who moved forward, the one who could not be stopped. The memories gave that wish a path, and they also showed him the cost. He still went on. So the tragedy is not that Eren had no choice at all. It is that knowing the cost did not erase the desire. He chose, and at the same time he felt pulled toward the choice by everything he had become. That is much harder than saying fate made him do it. Fate can be blamed. A person who understands what he is doing is harder to forgive. Still, the story does not leave us with Eren alone. It gives the final answer to Mikasa.",
"For years, Mikasa's love for Eren is treated like a bond that cannot be cut. The Founder, Ymir, watches that bond because she too is caught in love for someone who hurt her. Mikasa's choice shows a different kind of love: she can care for Eren and still refuse what he has done. She stops him, even though it breaks her heart. That choice gives Ymir a way to let go, and the power of the Titans ends. This is where my theory comes together. Eren may have moved forward because he believed the road had to reach Mikasa's decision. But he did not control what that decision meant. He could create the crisis. He could not make her answer. The freedom he kept chasing was never his to hand to anyone else. Mikasa had to claim hers. So when we ask whether Eren was free, the story gives us no easy yes. He saw the future, wanted it, feared it, and walked into it anyway. But one choice at the end still belonged to someone else. That is why Mikasa's final act is not just an ending. It is the one moment the future cannot take away from her."
]
DURS=[53.76,56.72,56.12,70.04]
PARTS=[sum(DURS[:i]) for i in range(4)]

def make_cues():
    cues=[]
    for i,txt in enumerate(TEXTS):
        sentences=re.findall(r'[^.!?]+[.!?]+|[^.!?]+$',txt)
        phrases=[]
        for sentence in sentences:
            words=sentence.strip().split()
            for j in range(0,len(words),8): phrases.append(' '.join(words[j:j+8]))
        total=sum(len(p.split()) for p in phrases); t=PARTS[i]
        for phrase in phrases:
            span=DURS[i]*len(phrase.split())/total
            cues.append((t,t+span,phrase));t+=span
    return cues
CUES=make_cues()

# A reusable deep-blue paper field with a quiet printed-grid texture.
def make_background():
    im=Image.new('RGB',(WIDTH,HEIGHT)); px=im.load()
    for y in range(HEIGHT):
        f=y/(HEIGHT-1); col=(int(13-4*f),int(24-7*f),int(31-8*f))
        for x in range(WIDTH): px[x,y]=col
    d=ImageDraw.Draw(im,'RGBA')
    for x in range(0,WIDTH,96): d.line((x,0,x,HEIGHT),fill=(210,210,195,8),width=1)
    for y in range(0,HEIGHT,96): d.line((0,y,WIDTH,y),fill=(210,210,195,7),width=1)
    # paper specks are fixed, understated, and not a noisy full-frame filter
    for i in range(3500):
        x=(i*7919+31)%WIDTH; y=(i*1543+17)%HEIGHT
        d.point((x,y),fill=(235,220,190,18 if i%4 else 27))
    # static atmospheric glow behind the cut-paper art
    glow=Image.new('RGBA',(WIDTH,HEIGHT),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    for r in range(330,0,-8):
        a=int(0.12*(1-r/330)*255)
        gd.ellipse((1450-r,450-r,1450+r,450+r),fill=(101,127,124,a))
    im=Image.alpha_composite(im.convert('RGBA'),glow)
    # Smooth center vignette, painted once into the paper field (no hard separator strip).
    shade=Image.new('RGBA',(WIDTH,HEIGHT),(0,0,0,0)); sd=ImageDraw.Draw(shade)
    for x in range(790,1360):
        u=(x-790)/570; a=int(92*(math.sin(math.pi*u)**2))
        sd.line((x,0,x,HEIGHT),fill=(5,10,15,a),width=1)
    return Image.alpha_composite(im,shade)
BG=make_background()

def roundline(draw, pts, fill, width):
    draw.line(pts,fill=fill,width=width,joint='curve')
    r=width/2
    for x,y in [pts[0],pts[-1]]: draw.ellipse((x-r,y-r,x+r,y+r),fill=fill)

def art_panel(mood, accent, drift, t):
    im=Image.new('RGBA',(640,640),(0,0,0,0));d=ImageDraw.Draw(im,'RGBA')
    cream=(218,208,186,130); ac=(*accent,230)
    # ink-ring and red registration marks
    d.ellipse((39,39,601,601),outline=(225,218,197,40),width=2)
    d.ellipse((61,61,579,579),outline=(225,218,197,55),width=1)
    for deg in range(0,360,15):
        a=math.radians(deg); x1=320+math.cos(a)*270; y1=320+math.sin(a)*270
        x2=320+math.cos(a)*282; y2=320+math.sin(a)*282
        d.line((x1,y1,x2,y2),fill=(221,212,194,85),width=2)
    dx=int(math.sin(t*1.1)*7+drift*8); dy=int(math.cos(t*.7)*6)
    if mood=='cage':
        for x in [164,230,410,476]:
            d.rectangle((x+dx,115, x+dx+42,545),fill=(11,20,26,255),outline=cream,width=3)
        for y in [190,275,360,445,530]: roundline(d,[(145,y),(495,y)],(218,208,186,57),2)
        d.polygon([(285+dx,558),(295+dx,449),(330+dx,404),(365+dx,449),(375+dx,558)],fill=(6,12,17,255),outline=ac)
        d.ellipse((304+dx,365,356+dx,418),fill=(6,12,17,255),outline=ac,width=3)
    elif mood=='horizon':
        d.ellipse((270,95,465,290),fill=(*accent,190))
        for n in range(4):
            y=365+n*44; amp=17
            pts=[(70,y+int(math.sin(x/44+t*1.7+n)*amp)) for x in range(60,585,12)]
            roundline(d,pts,(221,214,195,105-n*12),3)
        d.rectangle((90,225,150,555),fill=(11,21,27,255),outline=cream,width=3)
        for y in [285,350,415,480]: d.line((90,y,150,y),fill=(219,208,186,80),width=2)
        d.polygon([(320,560),(328,469),(362,414),(395,469),(402,560)],fill=(7,14,19,255),outline=ac)
        d.ellipse((342,380,378,418),fill=(7,14,19,255),outline=ac,width=3)
    elif mood=='border':
        poly=[(145,125),(365,91),(510,188),(466,329),(558,418),(382,529),(216,492),(119,330)]
        d.polygon(poly,fill=(17,29,36,245),outline=cream)
        d.line(poly+[poly[0]],fill=cream,width=3)
        routes=[[(145,125),(267,260),(466,188)],[(267,260),(369,345),(466,188)],[(267,260),(216,492)],[(267,260),(119,330)],[(267,260),(466,188),(558,418)],[(369,345),(382,529)]]
        for p in routes: roundline(d,[(x+int(math.sin(t)*4),y) for x,y in p],ac,3)
        d.ellipse((254,247,280,273),fill=ac);d.ellipse((357,333,379,355),fill=(240,230,209,230))
    elif mood=='mirror':
        p=[(330,75),(506,242),(480,448),(303,551),(190,356),(218,147)]
        d.polygon(p,fill=(22,37,44,250),outline=cream)
        shards=[[(330,75),(376,288),(218,356)],[(376,288),(480,242)],[(376,288),(380,550)],[(376,288),(506,420)],[(376,288),(300,140)]]
        for q in shards: roundline(d,q,ac,3)
        d.polygon([(310,248),(350,212),(399,270),(355,326)],fill=(236,228,210,37),outline=(240,230,209,170))
    elif mood=='book':
        d.polygon([(74,212),(208,186),(319,238),(319,521),(201,474),(74,501)],fill=(211,196,166,240),outline=(244,232,207,255))
        d.polygon([(566,212),(432,186),(319,238),(319,521),(439,474),(566,501)],fill=(184,168,139,245),outline=(244,232,207,255))
        d.line((319,239,319,522),fill=(95,78,57,255),width=6)
        for y in [285,328,371]:
            d.line((112,y,274,y+14),fill=(94,79,60,90),width=4);d.line((528,y,364,y+14),fill=(94,79,60,90),width=4)
        d.polygon([(370,133),(443,91),(467,163),(391,194)],fill=ac)
    elif mood=='thread':
        d.ellipse((99,115,235,251),fill=(209,196,166,235))
        d.ellipse((403,389,545,531),fill=(*accent,55),outline=ac,width=3)
        points=[]
        for j in range(101):
            u=j/100; x=166+u*309; y=185+200*u+92*math.sin(u*math.pi*3+t*.6)
            points.append((int(x),int(y)))
        roundline(d,points,ac,9);roundline(d,[(x,y-4) for x,y in points],(247,235,215,180),2)
    elif mood=='scarf':
        d.arc((80,115,560,575),190,520,fill=ac,width=54)
        d.line([(116,301),(86,282)],fill=(246,231,206,255),width=4)
        d.line([(415,145),(446,125)],fill=(246,231,206,255),width=4)
        d.ellipse((219,223,421,425),fill=(12,20,26,245),outline=cream,width=3)
        d.ellipse((298,258,342,302),fill=(5,10,14,255),outline=cream,width=2)
        d.polygon([(260,393),(270,325),(320,298),(369,325),(381,393)],fill=(5,10,14,255),outline=cream)
    elif mood=='ash':
        d.polygon([(168,547),(256,367),(302,223),(348,367),(459,547)],fill=(15,24,30,255),outline=cream)
        d.line([(256,367),(302,223),(348,367),(459,547)],fill=ac,width=3)
        d.ellipse((282,160,322,200),fill=(5,10,15,255),outline=ac,width=3)
        d.line((150,572,499,572),fill=(217,208,186,100),width=2)
        for x,y in [(154,227),(502,258),(483,140),(175,399),(445,106)]: d.ellipse((x,y,x+6,y+6),fill=ac)
    # A light halftone/riser on the edge gives the illustration a printed cutout feel.
    for y in range(86,570,18): d.line((540,y,550,y),fill=(236,227,210,38),width=2)
    return im

def fit_text(draw, text, font, maxwidth):
    # the designed line breaks are kept; shrink only if a line would overflow
    size=font.size
    while size>36:
        f=ImageFont.truetype(font.path,size)
        if max(draw.textbbox((0,0),line,font=f)[2] for line in text.split('\n'))<=maxwidth: return f
        size-=2
    return font

def render_scene(index, frame):
    row=S[index]; start,end,chapter,label,title,subtitle,mood,accent_name=row
    acc=ACCENTS[accent_name]; local=max(0,min(1,(frame/FPS-start)/(end-start)))
    t=frame/FPS
    image=BG.copy(); d=ImageDraw.Draw(image,'RGBA')
    # Orbital print disc and the abstract paper-cut illustration
    disc=Image.new('RGBA',(720,720),(0,0,0,0));dd=ImageDraw.Draw(disc)
    for r in range(305,35,-6):
        a=int(28*(1-r/305));dd.ellipse((360-r,360-r,360+r,360+r),fill=(*acc,a))
    image.alpha_composite(disc,(1090,82))
    art=art_panel(mood,acc,local,t)
    image.alpha_composite(art,(1130+int(math.sin(local*math.pi)*9),130+int(math.sin(t)*5)))
    d=ImageDraw.Draw(image,'RGBA')
    # Header, title and hierarchy
    d.rectangle((112,91,156,94),fill=acc)
    d.text((178,77),'ATTACK ON TITAN',font=FONT_META,fill=(219,203,169,255),spacing=2)
    d.text((401,77),'/',font=FONT_META,fill=(101,112,116,255))
    d.text((430,77),'FAN THEORY',font=FONT_META,fill=(197,187,166,255))
    d.text((1668,77),f'0{chapter}',font=FONT_LABEL,fill=CREAM)
    d.text((1721,77),'— 04',font=FONT_LABEL,fill=acc)
    d.text((120,237),label,font=FONT_LABEL,fill=acc,stroke_width=0)
    titlefont=fit_text(d,title,FONT_HEAD_LARGE if index==0 else FONT_HEAD,730)
    y=294+int(20*(1-local))
    d.multiline_text((116,y),title,font=titlefont,fill=CREAM,spacing=13,stroke_width=1,stroke_fill=(7,12,16,140))
    d.rectangle((120, y+len(title.split('\n'))*(titlefont.size+13)+15, 298, y+len(title.split('\n'))*(titlefont.size+13)+18),fill=acc)
    d.text((120,y+len(title.split('\n'))*(titlefont.size+13)+38),subtitle,font=FONT_LABEL,fill=MUTED)
    # Print border and footer
    d.line((112,914,1808,914),fill=(221,212,190,55),width=1)
    d.text((112,948),'AN ORIGINAL VISUAL ESSAY',font=FONT_FOOT,fill=(126,137,140,255))
    d.text((460,948),'•',font=FONT_FOOT,fill=acc)
    d.text((486,948),'FULL-SERIES SPOILERS',font=FONT_FOOT,fill=(126,137,140,255))
    d.text((1710,946),f'{index+1:02d} / 17',font=FONT_FOOT,fill=(126,137,140,255))
    return image

# Fixed subtitle timing is weighted by spoken word count per generated narration segment.
def caption_at(sec):
    for a,b,text in CUES:
        if a<=sec<b: return text
    return ''

def render_frame(frame):
    sec=frame/FPS
    i=0
    for j,row in enumerate(S):
        if sec>=row[0]: i=j
        else: break
    current=render_scene(i,frame)
    if i==0 and frame<18:
        overlay=Image.new('RGBA',(WIDTH,HEIGHT),(7,12,16,0)); overlay.putalpha(int(255*frame/18))
        current=Image.alpha_composite(overlay,current)
    elif i>0 and frame-int(S[i][0]*FPS)<18:
        local=max(0,min(1,(frame-int(S[i][0]*FPS))/18))
        prev=render_scene(i-1,frame)
        current=Image.blend(prev,current,local)
    # Transcription-style timed captions: short, readable phrases with a dark backing plate.
    phrase=caption_at(sec)
    if phrase:
        d=ImageDraw.Draw(current,'RGBA')
        bb=d.textbbox((0,0),phrase,font=FONT_CAP); tw=bb[2]-bb[0]
        if tw>1500:
            words=phrase.split(); lines=[];line=''
            for word in words:
                trial=(line+' '+word).strip()
                if d.textbbox((0,0),trial,font=FONT_CAP)[2]>1450 and line: lines.append(line);line=word
                else:line=trial
            if line:lines.append(line)
            phrase='\n'.join(lines)
            bb=d.multiline_textbbox((0,0),phrase,font=FONT_CAP,spacing=6);tw=bb[2]-bb[0]
        else: bb=d.textbbox((0,0),phrase,font=FONT_CAP)
        left=(WIDTH-(bb[2]-bb[0]))//2-30; top=822
        d.rounded_rectangle((left,top,left+(bb[2]-bb[0])+60,top+(bb[3]-bb[1])+28),radius=3,fill=(5,9,12,221))
        d.rectangle((left,top,left+4,top+(bb[3]-bb[1])+28),fill=(226,81,60,255))
        d.multiline_text((left+30,top+10),phrase,font=FONT_CAP,fill=(246,238,220,255),spacing=6,align='center')
    return current.convert('RGB').tobytes()

import imageio_ffmpeg
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
audio=[PUBLIC/'audio'/f'audio-0{i}.wav' for i in range(1,5)]
ambient=PUBLIC/'audio'/'ambient.wav'
cmd=[ffmpeg,'-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','rgb24','-s:v',f'{WIDTH}x{HEIGHT}','-r',str(FPS),'-i','pipe:0']
for p in audio+[ambient]: cmd += ['-i',str(p)]
filtergraph="[1:a][2:a][3:a][4:a]concat=n=4:v=0:a=1[narr];[narr]pan=stereo|c0=c0|c1=c0[voice];[voice][5:a]amix=inputs=2:duration=first:weights='1 0.16':normalize=0[mix]"
cmd += ['-filter_complex',filtergraph,'-map','0:v:0','-map','[mix]','-frames:v','7099','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','-shortest',str(DEST)]
print('Starting software render: 7099 frames, 1920x1080, 30 fps; H.264 CRF 17.',flush=True)
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,bufsize=WIDTH*HEIGHT*3*2)
t0=time.time()
try:
    for frame in range(7099):
        proc.stdin.write(render_frame(frame))
        if frame%300==0:
            print(f'Frame {frame}/7099 ({frame/30:.1f}s), elapsed {time.time()-t0:.0f}s',flush=True)
    proc.stdin.close()
    code=proc.wait()
except BrokenPipeError:
    proc.stdin.close();code=proc.wait()
if code: raise SystemExit(f'ffmpeg exited with code {code}')
print(f'Finished {DEST} ({DEST.stat().st_size/1e6:.1f} MB) in {time.time()-t0:.1f}s',flush=True)
