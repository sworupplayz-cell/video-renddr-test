import React from 'react';
import { Composition } from 'remotion';
import { TheoryFilm, FILM_FRAMES } from './theory-film';

export const Root: React.FC = () => (
  <Composition
    id="ErenTheory"
    component={TheoryFilm}
    durationInFrames={FILM_FRAMES}
    fps={30}
    width={1920}
    height={1080}
    defaultProps={{}}
  />
);
