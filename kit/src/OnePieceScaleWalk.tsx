import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame} from 'remotion';
import manifest from '../public/scale-walk/timeline.json';

const FPS = 30;
const VIDEO_SECONDS = 934;
const VIDEO_FRAMES = VIDEO_SECONDS * FPS;
const GROUP_SPACING = 1200;
const SOURCE_SCALE = 2.1;
const FLOOR_Y = 887;

const data = manifest as {
  sourceDuration: number;
  sampleEverySeconds: number;
  timeline: Array<{time: number; sprite: string; width: number; height: number}>;
};
const groups = data.timeline;

const tickValues = Array.from({length: 9}, (_, i) => i);
const floorTicks = Array.from({length: 33}, (_, i) => i);

const GlobalStyles: React.FC = () => (
  <style>{`
    @font-face { font-family: 'Inter'; src: url('${staticFile('fonts/Inter-Bold.ttf')}') format('truetype'); font-weight: 700; }
    @font-face { font-family: 'Inter'; src: url('${staticFile('fonts/Inter-Black.ttf')}') format('truetype'); font-weight: 900; }
    @font-face { font-family: 'Archivo'; src: url('${staticFile('fonts/ArchivoBlack-Regular.ttf')}') format('truetype'); font-weight: 900; }
    * { box-sizing: border-box; }
  `}</style>
);

const ScaleWall: React.FC = () => (
  <div style={{position: 'absolute', inset: '0 0 190px', overflow: 'hidden', perspective: 1300}}>
    <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg, #e7eef1 0%, #f5f5f1 59%, #d9e0df 100%)'}} />
    <div style={{position: 'absolute', inset: '0 -90px', opacity: 0.58, backgroundImage: 'linear-gradient(90deg, transparent 0 49.7%, rgba(79,103,110,.11) 50%, transparent 50.3%)', backgroundSize: '350px 100%'}} />
    <div style={{position: 'absolute', left: 0, right: 0, top: 108, height: 2, background: 'rgba(53,78,88,.13)', boxShadow: '0 1px rgba(255,255,255,.72)'}} />
    {tickValues.map((m) => {
      const y = FLOOR_Y - m * 126;
      return (
        <div key={m} style={{position: 'absolute', left: 0, right: 0, top: y, height: 1, background: m === 0 ? 'rgba(49,73,82,.35)' : 'rgba(49,73,82,.12)'}}>
          <div style={{position: 'absolute', left: 0, top: -4, width: 38 + (m % 2) * 22, height: 9, borderTop: '2px solid rgba(34,78,87,.42)'}} />
          <div style={{position: 'absolute', left: 52, top: -21, color: 'rgba(52,83,89,.62)', font: '700 14px Inter, sans-serif', letterSpacing: 2}}>{m === 0 ? 'BASELINE' : `${m} m`}</div>
        </div>
      );
    })}
    <div style={{position: 'absolute', inset: '0 0 auto', height: 200, background: 'radial-gradient(ellipse at 52% 0%, rgba(255,255,255,.92), transparent 72%)'}} />
  </div>
);

const Floor: React.FC<{camera: number}> = ({camera}) => (
  <div style={{position: 'absolute', left: -200, right: -200, top: FLOOR_Y, bottom: 0, transformOrigin: '50% 0%', transform: 'perspective(650px) rotateX(48deg)', background: 'linear-gradient(180deg, #d6dedc 0%, #aebcbd 100%)', overflow: 'hidden', boxShadow: '0 -10px 22px rgba(33,52,58,.14)'}}>
    <div style={{position: 'absolute', inset: 0, backgroundImage: `linear-gradient(90deg, transparent 0 98%, rgba(57,80,85,.18) 98.2% 98.7%, transparent 99%), linear-gradient(180deg, transparent 0 96%, rgba(57,80,85,.12) 96.2% 96.7%, transparent 97%)`, backgroundSize: '250px 110px', backgroundPosition: `${-(camera * 0.34) % 250}px 0`}} />
    <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 16, background: 'linear-gradient(180deg, rgba(255,255,255,.45), transparent)'}} />
  </div>
);

const BackRail: React.FC<{camera: number}> = ({camera}) => (
  <div style={{position: 'absolute', left: -40, right: -40, top: 205, height: 32, transform: `translateX(${-(camera * 0.22) % 210}px)`, background: 'linear-gradient(180deg, #d5e1df, #9eadae 46%, #eaf0ed 52%, #a8b6b5)', boxShadow: '0 9px 20px rgba(37,63,68,.12)', borderTop: '1px solid rgba(255,255,255,.9)', borderBottom: '1px solid rgba(66,91,94,.25)'}} />
);

const GroupCutout: React.FC<{index: number; camera: number}> = ({index, camera}) => {
  const group = groups[index];
  const worldX = index * GROUP_SPACING;
  const x = 960 + worldX - camera;
  const w = group.width * SOURCE_SCALE;
  const h = group.height * SOURCE_SCALE;
  const depth = interpolate(Math.abs(x - 960), [0, 1550], [1, 0.68], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const opacity = interpolate(Math.abs(x - 960), [1350, 1900], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <div style={{position: 'absolute', left: x - w / 2, top: FLOOR_Y - h, width: w, height: h, transform: `scale(${depth})`, transformOrigin: '50% 100%', opacity, filter: 'drop-shadow(0 24px 20px rgba(34,55,61,.18))', zIndex: Math.round(depth * 100)}}>
      <Img src={staticFile(group.sprite)} style={{display: 'block', width: '100%', height: '100%', objectFit: 'contain', objectPosition: 'center bottom', imageRendering: 'pixelated'}} />
      <div style={{position: 'absolute', left: '50%', bottom: -35, transform: 'translateX(-50%)', whiteSpace: 'nowrap', color: 'rgba(48,77,83,.42)', font: '700 12px Inter,sans-serif', letterSpacing: 2}}>SCALE GROUP {String(index + 1).padStart(3, '0')}</div>
    </div>
  );
};

const OpeningTitle: React.FC<{frame: number}> = ({frame}) => {
  const opacity = interpolate(frame, [0, 30, 190, 360], [1, 1, 0.94, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const y = interpolate(frame, [0, 360], [0, -42], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <div style={{position: 'absolute', left: 118, top: 74, opacity, transform: `translateY(${y}px)`, zIndex: 500, pointerEvents: 'none'}}>
      <div style={{color: '#607c81', font: '900 16px Inter,sans-serif', letterSpacing: 5, marginBottom: 12}}>A CONTINUOUS HEIGHT STUDY</div>
      <div style={{color: '#142c36', font: '900 48px Archivo, sans-serif', letterSpacing: 1, lineHeight: 1.05, textShadow: '0 1px white'}}>ONE PIECE</div>
      <div style={{color: '#577278', font: '700 18px Inter,sans-serif', letterSpacing: 3, marginTop: 9}}>400+ CHARACTERS · ONE SCALE WALK</div>
      <div style={{marginTop: 22, width: 204, height: 3, background: 'linear-gradient(90deg, #c28b42, #f1d8a2, transparent)'}} />
    </div>
  );
};

const Hud: React.FC<{frame: number; camera: number}> = ({frame, camera}) => {
  const elapsed = Math.min(VIDEO_SECONDS, frame / FPS);
  const progress = frame / VIDEO_FRAMES;
  const minutes = Math.floor(elapsed / 60).toString().padStart(2, '0');
  const seconds = Math.floor(elapsed % 60).toString().padStart(2, '0');
  return (
    <>
      <div style={{position: 'absolute', left: 118, right: 118, top: 42, height: 1, background: 'rgba(47,73,78,.2)', zIndex: 800}} />
      <div style={{position: 'absolute', left: 118, top: 56, color: '#47666d', font: '700 13px Inter,sans-serif', letterSpacing: 3, zIndex: 800}}>THE GRAND LINE · HEIGHT ARCHIVE</div>
      <div style={{position: 'absolute', right: 118, top: 54, color: '#47666d', font: '700 13px Inter,sans-serif', letterSpacing: 2, zIndex: 800}}>A SINGLE, UNBROKEN CAMERA MOVE</div>
      <div style={{position: 'absolute', left: 118, right: 118, bottom: 54, height: 2, background: 'rgba(43,71,77,.17)', zIndex: 800}} />
      <div style={{position: 'absolute', left: 118, bottom: 27, color: '#47666d', font: '700 12px Inter,sans-serif', letterSpacing: 2, zIndex: 800}}>MEASURED IN METERS · ORIGINAL CHARACTER CUTOUTS</div>
      <div style={{position: 'absolute', right: 118, bottom: 25, color: '#253f48', font: '900 15px Inter,sans-serif', letterSpacing: 2, zIndex: 800}}>{minutes}:{seconds} <span style={{color: '#8a9b9b', fontWeight: 700}}> / 15:34</span></div>
      <div style={{position: 'absolute', left: 118, right: 118, bottom: 18, height: 2, background: 'rgba(56,82,86,.12)', zIndex: 801}}>
        <div style={{width: `${progress * 100}%`, height: '100%', background: 'linear-gradient(90deg,#c18b43,#4c9e9c)'}} />
      </div>
    </>
  );
};

export const OnePieceScaleWalk: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const camera = interpolate(frame, [0, VIDEO_FRAMES], [-760, (groups.length - 1) * GROUP_SPACING], {easing: Easing.linear, extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const progressIndex = camera / GROUP_SPACING;
  const center = Math.round(progressIndex);
  const visible = Array.from({length: 9}, (_, n) => center + n - 4).filter((i) => i >= 0 && i < groups.length);
  const bob = Math.sin(frame / 96) * 2.2;
  const warmGlint = interpolate(Math.sin(t / 8), [-1, 1], [0.04, 0.12]);

  return (
    <AbsoluteFill style={{background: '#dfe7e6', overflow: 'hidden', fontFamily: 'Inter,sans-serif'}}>
      <GlobalStyles />
      <ScaleWall />
      <BackRail camera={camera} />
      <Floor camera={camera} />
      <div style={{position: 'absolute', inset: 0, background: `radial-gradient(ellipse at 51% 24%, rgba(244,205,138,${warmGlint}), transparent 53%)`, pointerEvents: 'none'}} />
      <div style={{position: 'absolute', inset: 0, perspective: '1400px', perspectiveOrigin: '50% 58%', transform: `translateY(${bob}px)`}}>
        {visible.map((i) => <GroupCutout key={i} index={i} camera={camera} />)}
      </div>
      <OpeningTitle frame={frame} />
      <Hud frame={frame} camera={camera} />
      <div style={{position: 'absolute', inset: 0, pointerEvents: 'none', boxShadow: 'inset 0 0 120px rgba(33,56,63,.11)'}} />
    </AbsoluteFill>
  );
};

export const SCALE_WALK_DURATION_FRAMES = VIDEO_FRAMES;
