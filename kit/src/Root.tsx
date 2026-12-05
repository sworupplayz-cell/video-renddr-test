import {Composition} from 'remotion';
import {CaptureToGoat, TOTAL_FRAMES} from './CaptureToGoat';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="CaptureToGOAT"
      component={CaptureToGoat}
      durationInFrames={TOTAL_FRAMES}
      fps={30}
      width={1920}
      height={1080}
    />
  );
};
