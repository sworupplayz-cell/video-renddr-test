import React from 'react';
import { Composition } from 'remotion';
import { AnimeEditFilm, EDIT_FRAMES } from './still-edit';

export const Root: React.FC = () => (
  <Composition
    id="ErenTheory"
    component={AnimeEditFilm}
    durationInFrames={EDIT_FRAMES}
    fps={30}
    width={1920}
    height={1080}
    defaultProps={{}}
  />
);
