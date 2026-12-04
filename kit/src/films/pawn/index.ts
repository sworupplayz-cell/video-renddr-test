import { FilmDef, Word } from '../../types';
import { DURATION, Film } from './film';
import words from './words.json';

const words_ = words as Word[];
const word = (w: string, n = 0) => {
  const hit = words_.filter((x) => x.w === w)[n];
  if (!hit) throw new Error(`pawn: "${w}" (#${n}) not found`);
  return hit;
};

export const pawn: FilmDef = {
  id: 'DancingPlaguePawn',
  duration: DURATION,
  words: words_,
  voice: 'pawn/voice.wav',
  bursts: [
    { a: word('uncontrollably').s, b: word('uncontrollably').e + 0.25, cx: 0.5, cy: 0.35 },
    { a: word('disturbing').s, b: word('disturbing').e + 0.25, cx: 0.5, cy: 0.35 },
  ],
  create: (canvas, o) => Film.create(canvas, o, 'day'),
};
