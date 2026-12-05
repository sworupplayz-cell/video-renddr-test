import React from 'react';
import { AbsoluteFill, Audio, Easing, interpolate, staticFile, useCurrentFrame } from 'remotion';
import { Artwork } from './Artwork';
import { BEATS, Beat, DURATION_FRAMES, FPS } from './timeline';

interface Props { withAudio?: boolean; }

const clamp = { extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const };

const BeatLayer: React.FC<{ beat: Beat; frame: number; index: number }> = ({ beat, frame, index }) => {
  const startFrame = Math.round(beat.start * FPS);
  const endFrame = Math.round(beat.end * FPS);
  const fadeFrames = 12;
  if (frame < startFrame - fadeFrames || frame > endFrame + fadeFrames) return null;

  const duration = Math.max(1, endFrame - startFrame);
  const local = Math.max(0, Math.min(1, (frame - startFrame) / duration));
  const fadeIn = interpolate(frame, [startFrame - fadeFrames, startFrame + fadeFrames], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const fadeOut = interpolate(frame, [endFrame - fadeFrames, endFrame + fadeFrames], [1, 0], { ...clamp, easing: Easing.in(Easing.cubic) });
  const opacity = Math.min(fadeIn, fadeOut);
  const artScale = interpolate(local, [0, 1], [1.035, 1], clamp);
  const artDrift = Math.sin(local * Math.PI * 2) * 18;
  const textIn = interpolate(frame, [startFrame, startFrame + 14], [26, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
  const isHero = beat.layout === 'hero';
  const isCenter = beat.layout === 'center';

  const visualStyle: React.CSSProperties = isCenter
    ? { left: 530, top: 132, width: 860, height: 600 }
    : isHero
      ? { left: 90, top: 116, width: 1080, height: 692 }
      : { left: 78, top: 155, width: 1018, height: 682 };

  const textStyle: React.CSSProperties = isCenter
    ? { left: 320, top: 180, width: 1280, textAlign: 'center' }
    : isHero
      ? { left: 1198, top: 262, width: 610 }
      : { left: 1164, top: 242, width: 656 };

  return (
    <AbsoluteFill style={{ opacity, pointerEvents: 'none' }}>
      <div className="art-panel" style={{ ...visualStyle, transform: `translate3d(${artDrift}px, 0, 0) scale(${artScale})`, borderColor: `${beat.accent}66` }}>
        <div className="art-corner art-corner-a" style={{ borderColor: beat.accent }} />
        <div className="art-corner art-corner-b" style={{ borderColor: beat.accent }} />
        <Artwork kind={beat.visual} progress={local} accent={beat.accent} seed={beat.id} />
        <div className="art-index" style={{ color: beat.accent }}>PLATE {String(index + 1).padStart(2, '0')}</div>
        {beat.evidence ? <div className="evidence-chip" style={{ borderColor: `${beat.accent}99`, color: beat.accent }}>{beat.evidence}</div> : null}
      </div>

      <div className={`copy-panel ${isCenter ? 'copy-center' : ''}`} style={{ ...textStyle, transform: `translate3d(0, ${textIn}px, 0)` }}>
        <div className="eyebrow" style={{ color: beat.accent }}><span className="eyebrow-dot" style={{ background: beat.accent }} />{beat.eyebrow}</div>
        <div className="headline">
          {beat.headline.map((line, i) => <div className={i === beat.headline.length - 1 ? 'headline-last' : ''} key={line}>{line}</div>)}
        </div>
        <div className="copy-rule" style={{ background: beat.accent }} />
        <div className="copy-text">{beat.copy}</div>
        <div className="side-note"><span>READ THE EVIDENCE</span><span className="note-line" style={{ background: beat.accent }} /></div>
      </div>

      <div className="caption-card" style={{ borderLeftColor: beat.accent, transform: `translate3d(0, ${textIn * 0.45}px, 0)` }}>
        <span className="caption-marker" style={{ color: beat.accent }}>↳</span>
        <span>{beat.caption}</span>
      </div>
    </AbsoluteFill>
  );
};

const TransitionWipes: React.FC<{ frame: number }> = ({ frame }) => {
  const active = BEATS.slice(1).find((beat) => {
    const local = frame - Math.round(beat.start * FPS);
    return local >= 0 && local < 12;
  });
  if (!active) return null;
  const local = frame - Math.round(active.start * FPS);
  const x = interpolate(local, [0, 11], [110, -110], clamp);
  const alpha = interpolate(local, [0, 3, 8, 11], [0, 0.24, 0.12, 0], clamp);
  return <div className="wipe" style={{ background: active.accent, transform: `translateX(${x}%) skewX(-13deg)`, opacity: alpha }} />;
};

const Dust: React.FC<{ frame: number }> = ({ frame }) => (
  <svg className="dust" viewBox="0 0 1920 1080" aria-hidden="true">
    {Array.from({ length: 42 }, (_, i) => {
      const x = (i * 439 + 71) % 1920;
      const y = (i * 283 + 43) % 1080;
      const r = i % 5 === 0 ? 2 : 1.1;
      const drift = (frame * (0.12 + (i % 4) * 0.035)) % 42;
      const opacity = 0.1 + ((Math.sin(frame * 0.025 + i * 4) + 1) * 0.08);
      return <circle key={i} cx={x} cy={(y + drift) % 1080} r={r} fill={i % 7 === 0 ? '#e3b65f' : '#c9d4e0'} opacity={opacity} />;
    })}
  </svg>
);

export const TheoryVideo: React.FC<Props> = ({ withAudio = false }) => {
  const frame = useCurrentFrame();
  const seconds = frame / FPS;
  const active = BEATS.find((beat) => seconds >= beat.start && seconds < beat.end) ?? BEATS[BEATS.length - 1];
  const section = active.chapter;
  const progress = Math.min(1, frame / DURATION_FRAMES);
  const bar = interpolate(frame, [0, DURATION_FRAMES - 1], [0, 1], clamp);
  const sectionNumber = String(BEATS.findIndex((b) => b.chapter === section) + 1).padStart(2, '0');
  const clock = `${Math.floor(seconds / 60).toString().padStart(2, '0')}:${Math.floor(seconds % 60).toString().padStart(2, '0')}`;

  return (
    <AbsoluteFill className="film-root">
      <AbsoluteFill className="background-glow" />
      <div className="grid-overlay" />
      <div className="vignette" />
      <Dust frame={frame} />

      {BEATS.map((beat, i) => <BeatLayer key={beat.id} beat={beat} frame={frame} index={i} />)}
      <TransitionWipes frame={frame} />

      <div className="top-bar">
        <div className="brand"><span className="brand-mark">TF</span><span>THEORY FILES <b>· 001</b></span></div>
        <div className="top-center">ONE PIECE <span>—</span> CHARACTER STUDY</div>
        <div className="chapter-mark"><span>{sectionNumber}</span><i />{section}</div>
      </div>

      <div className="bottom-bar">
        <div className="bottom-left"><span className="bottom-dot" style={{ background: active.accent }} />FACELESS · ORIGINAL MOTION ESSAY</div>
        <div className="bottom-mid">THE DAVY BLOODLINE / BODY MYSTERY</div>
        <div className="timecode">{clock} <span>/ 04:36</span></div>
      </div>
      <div className="progress-rail"><div style={{ width: `${bar * 100}%`, background: active.accent }} /></div>
      <div className="film-grain" />
      {withAudio ? <Audio src={staticFile('narration.mp3')} /> : null}
    </AbsoluteFill>
  );
};
