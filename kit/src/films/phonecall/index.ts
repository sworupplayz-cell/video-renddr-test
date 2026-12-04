import { FilmDef, Word } from '../../types';
import { DURATION, Film } from './film';
import words from './words.json';

const words_ = words as Word[];
const word = (w: string, n = 0) => {
  const hit = words_.filter((x) => x.w === w)[n];
  if (!hit) throw new Error(`phonecall: "${w}" (#${n}) not found`);
  return hit;
};

export const phonecall: FilmDef = {
  id: 'PhoneCallPawn',
  duration: DURATION,
  words: words_,
  voice: 'phonecall/voice.wav',
  bursts: [
    { a: word('knocks').s, b: word('knocks').e + 0.25, cx: 0.5, cy: 0.35 },
    { a: word('wrong').s, b: word('door', 3).e + 0.25, cx: 0.5, cy: 0.35 },
  ],
  create: (canvas, o) => Film.create(canvas, o, 'night'),
};
