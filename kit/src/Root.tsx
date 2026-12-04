import React from 'react';
import { Composition } from 'remotion';
import { FilmPlayer, FilmProps } from './Film';
import { FILMS } from './films';

// One 9x16 composition per film, 30 fps, as long as its narration.
export const RemotionRoot: React.FC = () => (
  <>
    {FILMS.map((f) => {
      const fps = f.id === 'RomanConcrete' ? 15 : 30;
      const hasAudio = f.id === 'CastleTraps' || f.id === 'DancingPlague' || f.id === 'DancingPlaguePawn' || f.id === 'PhoneCallPawn' || f.id === 'PrisonEscape' || f.id === 'TinyPawn' || f.id === 'InThisTown';
      return (
        <Composition
          key={f.id}
          id={f.id}
          component={FilmPlayer}
          durationInFrames={Math.round(f.duration * fps)}
          fps={fps}
          width={1080}
          height={1920}
          defaultProps={{ film: f.id, quality: 0, scale: 1, captions: true, audio: hasAudio } as FilmProps}
        />
      );
    })}
  </>
);
