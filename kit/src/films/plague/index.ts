import { FilmDef, Word } from '../../types';
import { DURATION, Film } from './film';
import words from './words.json';

const words_ = words as Word[];
const word = (w: string, n = 0) => {
  const hit = words_.filter((x) => x.w === w)[n];
  if (!hit) throw new Error(`plague: "${w}" (#${n}) not found`);
  return hit;
};

export const plague: FilmDef = {
  id: 'DancingPlague',
  duration: DURATION,
  words: words_,
  voice: 'plague/voice.wav',
  bursts: [
    { a: word('uncontrollably').s, b: word('uncontrollably').e + 0.25, cx: 0.5, cy: 0.36 },
    { a: word('disturbing').s, b: word('disturbing').e + 0.25, cx: 0.5, cy: 0.35 },
  ],
  create: (canvas, o) => Film.create(canvas, o, 'night'),
};
