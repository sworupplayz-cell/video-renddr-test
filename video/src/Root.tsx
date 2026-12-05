import React from 'react';
import { Composition } from 'remotion';
import { DURATION_FRAMES, FPS } from './timeline';
import { TheoryVideo } from './Video';
import './style.css';

export const RemotionRoot: React.FC = () => (
  <Composition
    id="BlackbeardTheory"
    component={TheoryVideo}
    durationInFrames={DURATION_FRAMES}
    fps={FPS}
    width={1920}
    height={1080}
    defaultProps={{ withAudio: false }}
  />
);
