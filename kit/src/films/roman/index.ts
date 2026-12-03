import { FilmDef, Word } from '../../types';
import { DURATION, Film } from './film';
import words from './words.json';

const words_ = words as Word[];
const word = (w: string) => {
  const hit = words_.find((x) => x.w === w);
  if (!hit) throw new Error(`roman: "${w}" not found`);
  return hit;
};

export const roman: FilmDef = {
  id: 'RomanConcrete',
  duration: DURATION,
  words: words_,
  bursts: [{ a: word('seals').s, b: word('itself').e + 0.15, cx: 0.5, cy: 0.36 }],
  create: (canvas, o) => Film.create(canvas, o, 'day'),
};
