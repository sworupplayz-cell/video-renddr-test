import { FilmDef, Word } from '../../types';
import { DURATION, Film } from './film';
import words from './words.json';

const words_ = words as Word[];
const word = (w: string, n = 0) => {
  const hit = words_.filter((x) => x.w === w)[n];
  if (!hit) throw new Error(`castle: "${w}" (#${n}) not found`);
  return hit;
};

export const castle: FilmDef = {
  id: 'CastleTraps',
  duration: DURATION,
  words: words_,
  voice: 'castle/voice.wav',
  bursts: [
    { a: word('death').s, b: word('traps').e + 0.15, cx: 0.5, cy: 0.35 },
    { a: word('slammed').s, b: word('down').e + 0.15, cx: 0.5, cy: 0.38 },
    { a: word('kill').s, b: word('you').e + 0.2, cx: 0.5, cy: 0.34 },
  ],
  create: (canvas, o) => Film.create(canvas, o, 'day'),
};
