import { FilmDef, Word } from '../../types';
import { DURATION, Film } from './film';
import words from './words.json';

const words_ = words as Word[];
const word = (w: string, n = 0) => {
  const hit = words_.filter((x) => x.w === w)[n];
  if (!hit) throw new Error(`prison: "${w}" (#${n}) not found`);
  return hit;
};

export const prison: FilmDef = {
  id: 'PrisonEscape',
  duration: DURATION,
  words: words_,
  voice: 'prison/voice.wav',
  bursts: [
    { a: word('disappeared').s, b: word('disappeared').e + 0.2, cx: 0.5, cy: 0.35 },
    { a: word('Thank').s, b: word('escape', 1).e + 0.2, cx: 0.5, cy: 0.35 },
  ],
  create: (canvas, o) => Film.create(canvas, o, 'night'),
};
