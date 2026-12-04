import { FilmDef, Word } from '../../types';
import { DURATION, Film } from './film';
import words from './words.json';

const words_ = words as Word[];
const word = (w: string, n = 0) => {
  const hit = words_.filter((x) => x.w === w)[n];
  if (!hit) throw new Error(`tinypawn: "${w}" (#${n}) not found`);
  return hit;
};

export const tinypawn: FilmDef = {
  id: 'TinyPawn',
  duration: DURATION,
  words: words_,
  voice: 'tinypawn/voice.wav',
  bursts: [
    { a: word('collapsed').s, b: word('weight').e + 0.15, cx: 0.5, cy: 0.36 },
    { a: word('pulled').s, b: word('everyone').e + 0.15, cx: 0.5, cy: 0.35 },
  ],
  create: (canvas, o) => Film.create(canvas, o, 'day'),
};
