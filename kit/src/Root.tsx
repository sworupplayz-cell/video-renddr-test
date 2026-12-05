import React from 'react';
import {Composition} from 'remotion';
import {OnePieceScaleWalk, SCALE_WALK_DURATION_FRAMES} from './OnePieceScaleWalk';

export const RemotionRoot: React.FC = () => (
  <Composition
    id="OnePieceScaleWalk"
    component={OnePieceScaleWalk}
    durationInFrames={SCALE_WALK_DURATION_FRAMES}
    fps={30}
    width={1920}
    height={1080}
  />
);
