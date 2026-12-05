import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import plan from '../edit-plan.json';
import captions from '../captions.json';

const FPS = 30;
const frameCount = Math.round(plan.duration * FPS);
export const EDIT_FRAMES = frameCount;
const narrationAt = [0, 53.76, 110.48, 166.60];
const narrationLengths = [53.76, 56.72, 56.12, 70.04];
const clipList = plan.clips;

export const AnimeEditFilm: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const seconds = frame / fps;
  const clip = clipList.find((item) => seconds >= item.start && seconds < item.start + item.duration) ?? clipList[clipList.length - 1];
  const local = Math.max(0, Math.min(1, (seconds - clip.start) / clip.duration));
  const zoom = interpolate(local, [0, 1], [clip.zoomStart, clip.zoomEnd]);
  const drift = Math.sin(local * Math.PI) * 1.25;
  const caption = captions.find((cue) => seconds >= cue.start && seconds < cue.end)?.text;

  return (
    <AbsoluteFill style={{ backgroundColor: '#08090c', overflow: 'hidden' }}>
      <style>{`@font-face{font-family:Inter;src:url('${staticFile('Inter-Bold.ttf')}') format('truetype');font-weight:700}@font-face{font-family:Inter;src:url('${staticFile('Inter-Black.ttf')}') format('truetype');font-weight:900}*{box-sizing:border-box}`}</style>
      <Img
        src={staticFile(`stills/${clip.image}`)}
        style={{
          width: '100%', height: '100%', objectFit: 'cover',
          objectPosition: `${clip.focusX * 100}% ${clip.focusY * 100}%`,
          transform: `scale(${zoom}) translateX(${drift}px)`,
          filter: 'saturate(1.03) contrast(1.025)',
        }}
      />
      {/* Soft edge falloff and lower readability strip, not a graphic card. */}
      <AbsoluteFill style={{ background: 'linear-gradient(180deg, rgba(0,0,0,.13) 0%, transparent 18%, transparent 58%, rgba(0,0,0,.76) 100%)', pointerEvents: 'none' }} />
      {seconds < 4.2 && (
        <div style={{ position: 'absolute', left: 72, top: 64, color: 'rgba(250,246,239,.9)', fontFamily: 'Inter, Arial, sans-serif', fontSize: 22, fontWeight: 700, letterSpacing: 1.2, textShadow: '0 2px 8px rgba(0,0,0,.9)' }}>
          THE CHOICE EREN COULDN'T CONTROL
        </div>
      )}
      {caption && (
        <div style={{ position: 'absolute', left: 135, right: 135, bottom: 79, textAlign: 'center', color: '#fff', fontFamily: 'Inter, Arial, sans-serif', fontSize: 42, lineHeight: 1.22, fontWeight: 700, letterSpacing: .1, WebkitTextStroke: '1.1px rgba(0,0,0,.95)', paintOrder: 'stroke fill', textShadow: '0 2px 3px #000, 0 0 14px rgba(0,0,0,.8)' }}>
          {caption}
        </div>
      )}
      {narrationLengths.map((duration, i) => (
        <Sequence key={i} from={Math.round(narrationAt[i] * FPS)} durationInFrames={Math.round(duration * FPS)}>
          <Audio src={staticFile(`audio/audio-0${i + 1}.wav`)} volume={1} />
        </Sequence>
      ))}
      <Audio src={staticFile('audio/ambient.wav')} volume={0.12} />
    </AbsoluteFill>
  );
};
