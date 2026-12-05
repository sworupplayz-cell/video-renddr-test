import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
} from 'remotion';
import { BEATS, Beat, DURATION_FRAMES, FPS } from './timeline';

interface Props {
  withAudio?: boolean;
}

type Side = 'left' | 'right';
type ImageKind = 'photo' | 'page';
type CopyPlacement = 'left' | 'right' | 'center' | 'top-center';
type ClipPlacement = 'full' | 'left' | 'right' | 'center';

interface ImageLayer {
  file: string;
  kind: ImageKind;
  side: Side;
  focus?: string;
}

interface ScenePlan {
  background: string;
  focus?: string;
  clip?: string;
  clipFrames?: number;
  clipPlacement?: ClipPlacement;
  photo?: ImageLayer;
  secondPhoto?: ImageLayer;
  cutout?: Side;
  copyPlacement?: CopyPlacement;
  copyWidth?: number;
}

const ASSET = {
  ocean: 'assets/clips/ocean-broll.mp4',
  clothClip: 'assets/clips/under-the-cloth.mp4',
  marcoClip: 'assets/clips/marco-reveal.mp4',
  teachClip: 'assets/clips/teach-marineford.mp4',
  cutout: 'assets/images/blackbeard-cutout.png',
  quake: 'assets/images/marineford-quake.jpg',
  twoPowers: 'assets/images/two-powers.jpg',
  darkness: 'assets/images/darkness-fruit.jpg',
  flag: 'assets/images/three-skulls-flag.webp',
  jaya: 'assets/images/jaya-page.png',
  cerberus: 'assets/images/cerberus-sword.jpg',
  marco: 'assets/images/marco-page.png',
  davy: 'assets/images/davy-lineage.png',
  saturn: 'assets/images/saturn-lineage.png',
  buccaneers: 'assets/images/davy-buccaneers.jpg',
  teach: 'assets/images/teach-closeup.jpg',
  clothStill: 'assets/images/under-cloth-still.jpg',
} as const;

const CINEMATIC_ACCENT = '#d8b576';

const PLANS: Record<string, ScenePlan> = {
  'two-powers': {
    background: ASSET.teach,
    clip: ASSET.ocean,
    clipFrames: 345,
    clipPlacement: 'full',
    cutout: 'right',
    copyPlacement: 'left',
    copyWidth: 850,
  },
  'the-rule': {
    background: ASSET.quake,
    focus: '58% 50%',
    photo: { file: ASSET.twoPowers, kind: 'photo', side: 'right', focus: '50% 50%' },
    cutout: 'left',
    copyPlacement: 'left',
    copyWidth: 760,
  },
  'the-cloth': {
    background: ASSET.clothStill,
    focus: 'center',
    clip: ASSET.clothClip,
    clipFrames: 184,
    clipPlacement: 'full',
    copyPlacement: 'left',
    copyWidth: 790,
  },
  'two-fruits': {
    background: ASSET.darkness,
    focus: '46% 45%',
    photo: { file: ASSET.quake, kind: 'photo', side: 'right', focus: '52% 48%' },
    copyPlacement: 'left',
    copyWidth: 750,
  },
  'three-skulls': {
    background: ASSET.teach,
    focus: 'center',
    photo: { file: ASSET.flag, kind: 'photo', side: 'right', focus: 'center' },
    copyPlacement: 'left',
    copyWidth: 780,
  },
  jaya: {
    background: ASSET.teach,
    photo: { file: ASSET.jaya, kind: 'page', side: 'right' },
    copyPlacement: 'left',
    copyWidth: 780,
  },
  'cerberus-counter': {
    background: ASSET.cerberus,
    focus: '46% 44%',
    photo: { file: ASSET.flag, kind: 'photo', side: 'right', focus: 'center' },
    copyPlacement: 'left',
    copyWidth: 785,
  },
  turn: {
    background: ASSET.teach,
    clip: ASSET.teachClip,
    clipFrames: 78,
    clipPlacement: 'full',
    copyPlacement: 'left',
    copyWidth: 780,
  },
  marco: {
    background: ASSET.teach,
    focus: '48% 47%',
    clip: ASSET.marcoClip,
    clipFrames: 153,
    clipPlacement: 'full',
    photo: { file: ASSET.marco, kind: 'page', side: 'right' },
    copyPlacement: 'left',
    copyWidth: 760,
  },
  'davy-lineage': {
    background: ASSET.teach,
    photo: { file: ASSET.saturn, kind: 'page', side: 'left' },
    secondPhoto: { file: ASSET.davy, kind: 'page', side: 'right' },
    copyPlacement: 'top-center',
    copyWidth: 1120,
  },
  'buccaneer-caveat': {
    background: ASSET.teach,
    focus: 'center',
    photo: { file: ASSET.buccaneers, kind: 'page', side: 'right' },
    copyPlacement: 'left',
    copyWidth: 760,
  },
  theory: {
    background: ASSET.quake,
    focus: '58% 50%',
    photo: { file: ASSET.davy, kind: 'page', side: 'left' },
    cutout: 'right',
    copyPlacement: 'center',
    copyWidth: 1150,
  },
  lock: {
    background: ASSET.darkness,
    focus: '51% 48%',
    photo: { file: ASSET.marco, kind: 'page', side: 'left' },
    cutout: 'right',
    copyPlacement: 'center',
    copyWidth: 1120,
  },
  absorb: {
    background: ASSET.darkness,
    focus: '44% 48%',
    photo: { file: ASSET.quake, kind: 'photo', side: 'right', focus: '55% 50%' },
    copyPlacement: 'left',
    copyWidth: 760,
  },
  limits: {
    background: ASSET.clothStill,
    clip: ASSET.clothClip,
    clipFrames: 120,
    clipPlacement: 'full',
    copyPlacement: 'right',
    copyWidth: 720,
  },
  'not-three': {
    background: ASSET.flag,
    focus: '51% 50%',
    cutout: 'right',
    copyPlacement: 'left',
    copyWidth: 800,
  },
  flag: {
    background: ASSET.flag,
    focus: 'center',
    clip: ASSET.teachClip,
    clipFrames: 78,
    clipPlacement: 'full',
    copyPlacement: 'left',
    copyWidth: 810,
  },
  'best-fit': {
    background: ASSET.teach,
    photo: { file: ASSET.saturn, kind: 'page', side: 'left' },
    secondPhoto: { file: ASSET.davy, kind: 'page', side: 'right' },
    copyPlacement: 'center',
    copyWidth: 1130,
  },
  question: {
    background: ASSET.teach,
    clip: ASSET.ocean,
    clipFrames: 345,
    clipPlacement: 'full',
    cutout: 'right',
    copyPlacement: 'left',
    copyWidth: 900,
  },
  'end-card': {
    background: ASSET.teach,
    clip: ASSET.ocean,
    clipFrames: 169,
    clipPlacement: 'full',
    copyPlacement: 'center',
    copyWidth: 1120,
  },
};

const clamp = { extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const };
const CROSSFADE_FRAMES = 8;

const getBeatFrames = (beat: Beat) => ({
  start: Math.round(beat.start * FPS),
  end: Math.round(beat.end * FPS),
});

const getCopyPosition = (placement: CopyPlacement): React.CSSProperties => {
  if (placement === 'right') {
    return { right: 138, top: 292, textAlign: 'left' };
  }
  if (placement === 'center') {
    return { left: 300, right: 300, top: 324, textAlign: 'center', alignItems: 'center' };
  }
  if (placement === 'top-center') {
    return { left: 300, right: 300, top: 120, textAlign: 'center', alignItems: 'center' };
  }
  return { left: 138, top: 292, textAlign: 'left' };
};

const BackgroundStill: React.FC<{ file: string; focus?: string; frame: number; duration: number; index: number }> = ({ file, focus, frame, duration, index }) => {
  const progress = Math.min(1, frame / Math.max(1, duration));
  const direction = index % 2 === 0 ? 1 : -1;
  const zoom = interpolate(progress, [0, 1], [1.05 + (index % 3) * 0.012, 1.18 + (index % 3) * 0.018], clamp);
  const panX = interpolate(progress, [0, 1], [direction * 1.8, direction * -1.8], clamp);
  const panY = interpolate(progress, [0, 1], [direction * 0.7, direction * -0.8], clamp);

  return (
    <Img
      src={staticFile(file)}
      className="scene-background-image"
      style={{
        objectPosition: focus ?? 'center',
        transform: `translate3d(${panX}%, ${panY}%, 0) scale(${zoom})`,
      }}
    />
  );
};

const EditorialImage: React.FC<{
  layer: ImageLayer;
  frame: number;
  duration: number;
  index: number;
}> = ({ layer, frame, duration, index }) => {
  const progress = Math.min(1, frame / Math.max(1, duration));
  const direction = layer.side === 'left' ? -1 : 1;
  const x = interpolate(frame, [0, 24], [direction * 28, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
  const y = interpolate(progress, [0, 1], [6, -8], clamp);
  const scale = interpolate(progress, [0, 1], [1.075, 1.015], clamp);
  const width = layer.kind === 'page' ? 'min(38vw, 700px)' : 'min(47vw, 880px)';
  const top = layer.kind === 'page' ? '6.5%' : '9%';
  const height = layer.kind === 'page' ? '87%' : '82%';
  const sideStyle = layer.side === 'left' ? { left: '5.5%' } : { right: '5.5%' };

  return (
    <div
      className={`editorial-image ${layer.kind === 'page' ? 'editorial-page' : 'editorial-photo'}`}
      style={{
        ...sideStyle,
        top,
        width,
        height,
        transform: `translate3d(${x}px, ${y}px, 0) scale(${scale})`,
        zIndex: 8 + index,
      }}
    >
      <Img src={staticFile(layer.file)} style={{ objectPosition: layer.focus ?? 'center' }} />
    </div>
  );
};

const Cutout: React.FC<{ side: Side; frame: number; duration: number }> = ({ side, frame, duration }) => {
  const progress = Math.min(1, frame / Math.max(1, duration));
  const x = interpolate(frame, [0, 24], [side === 'right' ? 118 : -118, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
  const bob = Math.sin(progress * Math.PI * 2) * 10;
  const scale = interpolate(progress, [0, 1], [0.98, 1.055], clamp);

  return (
    <Img
      src={staticFile(ASSET.cutout)}
      className={`teach-cutout teach-cutout-${side}`}
      style={{ transform: `translate3d(${x}px, ${bob}px, 0) scale(${scale})` }}
    />
  );
};

const ClipLayer: React.FC<{
  file: string;
  frames: number;
  placement: ClipPlacement;
  duration: number;
}> = ({ file, frames, placement, duration }) => {
  const renderedFrames = Math.min(frames, duration);
  const crop = placement === 'full' ? 'clip-screen' : `clip-window clip-window-${placement}`;
  const enter = interpolate(useCurrentFrame(), [0, 16], [64, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
  const tilt = interpolate(useCurrentFrame(), [0, 24], [placement === 'left' ? -1.8 : 1.8, 0], { ...clamp, easing: Easing.out(Easing.cubic) });

  return (
    <Sequence from={0} durationInFrames={renderedFrames} name="Sourced clip">
      <div className={crop} style={placement === 'full' ? undefined : { transform: `translate3d(0, ${enter}px, 0) rotate(${tilt}deg)` }}>
        <OffthreadVideo
          src={staticFile(file)}
          muted
          pauseWhenBuffering
          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
        />
      </div>
    </Sequence>
  );
};

const SceneCopy: React.FC<{
  beat: Beat;
  placement: CopyPlacement;
  width: number;
  frame: number;
  duration: number;
  isLast: boolean;
}> = ({ beat, placement, width, frame, duration, isLast }) => {
  const center = placement === 'center' || placement === 'top-center';
  const longestLine = Math.max(...beat.headline.map((line) => line.length));
  const headlineSize = longestLine >= 22 ? 50 : longestLine >= 19 ? 58 : longestLine >= 15 ? 70 : 86;
  const releaseText = !isLast && duration > FPS * 8;
  const fadeStart = releaseText ? Math.min(FPS * 5.2, duration - FPS * 1.2) : duration;
  const titleFade = releaseText
    ? interpolate(frame, [fadeStart, fadeStart + 32], [1, 0], clamp)
    : 1;
  const captionHold = releaseText ? Math.min(FPS * 3.5, duration - 30) : duration - 26;
  const captionEnd = Math.min(duration, captionHold + 26);
  const captionOpacity = interpolate(frame, [10, 28, captionHold, captionEnd], [0, 0.88, 0.88, 0], clamp);

  return (
    <div
      className={`scene-copy ${center ? 'scene-copy-centered' : ''} scene-copy-${placement}`}
      style={{
        ...getCopyPosition(placement),
        width: center ? undefined : width,
        '--accent': CINEMATIC_ACCENT,
        '--headline-size': `${headlineSize}px`,
      } as React.CSSProperties}
    >
      <div className="scene-headline">
        {beat.headline.map((line, index) => {
          const lineFrame = frame - index * 9;
          const lineOpacity = interpolate(lineFrame, [0, 20], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
          const lineY = interpolate(lineFrame, [0, 24], [30, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
          const blur = interpolate(lineFrame, [0, 18], [8, 0], clamp);
          return (
            <div
              className={index === beat.headline.length - 1 ? 'scene-headline-last' : ''}
              key={`${beat.id}-${line}`}
              style={{
                opacity: lineOpacity * titleFade,
                transform: `translate3d(0, ${lineY}px, 0) scale(${interpolate(lineFrame, [0, 24], [1.025, 1], clamp)})`,
                filter: `blur(${blur}px)`,
              }}
            >
              {line}
            </div>
          );
        })}
      </div>
      <div className="scene-caption" style={{ opacity: captionOpacity }}>{beat.caption}</div>
    </div>
  );
};

const Scene: React.FC<{ beat: Beat; index: number; isLast: boolean }> = ({ beat, index, isLast }) => {
  const frame = useCurrentFrame();
  const plan = PLANS[beat.id];
  const { start, end } = getBeatFrames(beat);
  const sceneDuration = Math.max(1, end - start);
  const renderDuration = sceneDuration + (isLast ? 0 : CROSSFADE_FRAMES);
  const fadeIn = interpolate(frame, [0, CROSSFADE_FRAMES], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const fadeOut = isLast
    ? interpolate(frame, [sceneDuration - CROSSFADE_FRAMES, sceneDuration], [1, 0], clamp)
    : interpolate(frame, [sceneDuration, sceneDuration + CROSSFADE_FRAMES], [1, 0], { ...clamp, easing: Easing.in(Easing.cubic) });
  const sceneOpacity = Math.min(fadeIn, fadeOut);
  const copyPlacement = plan.copyPlacement ?? 'left';
  const copyWidth = plan.copyWidth ?? 800;
  const photoLayers = [plan.photo, plan.secondPhoto].filter((layer): layer is ImageLayer => Boolean(layer));
  const clipFrames = plan.clipFrames ?? sceneDuration;
  const flareX = 50 + Math.sin(frame / 82 + index) * 14;

  return (
    <AbsoluteFill className="sourced-scene" style={{ opacity: sceneOpacity, '--accent': CINEMATIC_ACCENT } as React.CSSProperties}>
      <BackgroundStill file={plan.background} focus={plan.focus} frame={frame} duration={sceneDuration} index={index} />
      {plan.clip ? <ClipLayer file={plan.clip} frames={clipFrames} placement={plan.clipPlacement ?? 'right'} duration={sceneDuration} /> : null}

      {photoLayers.map((layer, photoIndex) => (
        <EditorialImage key={`${beat.id}-${layer.file}`} layer={layer} frame={frame} duration={sceneDuration} index={photoIndex} />
      ))}
      {plan.cutout ? <Cutout side={plan.cutout} frame={frame} duration={sceneDuration} /> : null}

      <div className="image-grade" />
      <div className="scene-vignette" />
      <div className="cinema-bloom" style={{ opacity: 0.64 + Math.sin(frame / 48 + index) * 0.08, '--flare-x': `${flareX}%` } as React.CSSProperties} />
      <SceneCopy beat={beat} placement={copyPlacement} width={copyWidth} frame={frame} duration={sceneDuration} isLast={isLast} />
      <div className="film-grain" />
      <div className="cinema-letterbox cinema-letterbox-top" />
      <div className="cinema-letterbox cinema-letterbox-bottom" />
    </AbsoluteFill>
  );
};

export const TheoryVideo: React.FC<Props> = ({ withAudio = false }) => (
  <AbsoluteFill className="film-root">
    {BEATS.map((beat, index) => {
      const { start, end } = getBeatFrames(beat);
      const isLast = index === BEATS.length - 1;
      const duration = end - start + (isLast ? 0 : CROSSFADE_FRAMES);
      return (
        <Sequence key={beat.id} from={start} durationInFrames={duration} name={beat.chapter}>
          <Scene beat={beat} index={index} isLast={isLast} />
        </Sequence>
      );
    })}
    {withAudio ? <Audio src={staticFile('narration.mp3')} /> : null}
  </AbsoluteFill>
);

void DURATION_FRAMES;
