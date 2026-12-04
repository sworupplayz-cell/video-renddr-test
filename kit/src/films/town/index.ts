import { FilmDef, Word } from '../../types';
import { DURATION, Film } from './film';
import words from './words.json';

const words_ = words as Word[];
const word = (w: string, n = 0) => {
  const hit = words_.filter((x) => x.w === w)[n];
  if (!hit) throw new Error(`town: "${w}" (#${n}) not found`);
  return hit;
};

export const town: FilmDef = {
  id: 'InThisTown',
  duration: DURATION,
  words: words_,
  voice: 'town/voice.wav',
  bursts: [
    { a: word('zero', 0).s, b: word('zero', 0).e + 0.2, cx: 0.5, cy: 0.32 },
    { a: word('nine').s, b: word('ninety-nine').e + 0.25, cx: 0.5, cy: 0.30 },
  ],
  create: (canvas, o) => Film.create(canvas, o, 'day'),
};
