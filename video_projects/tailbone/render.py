#!/usr/bin/env python3
"""Deterministic, chunkable stylized 3D explainer renderer for the tailbone video.

Only NumPy, Pillow, and imageio-ffmpeg are required. Every frame is generated
from its absolute frame number, so independently rendered chunks stitch cleanly.
"""
from __future__ import annotations
import argparse
import math
import os
import random
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
TOOLKIT = REPO / "ANIME NEPALI video_toolkit"
W, H, FPS = 1920, 1080, 30
AUDIO = ROOT / "assets" / "tailbone_narration.mp3"
BGM = TOOLKIT / "assets" / "bgm" / "dark_suspense_122bpm.wav"
FONT_BOLD = TOOLKIT / "assets" / "fonts" / "Montserrat-Bold.ttf"
FONT_HEAVY = TOOLKIT / "assets" / "fonts" / "Montserrat-Black.ttf"


def v3(x, y, z):
    return np.array((x, y, z), dtype=np.float32)


@dataclass
class Mesh:
    vertices: np.ndarray
    faces: np.ndarray
    color: tuple[int, int, int]
    glow: bool = False


def mesh_sphere(center, radii, color, lat=6, lon=9, glow=False):
    cx, cy, cz = center
    rx, ry, rz = radii
    verts = []
    for i in range(lat + 1):
        phi = math.pi * i / lat
        for j in range(lon):
            theta = 2 * math.pi * j / lon
            verts.append((cx + rx * math.sin(phi) * math.cos(theta),
                          cy + ry * math.cos(phi),
                          cz + rz * math.sin(phi) * math.sin(theta)))
    faces = []
    for i in range(lat):
        for j in range(lon):
            a = i * lon + j
            b = i * lon + (j + 1) % lon
            c = (i + 1) * lon + (j + 1) % lon
            d = (i + 1) * lon + j
            faces.extend(((a, b, c), (a, c, d)))
    return Mesh(np.asarray(verts, dtype=np.float32), np.asarray(faces, dtype=np.int32), color, glow)


def mesh_tube(points, radius, color, sides=7, glow=False):
    pts = [np.asarray(p, dtype=np.float32) for p in points]
    verts = []
    for k, p in enumerate(pts):
        tangent = (pts[min(k + 1, len(pts) - 1)] - pts[max(0, k - 1)])
        tangent /= max(float(np.linalg.norm(tangent)), 1e-6)
        helper = v3(0, 0, 1) if abs(float(tangent[2])) < .92 else v3(0, 1, 0)
        u = np.cross(tangent, helper)
        u /= max(float(np.linalg.norm(u)), 1e-6)
        w = np.cross(tangent, u)
        for j in range(sides):
            a = 2 * math.pi * j / sides
            q = p + radius * (math.cos(a) * u + math.sin(a) * w)
            verts.append(q)
    faces = []
    for k in range(len(pts) - 1):
        for j in range(sides):
            a = k * sides + j
            b = k * sides + (j + 1) % sides
            c = (k + 1) * sides + (j + 1) % sides
            d = (k + 1) * sides + j
            faces.extend(((a, b, c), (a, c, d)))
    return Mesh(np.asarray(verts, dtype=np.float32), np.asarray(faces, dtype=np.int32), color, glow)


def mesh_box(center, size, color):
    x, y, z = center
    sx, sy, sz = (n / 2 for n in size)
    verts = [(x + a * sx, y + b * sy, z + c * sz)
             for a, b, c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                             (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    faces = [(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),
             (3,2,6),(3,6,7),(1,5,6),(1,6,2),(0,3,7),(0,7,4)]
    return Mesh(np.asarray(verts, dtype=np.float32), np.asarray(faces, dtype=np.int32), color)


def add_rod(meshes, a, b, radius, color):
    a, b = np.asarray(a, dtype=np.float32), np.asarray(b, dtype=np.float32)
    n = max(3, int(np.linalg.norm(b - a) * 4))
    pts = [a + (b - a) * (i / (n - 1)) for i in range(n)]
    meshes.append(mesh_tube(pts, radius, color, sides=6))


BONE = (221, 203, 166)
BONE_LIT = (255, 231, 185)
FUR = (90, 69, 54)
FUR_LIGHT = (142, 105, 76)
GOLD = (255, 185, 75)
TEAL = (69, 211, 219)


def make_primate():
    m = []
    # Torso, head, muzzle, and joints: stylized but fully modeled in 3D.
    m += [mesh_sphere((0, .25, 0), (.47, .70, .36), FUR, 7, 10)]
    m += [mesh_sphere((0, .91, .03), (.40, .43, .34), FUR_LIGHT, 7, 10)]
    m += [mesh_sphere((0, .73, .31), (.26, .19, .16), (183, 145, 109), 6, 9)]
    for side in (-1, 1):
        m += [mesh_sphere((side * .32, .96, .20), (.09, .12, .07), (199, 155, 113), 5, 8)]
        m += [mesh_sphere((side * .15, .94, .32), (.045, .045, .035), (239, 221, 174), 5, 8)]
        m += [mesh_sphere((side * .15, .94, .35), (.018, .025, .018), (27, 31, 35), 4, 7)]
        # Long arms and legs, built as connected tube geometry.
        add_rod(m, (side*.35,.55,0), (side*.60,.06,.02), .14, FUR)
        add_rod(m, (side*.60,.06,.02), (side*.90,-.30,.10), .105, FUR_LIGHT)
        m += [mesh_sphere((side*.92,-.32,.12), (.20,.09,.15), FUR_LIGHT, 5, 8)]
        add_rod(m, (side*.27,-.18,0), (side*.42,-.68,.02), .17, FUR)
        add_rod(m, (side*.42,-.68,.02), (side*.58,-1.05,.13), .11, FUR_LIGHT)
        m += [mesh_sphere((side*.63,-1.09,.18), (.23,.10,.17), FUR_LIGHT, 5, 8)]
    # Long prehensile tail sweeping behind the body.
    tail = [(-.05,-.30,-.14),(-.40,-.55,-.18),(-.78,-.72,-.23),(-1.02,-.52,-.26),(-1.04,-.17,-.22),(-.82,.02,-.18)]
    m.append(mesh_tube(tail, .075, (168, 122, 82), sides=8))
    return m


def make_upright_ancestor(tail_len=0.55, color=FUR):
    m=[]
    m.append(mesh_sphere((0,.17,0),(.42,.66,.32),color,7,10))
    m.append(mesh_sphere((0,.86,.02),(.31,.35,.28),(177,137,98),7,10))
    for side in (-1,1):
        m.append(mesh_sphere((side*.29,.90,.16),(.065,.10,.06),(198,154,116),5,8))
        m.append(mesh_sphere((side*.12,.89,.27),(.03,.03,.025),(27,31,35),4,7))
        add_rod(m,(side*.32,.45,0),(side*.48,.05,.02),.10,color)
        add_rod(m,(side*.48,.05,.02),(side*.48,-.32,.12),.075,color)
        add_rod(m,(side*.20,-.25,0),(side*.24,-.73,.02),.14,color)
        add_rod(m,(side*.24,-.73,.02),(side*.26,-1.22,.14),.09,color)
        m.append(mesh_sphere((side*.27,-1.25,.17),(.17,.08,.15),color,5,8))
    if tail_len > .03:
        m.append(mesh_tube([(0,-.15,-.16),(-tail_len*.55,-.35,-.22),(-tail_len,-.26,-.28),(-tail_len*1.12,-.02,-.24)],.045,color,7))
    return m


def make_skeleton():
    m=[]
    # Open rib cage, pelvis, vertebral column and coccyx, in warm ivory.
    # Keep the chest hollow so the 3D model reads as a skeleton, not a torso.
    m.append(mesh_tube([(0,.69,.15),(0,.43,.18),(0,.16,.17),(0,-.03,.13)],.055,BONE_LIT,8))
    m.append(mesh_tube([(-.40,.77,.01),(-.20,.86,.02),(0,.86,.02),(.20,.86,.02),(.40,.77,.01)],.045,BONE,8))
    # Floating ribs add an anatomically legible cage silhouette.
    for y, width in [(.60,.36),(.42,.43),(.22,.40),(.03,.33),(-.14,.26)]:
        m.append(mesh_tube([(-width,y,-.01),(-width*.65,y-.09,.07),(0,y-.13,.11),
                            (width*.65,y-.09,.07),(width,y,-.01)],.035,BONE_LIT,7))
    for i in range(8):
        y=.97-i*.16
        m.append(mesh_sphere((0,y,-.01),(.12,.085,.12),BONE_LIT,5,8))
    m.append(mesh_sphere((0,-.48,.04),(.48,.24,.25),BONE,7,10))
    # Iliac wings and sacrum.
    m.append(mesh_tube([(-.42,-.38,0),(-.35,-.19,.02),(-.18,-.28,.08),(0,-.43,.08),(.18,-.28,.08),(.35,-.19,.02),(.42,-.38,0)],.075,BONE_LIT,8))
    for side in (-1,1):
        add_rod(m,(side*.28,-.53,.02),(side*.35,-1.03,.02),.085,BONE)
        add_rod(m,(side*.35,-1.03,.02),(side*.38,-1.48,.05),.065,BONE_LIT)
        add_rod(m,(side*.38,-1.48,.05),(side*.38,-1.92,.08),.05,BONE)
        add_rod(m,(side*.42,.52,0),(side*.72,.02,.03),.07,BONE_LIT)
        add_rod(m,(side*.72,.02,.03),(side*.94,-.37,.05),.05,BONE)
    # Coccyx as five tapering vertebrae; independently highlighted in gold.
    for i in range(5):
        y=-.45-i*.105
        x=.012*math.sin(i*.8)
        m.append(mesh_sphere((x,y,.18),(.09-i*.012,.065-i*.006,.08-i*.008),GOLD,5,8,True))
    return m


def make_tree():
    m=[]
    bark=(90,75,59); leaf=(43,112,83); leaf2=(59,145,97)
    m.append(mesh_tube([(-2.8,-1.7,-.8),(-2.55,-.5,-.7),(-2.7,.7,-.9),(-2.45,1.9,-1.0)],.23,bark,8))
    m.append(mesh_tube([(2.7,-1.8,-1),(2.55,-.2,-.9),(2.75,1.2,-1),(2.48,2.0,-1)],.25,bark,8))
    m.append(mesh_tube([(-2.6,1.0,-.9),(-1.7,1.4,-.9),(-.8,1.55,-.8),(.2,1.4,-.8),(1.2,1.65,-.85),(2.6,1.2,-.9)],.13,bark,8))
    rng=random.Random(4)
    for _ in range(20):
        x=rng.uniform(-3,3); y=rng.uniform(1.25,2.35); z=rng.uniform(-1.35,-.5)
        c=leaf if rng.random()<.55 else leaf2
        m.append(mesh_sphere((x,y,z),(.35,.20,.24),c,4,7))
    return m

PRIMATE=make_primate()
# Place the primate forward of the right-side trunk so its balancing tail stays clear.
PRIMATE=[Mesh(mesh.vertices + np.asarray((-.55,0,.08),dtype=np.float32),mesh.faces,mesh.color,mesh.glow) for mesh in PRIMATE]
SKELETON=make_skeleton()
TREE=make_tree()
EVOLUTION=[make_upright_ancestor(1.05,(127,94,67)), make_upright_ancestor(.68,(157,124,91)),
           make_upright_ancestor(.28,(182,154,124)), make_upright_ancestor(.06,BONE)]

# Static teal/navy stage; generated once, then reused for every frame.
def make_backdrop():
    y,x=np.mgrid[0:H,0:W]
    nx=(x-W*.52)/(W*.75); ny=(y-H*.42)/(H*.84)
    d=np.sqrt(nx*nx+ny*ny)
    glow=np.clip(1-d,0,1)**2
    yy=np.clip((y/H),0,1)
    arr=np.empty((H,W,3),dtype=np.uint8)
    arr[:,:,0]=(5+10*glow+2*yy).astype(np.uint8)
    arr[:,:,1]=(12+28*glow+5*yy).astype(np.uint8)
    arr[:,:,2]=(24+47*glow+10*yy).astype(np.uint8)
    image=Image.fromarray(arr,"RGB")
    d=ImageDraw.Draw(image,"RGBA")
    # Subtle scientific grid and distant star field.
    for xx in range(0,W,120): d.line((xx,0,xx,H),fill=(89,184,202,12),width=1)
    for yy in range(0,H,120): d.line((0,yy,W,yy),fill=(89,184,202,12),width=1)
    rng=random.Random(126)
    for _ in range(180):
        sx=rng.randrange(W); sy=rng.randrange(H)
        r=rng.choice((1,1,1,2))
        d.ellipse((sx-r,sy-r,sx+r,sy+r),fill=(166,223,225,rng.randint(25,90)))
    return image

BACKDROP=make_backdrop()
FONT_TITLE=ImageFont.truetype(str(FONT_HEAVY),60)
FONT_LABEL=ImageFont.truetype(str(FONT_BOLD),25)
FONT_CAP=ImageFont.truetype(str(FONT_HEAVY),49)
FONT_SMALL=ImageFont.truetype(str(FONT_BOLD),20)


def rotate(v, t, variant=0):
    # Gentle object turntable motion around vertical and horizontal axes.
    ay=.32*math.sin(t*.23+variant)+.12*t
    ax=.08*math.sin(t*.31+variant*.7)
    cy,sy=math.cos(ay),math.sin(ay)
    cx,sx=math.cos(ax),math.sin(ax)
    x,y,z=v
    x,z=cy*x+sy*z, -sy*x+cy*z
    y,z=cx*y-sx*z, sx*y+cx*z
    return x,y,z


def project(p, center=(0,0), scale=1.0):
    x,y,z=p
    cam=7.6
    depth=max(2.0,cam-z)
    f=1050*scale
    sx=W*.5+center[0]+f*x/depth
    sy=H*.51+center[1]-f*(y-.08)/depth
    return (int(sx),int(sy)),depth


def render_meshes(canvas, meshes, time, center=(0,0), scale=1, variant=0, bright_gold=False):
    draw=ImageDraw.Draw(canvas,"RGBA")
    light=np.array([-.42,.70,1.0],dtype=np.float32); light/=np.linalg.norm(light)
    prepared=[]
    for mesh in meshes:
        vv=np.asarray([rotate(v,time,variant) for v in mesh.vertices],dtype=np.float32)
        projected=[]
        depths=[]
        for p in vv:
            q,d=project(p,center,scale); projected.append(q); depths.append(d)
        for face in mesh.faces:
            pts=vv[face]
            normal=np.cross(pts[1]-pts[0],pts[2]-pts[0])
            nn=float(np.linalg.norm(normal))
            if nn<1e-7: continue
            normal/=nn
            # Cull back-facing faces; meshes are deliberately closed or one-sided.
            if normal[2] < -0.18: continue
            intensity=.40+.60*max(0,float(np.dot(normal,light)))
            avgz=float(np.mean([depths[int(i)] for i in face]))
            base=mesh.color
            shade=1.0 if mesh.glow else intensity
            col=tuple(max(0,min(255,int(c*shade))) for c in base)
            prepared.append((avgz,[projected[int(i)] for i in face],col,mesh.glow))
    prepared.sort(key=lambda x:x[0],reverse=True)
    for _,poly,col,glow in prepared:
        if any(x < -1000 or x > W+1000 or y < -1000 or y > H+1000 for x,y in poly): continue
        draw.polygon(poly,fill=col+(255,))
        if glow:
            draw.line(poly+[poly[0]],fill=(255,215,120,220),width=3,joint="curve")


def draw_callout(im, text, point, side=1):
    d=ImageDraw.Draw(im,"RGBA")
    x,y=point
    end=(x+side*250,y-85)
    d.line((x,y,end[0],end[1]),fill=(255,196,93,230),width=3)
    d.ellipse((x-7,y-7,x+7,y+7),fill=(255,218,149,255))
    d.text((end[0]+(10 if side>0 else -250),end[1]-38),text,font=FONT_SMALL,fill=(255,226,176,255),stroke_width=1,stroke_fill=(7,13,25,200))


def subtitle_cues(script, duration):
    words=script.split()
    groups=[]; current=[]
    dangling={'and','but','of','the','a','our','your','their','at','to','in','on','with','that','called','while'}
    for word in words:
        current.append(word)
        if word.endswith(('.', '!', '?')):
            groups.append(current); current=[]
        elif len(current)>=6 and word.rstrip(',;:').lower() not in dangling:
            groups.append(current); current=[]
    if current: groups.append(current)
    if len(groups)>1 and len(groups[-1])==1 and len(groups[-2])<8:
        groups[-2].extend(groups.pop())
    weights=[]
    for group in groups:
        weight=sum(1.0+max(0,len(w.strip('.,!?;:'))-5)*.035 for w in group)
        last=group[-1]
        if last.endswith(','): weight+=.20
        if last.endswith(('.', '!', '?')): weight+=.48
        weights.append(weight)
    total=sum(weights)
    start=.18
    end=duration-.16
    usable=end-start
    cues=[]
    cursor=start
    for group,weight in zip(groups,weights):
        nxt=cursor+usable*weight/total
        cues.append((cursor,nxt,' '.join(group)))
        cursor=nxt
    return cues

SCRIPT=(ROOT/"script.txt").read_text(encoding="utf-8").strip()
# Duration is passed from the measured narration, not rounded to a nominal clip.
DURATION=38.92
CUES=subtitle_cues(SCRIPT,DURATION)


def scene_for(t):
    if t < 4.0: return "OPENING"
    if t < 12.1: return "TREE CLIMBERS"
    if t < 20.3: return "A SLOW CHANGE"
    if t < 29.3: return "THE TAIL SHRINKS"
    if t < 38.92: return "YOUR TAILBONE"
    return "EVOLUTION"


def choose_meshes(t):
    if t < 4.0:
        return SKELETON, (0,20), 1.0, 0
    if t < 12.1:
        return TREE+PRIMATE, (70,30), .83, 1
    if t < 20.3:
        # A moving sequence of upright figures with progressively shorter tails.
        selected=[]
        centers=[-650,-230,190,610]
        for i,obj in enumerate(EVOLUTION):
            selected.extend((obj,centers[i],i))
        return selected, (0,80), .48, 2
    if t < 29.3:
        # Bring the anatomy into view while the last visible tail fades down.
        return SKELETON, (0,5), 1.06, 3
    return SKELETON, (0,0), 1.28, 4


def frame_at(frame_no):
    t=frame_no/FPS
    im=BACKDROP.copy()
    # Soft vignette-like sci-fi rings, slowly moving to create depth.
    d=ImageDraw.Draw(im,"RGBA")
    cx,cy=W//2,H//2+25
    drift=int(10*math.sin(t*.28))
    for r,alpha in ((240,22),(370,17),(505,12)):
        d.ellipse((cx-r+drift,cy-r,cx+r+drift,cy+r),outline=(66,205,218,alpha),width=2)
    # Section-specific 3D sets.
    scene=scene_for(t)
    model,offset,scale,variant=choose_meshes(t)
    if scene=="OPENING":
        render_meshes(im,model,t,offset,scale,variant)
        d=ImageDraw.Draw(im,"RGBA")
        d.text((104,112),"EVOLUTION / HUMAN ANATOMY",font=FONT_LABEL,fill=(90,224,226,245))
        d.text((98,160),"THE TAIL",font=FONT_TITLE,fill=(245,246,238,255),stroke_width=2,stroke_fill=(7,15,26,255))
        d.text((100,228),"WE NEVER QUITE LOST",font=FONT_LABEL,fill=(255,190,91,255))
    elif scene=="TREE CLIMBERS":
        # Trees sit farther from the camera; a soft amber stage light warms the scene.
        render_meshes(im,model,t,offset,scale,variant)
        d=ImageDraw.Draw(im,"RGBA")
        d.text((110,122),"MILLIONS OF YEARS AGO",font=FONT_LABEL,fill=(111,225,217,255))
        d.line((155,830,1765,830),fill=(154,180,145,35),width=2)
    elif scene=="A SLOW CHANGE":
        d=ImageDraw.Draw(im,"RGBA")
        d.text((125,122),"EVOLUTION IS A PROCESS",font=FONT_LABEL,fill=(111,225,217,255))
        # Render four separated figures one after the other, each with a shorter tail.
        centers=[-650,-230,190,610]
        for i,obj in enumerate(EVOLUTION):
            local_t=t*.42+i*.11
            render_meshes(im,obj,local_t,(centers[i],85),.60,variant+i)
            bx=W//2+centers[i]
            d.text((bx-30,760),str(i+1),font=FONT_SMALL,fill=(130,215,218,220))
        d.line((470,814,1450,814),fill=(93,206,216,95),width=3)
        pos=470+int((t-12.1)/8.2*980)
        d.ellipse((pos-8,806,pos+8,822),fill=(255,190,91,245))
    elif scene=="THE TAIL SHRINKS":
        render_meshes(im,model,t,offset,scale,variant)
        d=ImageDraw.Draw(im,"RGBA")
        d.text((125,122),"A TRACE OF OUR ANCIENT PAST",font=FONT_LABEL,fill=(111,225,217,255))
        # A few illuminated vertebrae guide the viewer toward the coccyx.
        for i in range(6):
            y=390+i*42
            d.ellipse((W//2-10,y-10,W//2+10,y+10),outline=(255,190,91,65+i*15),width=2)
    else:
        render_meshes(im,model,t,offset,scale,variant)
        d=ImageDraw.Draw(im,"RGBA")
        d.text((120,108),"HUMAN SPINE · COCCYX",font=FONT_LABEL,fill=(111,225,217,255))
        # Callout line points to the highlighted coccyx at the pelvic base.
        pulse=.5+.5*math.sin(t*4.2)
        glow_r=int(27+9*pulse)
        d.ellipse((W//2-glow_r,720-glow_r,W//2+glow_r,720+glow_r),outline=(255,191,91,95+int(100*pulse)),width=4)
        d.ellipse((W//2-5,715,W//2+5,725),fill=(255,226,167,255))
        draw_callout(im,"COCCYX / TAILBONE",(W//2+20,720),1)
        d.text((120,780),"A SMALL ANATOMICAL ECHO",font=FONT_SMALL,fill=(171,208,212,225))
    # Small persistent progress indicator.
    d=ImageDraw.Draw(im,"RGBA")
    d.rectangle((0,H-6,W,H),fill=(255,255,255,24))
    d.rectangle((0,H-6,int(W*min(1,t/DURATION)),H),fill=(86,218,221,210))
    # Phrase-level open captions, burned in for accessibility and platform playback.
    for a,b,text in CUES:
        if a <= t < b:
            bb=d.multiline_textbbox((0,0),text,font=FONT_CAP,stroke_width=3,spacing=6,align="center")
            tw,th=bb[2]-bb[0],bb[3]-bb[1]
            x=(W-tw)//2; y=H-190-th//2
            # Dark translucent plate keeps every phrase readable over the CGI.
            d.rounded_rectangle((x-32,y-18,x+tw+32,y+th+18),radius=17,fill=(4,10,18,186),outline=(92,188,199,105),width=2)
            d.multiline_text((x,y),text,font=FONT_CAP,fill=(255,247,221,255),stroke_width=3,stroke_fill=(1,6,14,255),spacing=6,align="center")
            break
    return im


def render_chunk(start, end, out, crf=18, preset="veryfast", width=W, height=H):
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    cmd=[ffmpeg,"-hide_banner","-loglevel","error","-y",
         "-f","rawvideo","-vcodec","rawvideo","-pix_fmt","rgb24",
         "-s",f"{width}x{height}","-r",str(FPS),"-i","pipe:0","-an",
         "-c:v","libx264","-preset",preset,"-crf",str(crf),"-pix_fmt","yuv420p",
         "-movflags","+faststart",str(out)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for f in range(start,end):
            im=frame_at(f)
            if (width,height)!=(W,H): im=im.resize((width,height),Image.Resampling.LANCZOS)
            proc.stdin.write(im.convert("RGB").tobytes())
            if f%30==0: print(f"frame {f}/{end}",flush=True)
        proc.stdin.close()
        code=proc.wait()
        if code: raise RuntimeError(f"ffmpeg exited {code}")
    except BaseException:
        if proc.poll() is None: proc.kill()
        raise
    print(f"Wrote {out}",flush=True)


def srt_timestamp(seconds):
    ms=round(seconds*1000)
    hh,ms=divmod(ms,3600000); mm,ms=divmod(ms,60000); ss,ms=divmod(ms,1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def write_srt(path):
    lines=[]
    for i,(start,end,text) in enumerate(CUES,1):
        lines.extend((str(i),f"{srt_timestamp(start)} --> {srt_timestamp(end)}",text,""))
    Path(path).write_text("\n".join(lines),encoding="utf-8")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--start-frame",type=int,default=0)
    p.add_argument("--end-frame",type=int,default=round(DURATION*FPS))
    p.add_argument("--out",default="chunk.mp4")
    p.add_argument("--crf",type=int,default=18)
    p.add_argument("--preset",default="veryfast")
    p.add_argument("--draft",action="store_true")
    p.add_argument("--write-srt",metavar="PATH",help="write the matching phrase-level subtitle file")
    args=p.parse_args()
    if args.write_srt:
        write_srt(args.write_srt)
        print(f"Wrote {args.write_srt}")
        return
    total=math.ceil(DURATION*FPS)
    if not (0 <= args.start_frame < args.end_frame <= total):
        p.error(f"frame range must satisfy 0 <= start < end <= {total}")
    render_chunk(args.start_frame,args.end_frame,args.out,args.crf,args.preset,
                 960 if args.draft else W,540 if args.draft else H)

if __name__=="__main__": main()
