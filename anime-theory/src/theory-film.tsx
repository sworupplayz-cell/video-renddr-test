import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

type Mood = 'cage' | 'horizon' | 'border' | 'mirror' | 'book' | 'thread' | 'scarf' | 'ash';
interface Shot {
  start: number;
  end: number;
  chapter: number;
  label: string;
  title: string;
  subtitle: string;
  mood: Mood;
  accent: string;
}

// Purposeful scene changes follow the four narration movements, with a visual beat about every 12–16 seconds.
const shots: Shot[] = [
  { start: 0, end: 13, chapter: 1, label: 'THE QUESTION', title: 'Was Eren\nEver Free?', subtitle: 'THE FUTURE DID NOT FORCE HIM. IT EXPOSED HIM.', mood: 'cage', accent: '#e2513c' },
  { start: 13, end: 26, chapter: 1, label: 'THE QUESTION', title: 'He saw the\nroad ahead.', subtitle: 'AND STILL WALKED TOWARD IT.', mood: 'mirror', accent: '#dcae62' },
  { start: 26, end: 39, chapter: 1, label: 'THE QUESTION', title: 'A dream.\nA scarf.\nA choice.', subtitle: 'THE CLUE IS THERE FROM THE START.', mood: 'scarf', accent: '#e2513c' },
  { start: 39, end: 53.76, chapter: 1, label: 'THE QUESTION', title: 'The cage\nwas his, too.', subtitle: 'ESCAPE AND CONTROL CAN LOOK ALIKE.', mood: 'cage', accent: '#e2513c' },
  { start: 53.76, end: 67, chapter: 2, label: 'THE HORIZON', title: 'The walls\nwere not\nthe whole world.', subtitle: 'THEN THE SEA BECAME A PROMISE.', mood: 'horizon', accent: '#83b5c2' },
  { start: 67, end: 80, chapter: 2, label: 'THE HORIZON', title: 'Across the sea,\nnew enemies.', subtitle: 'A BIGGER WORLD DID NOT MEAN PEACE.', mood: 'horizon', accent: '#dcae62' },
  { start: 80, end: 94, chapter: 2, label: 'THE HORIZON', title: 'Every horizon\nhid a border.', subtitle: 'FEAR BUILT WALLS WITHOUT STONE.', mood: 'border', accent: '#e2513c' },
  { start: 94, end: 110.48, chapter: 2, label: 'THE HORIZON', title: 'The future\nlooked back.', subtitle: 'MEMORY AS MIRROR — NOT A MAP.', mood: 'mirror', accent: '#b2c4c1' },
  { start: 110.48, end: 124, chapter: 3, label: 'THE MIRROR', title: 'An empty\npage.', subtitle: 'THE WISH WAS NEVER CLEAN OR SIMPLE.', mood: 'book', accent: '#dcae62' },
  { start: 124, end: 138, chapter: 3, label: 'THE MIRROR', title: 'A boy who\nwould not stop.', subtitle: 'THE MEMORIES GAVE THE WANT A PATH.', mood: 'ash', accent: '#e2513c' },
  { start: 138, end: 152, chapter: 3, label: 'THE MIRROR', title: 'He knew\nthe cost.', subtitle: 'KNOWING DID NOT ERASE THE DESIRE.', mood: 'mirror', accent: '#b2c4c1' },
  { start: 152, end: 166.60, chapter: 3, label: 'THE MIRROR', title: 'That is harder\nto forgive.', subtitle: 'FATE IS AN EASY THING TO BLAME.', mood: 'ash', accent: '#e2513c' },
  { start: 166.60, end: 179, chapter: 4, label: 'THE CHOICE', title: 'Then the story\nturns to Mikasa.', subtitle: 'THE LAST ANSWER IS NOT EREN’S.', mood: 'thread', accent: '#e2513c' },
  { start: 179, end: 193, chapter: 4, label: 'THE CHOICE', title: 'Love is not\nobedience.', subtitle: 'SHE CAN LOVE HIM AND SAY NO.', mood: 'scarf', accent: '#e2513c' },
  { start: 193, end: 207, chapter: 4, label: 'THE CHOICE', title: 'One act\nlet go.', subtitle: 'MIKASA’S CHOICE REACHES YMIR.', mood: 'thread', accent: '#dcae62' },
  { start: 207, end: 221, chapter: 4, label: 'THE CHOICE', title: 'He could make\nthe crisis.', subtitle: 'HE COULD NOT CHOOSE HER ANSWER.', mood: 'border', accent: '#83b5c2' },
  { start: 221, end: 236.64, chapter: 4, label: 'THE CHOICE', title: 'The future\ncould not take\nthat choice.', subtitle: 'MIKASA’S FREEDOM WAS HER OWN.', mood: 'scarf', accent: '#e2513c' },
];

const dialogue = [
  `Eren Yeager says he wants freedom. But here is the strange part: by the end of the story, he has seen the future, and still walks straight into it. So was he trapped by fate? Or did the future show him what he already wanted? My read is that the memories did not make Eren choose the Rumbling. They showed him the choice he was already moving toward. And that matters, because it changes the story from a simple fight against destiny into something more painful. Eren is not only trying to escape a cage. He is also the one building it. To see why, we need to go back to the first time the story gives us a clue. Not to the final battle. Not even to the basement. To a dream, a scarf, and a boy who cannot stand watching someone else decide what his life will be.`,
  `As a child, Eren sees the walls as the whole world. Then he learns that the walls are a prison, and the sea becomes a promise. He imagines that crossing it will mean freedom. But when he finally reaches the shore, the view does not feel like a victory. There are people across the water, and they are afraid of him before they even know his name. The world is bigger, but the conflict is still there. This is the first crack in Eren's idea of freedom. He wanted an open horizon. Instead, every new place brings another boundary: walls between nations, fear between people, and memories that lock him to what comes next. The Attack Titan makes that feeling literal. Eren can see memories from the future, but those memories are not a map that forces every step. They are more like a mirror. He sees the choices ahead, and the future he sees grows from the person he already is.`,
  `That is why Eren's final confession matters. He says he wanted the world outside to look empty, like the pages in Armin's book. This is not a clean political plan. It is an ugly, childish wish that has survived inside him. Eren wanted to be the one who moved forward, the one who could not be stopped. The memories gave that wish a path, and they also showed him the cost. He still went on. So the tragedy is not that Eren had no choice at all. It is that knowing the cost did not erase the desire. He chose, and at the same time he felt pulled toward the choice by everything he had become. That is much harder than saying fate made him do it. Fate can be blamed. A person who understands what he is doing is harder to forgive. Still, the story does not leave us with Eren alone. It gives the final answer to Mikasa.`,
  `For years, Mikasa's love for Eren is treated like a bond that cannot be cut. The Founder, Ymir, watches that bond because she too is caught in love for someone who hurt her. Mikasa's choice shows a different kind of love: she can care for Eren and still refuse what he has done. She stops him, even though it breaks her heart. That choice gives Ymir a way to let go, and the power of the Titans ends. This is where my theory comes together. Eren may have moved forward because he believed the road had to reach Mikasa's decision. But he did not control what that decision meant. He could create the crisis. He could not make her answer. The freedom he kept chasing was never his to hand to anyone else. Mikasa had to claim hers. So when we ask whether Eren was free, the story gives us no easy yes. He saw the future, wanted it, feared it, and walked into it anyway. But one choice at the end still belonged to someone else. That is why Mikasa's final act is not just an ending. It is the one moment the future cannot take away from her.`,
];
const narrationLengths = [53.76, 56.72, 56.12, 70.04];
const partStarts = narrationLengths.map((_, i) => narrationLengths.slice(0, i).reduce((a, b) => a + b, 0));
export const FILM_FRAMES = Math.round(narrationLengths.reduce((a, b) => a + b, 0) * 30);

const splitSentences = (text: string) => text.match(/[^.!?]+[.!?]+|[^.!?]+$/g)?.map((s) => s.trim()) ?? [];
function makeCues() {
  const result: { start: number; end: number; text: string }[] = [];
  dialogue.forEach((part, partIndex) => {
    const sentences = splitSentences(part);
    const phrases = sentences.flatMap((sentence) => {
      const words = sentence.split(/\s+/);
      const out: string[] = [];
      for (let i = 0; i < words.length; i += 8) out.push(words.slice(i, i + 8).join(' '));
      return out;
    });
    const totalWords = phrases.reduce((n, phrase) => n + phrase.split(/\s+/).length, 0);
    let t = partStarts[partIndex];
    phrases.forEach((phrase) => {
      const span = narrationLengths[partIndex] * phrase.split(/\s+/).length / totalWords;
      result.push({ start: t, end: t + span, text: phrase });
      t += span;
    });
  });
  return result;
}
const captionCues = makeCues();

const css = `
@font-face{font-family:Archivo;src:url('${staticFile('ArchivoBlack-Regular.ttf')}') format('truetype');font-weight:900}
@font-face{font-family:Inter;src:url('${staticFile('Inter-Bold.ttf')}') format('truetype');font-weight:700}
@font-face{font-family:Inter;src:url('${staticFile('Inter-Black.ttf')}') format('truetype');font-weight:900}
*{box-sizing:border-box} .grain{background-image:repeating-linear-gradient(45deg,rgba(255,255,255,.018) 0 1px,transparent 1px 4px),repeating-linear-gradient(135deg,rgba(0,0,0,.018) 0 1px,transparent 1px 5px);mix-blend-mode:soft-light}
`;

const Visual: React.FC<{ mood: Mood; accent: string; drift: number }> = ({ mood, accent, drift }) => {
  const common = { fill: 'none', stroke: '#d9d0ba', strokeWidth: 2, opacity: 0.45 } as const;
  const line = '#d9d0ba';
  return (
    <svg viewBox="0 0 640 640" width="640" height="640" style={{ overflow: 'visible' }}>
      <defs>
        <linearGradient id={`wash-${mood}`} x1="0" x2="1" y1="1" y2="0"><stop stopColor={accent} stopOpacity=".54"/><stop offset="1" stopColor={accent} stopOpacity=".04"/></linearGradient>
        <filter id={`blur-${mood}`}><feGaussianBlur stdDeviation="20"/></filter>
      </defs>
      <circle cx="333" cy="324" r="242" fill={`url(#wash-${mood})`} opacity=".48" />
      <circle cx="333" cy="324" r="257" {...common} strokeDasharray="1 10" opacity=".4" />
      {mood === 'cage' && <g transform={`translate(${drift * 16},0)`}>
        <path d="M190 542V150h75v392M386 542V150h75v392" fill="#121d24" stroke={line} strokeWidth="4" />
        <path d="M185 170h280M185 248h280M185 326h280M185 404h280M185 482h280" stroke={line} strokeWidth="2" opacity=".28" />
        <path d="M305 550c3-80 7-140 33-175 25 36 31 96 34 175z" fill="#0a1117" stroke={accent} strokeWidth="3" />
        <circle cx="338" cy="350" r="18" fill="#0a1117" stroke={accent} strokeWidth="3" />
        <path d="M85 576H553" stroke={line} opacity=".3" />
      </g>}
      {mood === 'horizon' && <g transform={`translate(0,${Math.sin(drift * 4) * 10})`}>
        <circle cx="370" cy="210" r="94" fill={accent} opacity=".72" />
        <path d="M74 376c83-26 127 19 207 0s148-30 274-2M90 414c102-25 170 20 271-1s125-22 196-4M125 460c70-16 153 13 225 0s121-12 164-3" stroke={line} strokeWidth="3" opacity=".55" fill="none" />
        <path d="M108 554V256h67v298M108 314h67M108 377h67M108 440h67" stroke={line} strokeWidth="3" fill="#101920" opacity=".8" />
        <path d="M315 552c8-63 19-98 45-119 25 20 37 56 44 119z" fill="#0a1117" stroke={accent} strokeWidth="3" />
        <circle cx="360" cy="420" r="15" fill="#0a1117" stroke={accent} strokeWidth="3" />
      </g>}
      {mood === 'border' && <g transform={`rotate(${drift * 2.5},320,320)`}>
        <path d="M160 124 368 95l126 92-37 152 88 89-177 111-157-65-83-176z" fill="#121d24" stroke={line} strokeWidth="3" />
        <path d="M160 124l103 135 194-72M263 259l105 80 89-152M263 259l-52 215M263 259l-89 39M263 259l231-72M368 339l-21 200M368 339l177 89" stroke={accent} strokeWidth="3" opacity=".78" />
        <circle cx="263" cy="259" r="12" fill={accent} /><circle cx="368" cy="339" r="9" fill="#efe4c9" />
        <path d="M148 168l25-4m-30 300 21 8m308-341 21 16" stroke={line} strokeWidth="2" />
      </g>}
      {mood === 'mirror' && <g transform={`translate(${drift * 9},${-drift * 8})`}>
        <path d="m330 86 174 169-25 246-199 57-106-198 42-218z" fill="#17262d" stroke={line} strokeWidth="4" />
        <path d="m330 86 45 211-201 63m201-63 104-42m-104 42 4 259m0-259 150 157m-150-157-64-148" stroke={accent} strokeWidth="3" opacity=".75" />
        <path d="m315 297 44-54 49 61-53 55z" fill="#d9d0ba" opacity=".13" stroke="#e9e0cd" strokeWidth="2" />
        <path d="M191 585h340" stroke={line} opacity=".25" />
      </g>}
      {mood === 'book' && <g transform={`rotate(${drift * 1.5},320,330)`}>
        <path d="M83 217c95-42 174-26 237 24v294c-70-46-150-60-237-23z" fill="#d1c4a7" stroke="#f0e6d0" strokeWidth="4" />
        <path d="M557 217c-95-42-174-26-237 24v294c70-46 150-60 237-23z" fill="#b8aa8b" stroke="#f0e6d0" strokeWidth="4" />
        <path d="M320 241v294" stroke="#705e48" strokeWidth="5" />
        <path d="M125 270c56-17 106-12 150 9M125 312c54-16 102-13 150 9M514 270c-55-17-105-12-149 9M514 312c-54-16-102-13-149 9" stroke="#695b49" opacity=".35" strokeWidth="4" />
        <path d="M370 140 435 98 459 168 390 195z" fill={accent} opacity=".9" />
        <path d="M372 151 436 110" stroke="#f6e9cb" strokeWidth="3" />
      </g>}
      {mood === 'thread' && <g>
        <circle cx="170" cy="185" r="62" fill="#d1c4a7" opacity=".88" />
        <circle cx="466" cy="447" r="83" fill={accent} opacity=".24" stroke={accent} strokeWidth="3" />
        <path d={`M175 194 C${200 + drift * 22} 323 255 196 318 307 S410 420 470 448`} fill="none" stroke={accent} strokeWidth="10" strokeLinecap="round" />
        <path d="M175 194 C220 313 259 200 318 307 S406 417 470 448" fill="none" stroke="#f1e6d0" strokeWidth="2" opacity=".8" />
        <path d="M136 348 213 299M430 260l63 40M268 453l-43 50" stroke={line} strokeWidth="3" opacity=".55" />
      </g>}
      {mood === 'scarf' && <g transform={`rotate(${Math.sin(drift * 5) * 4},320,320)`}>
        <path d="M116 290c84-140 291-158 411-60l-34 47c-91-72-237-55-309 43-63 87-40 175 22 208l-33 49C82 520 47 398 116 290z" fill={accent} opacity=".92" />
        <path d="M151 298c72-107 230-125 337-47M204 508c-47-41-63-104-42-159" stroke="#f4dfc1" strokeWidth="3" fill="none" opacity=".85" />
        <path d="M117 290 92 274m330-75 31-17m-247 398 4 34" stroke="#f4dfc1" strokeWidth="4" />
        <circle cx="324" cy="324" r="95" fill="#111920" stroke="#d9d0ba" strokeWidth="2" opacity=".78" />
        <path d="M276 378c6-39 15-63 49-76 29 15 42 41 46 76" fill="#080e13" stroke="#d9d0ba" strokeWidth="2" />
        <circle cx="326" cy="287" r="21" fill="#080e13" stroke="#d9d0ba" strokeWidth="2" />
      </g>}
      {mood === 'ash' && <g transform={`translate(0,${drift * -11})`}>
        <path d="M200 545 296 349 336 225 373 349 451 545z" fill="#121d24" stroke={line} strokeWidth="3" />
        <path d="m296 349 40-124 37 124 78 196H200z" fill="none" stroke={accent} strokeWidth="3" opacity=".82" />
        <circle cx="336" cy="192" r="31" fill="#0a1117" stroke={accent} strokeWidth="3" />
        <path d="M180 565h326M234 605h214" stroke={line} opacity=".35" />
        <path d="M160 238 119 202m378 54 42-48M197 129l-8-37m286 487 13 33" stroke={line} strokeWidth="2" opacity=".55" />
        <circle cx="492" cy="180" r="5" fill={accent}/><circle cx="151" cy="390" r="4" fill="#f2e6cd"/><circle cx="455" cy="113" r="3" fill={accent}/>
      </g>}
      <circle cx="320" cy="320" r="283" fill="none" stroke="#e9dfca" strokeOpacity=".18" strokeWidth="1" />
    </svg>
  );
};

const Scene: React.FC<{ shot: Shot; index: number; frame: number }> = ({ shot, index, frame }) => {
  const start = shot.start * 30;
  const end = shot.end * 30;
  const local = Math.max(0, Math.min(1, (frame - start) / (end - start)));
  const fade = Math.max(0, Math.min(1, (frame - start) / 18, (end + 18 - frame) / 18));
  const drift = interpolate(local, [0, 1], [-1, 1], { easing: Easing.inOut(Easing.quad) });
  const scale = interpolate(local, [0, 1], [1.02, 1.11]);
  const rise = interpolate(local, [0, 1], [24, -20]);
  const isFirst = index === 0;
  return (
    <AbsoluteFill style={{ opacity: Math.max(0, fade), transform: `translateY(${rise}px)` }}>
      <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 71% 46%, #25343a 0%, #111a20 40%, #0a1117 76%)' }} />
      <div style={{ position: 'absolute', right: -85, top: 100, transform: `scale(${scale}) rotate(${drift * -1.4}deg)`, opacity: .95 }}>
        <Visual mood={shot.mood} accent={shot.accent} drift={drift} />
      </div>
      <div style={{ position: 'absolute', left: 0, top: 0, bottom: 0, width: 1120, background: 'linear-gradient(90deg,#0a1117 0%,#0a1117 64%,rgba(10,17,23,.84) 82%,transparent 100%)' }} />
      <div style={{ position: 'absolute', left: 112, top: 86, display: 'flex', alignItems: 'center', gap: 18, color: '#dbcba9', fontFamily: 'Inter', fontSize: 22, letterSpacing: 4, fontWeight: 700 }}>
        <span style={{ display: 'inline-block', width: 44, height: 3, background: shot.accent }} /> ATTACK ON TITAN <span style={{ color: '#657077' }}>/</span> FAN THEORY
      </div>
      <div style={{ position: 'absolute', right: 112, top: 86, color: '#d9d0ba', fontFamily: 'Inter', fontSize: 20, letterSpacing: 3, opacity: .7 }}>0{shot.chapter} <span style={{ color: shot.accent }}>—</span> 04</div>
      <div style={{ position: 'absolute', left: 120, top: 245, width: 780, transform: `translateY(${rise * .35}px)` }}>
        <div style={{ fontFamily: 'Inter', color: shot.accent, fontWeight: 900, fontSize: 20, letterSpacing: 5, marginBottom: 27 }}>{shot.label}</div>
        <div style={{ fontFamily: 'Archivo', whiteSpace: 'pre-line', color: '#f0e6d1', fontSize: isFirst ? 88 : 76, lineHeight: 1.06, letterSpacing: '-1.5px', textShadow: '0 9px 40px rgba(0,0,0,.28)' }}>{shot.title}</div>
        <div style={{ marginTop: 33, height: 2, width: 170, background: shot.accent, transform: `scaleX(${Math.max(.2, local)})`, transformOrigin: 'left center' }} />
        <div style={{ fontFamily: 'Inter', color: '#c5bba6', fontWeight: 700, fontSize: 21, letterSpacing: 2.2, marginTop: 22 }}>{shot.subtitle}</div>
      </div>
      <div style={{ position: 'absolute', left: 112, right: 112, bottom: 151, height: 1, background: 'rgba(227,215,190,.24)' }} />
      <div style={{ position: 'absolute', left: 112, bottom: 99, color: '#7f898b', fontFamily: 'Inter', fontSize: 16, letterSpacing: 3 }}>AN ORIGINAL VISUAL ESSAY <span style={{ color: shot.accent }}>•</span> FULL-SERIES SPOILERS</div>
      <div style={{ position: 'absolute', right: 115, bottom: 96, color: '#7f898b', fontFamily: 'Inter', fontSize: 18, letterSpacing: 2 }}>{String(index + 1).padStart(2, '0')} / {String(shots.length).padStart(2, '0')}</div>
    </AbsoluteFill>
  );
};

export const TheoryFilm: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const now = frame / fps;
  const activeCaption = captionCues.find((cue) => now >= cue.start && now < cue.end);
  return (
    <AbsoluteFill style={{ backgroundColor: '#0a1117', color: '#f0e6d1', overflow: 'hidden' }}>
      <style>{css}</style>
      {shots.map((shot, i) => ({ shot, i })).filter(({ shot }) => frame >= (shot.start * 30 - 18) && frame <= (shot.end * 30 + 18)).map(({ shot, i }) => <Scene key={i} shot={shot} index={i} frame={frame} />)}
      <AbsoluteFill className="grain" style={{ opacity: .12, mixBlendMode: 'soft-light', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', left: 0, right: 0, bottom: 172, height: 88, display: 'flex', alignItems: 'center', justifyContent: 'center', pointerEvents: 'none' }}>
        {activeCaption && <div style={{ padding: '13px 28px 15px', maxWidth: 1480, borderRadius: 3, background: 'rgba(5,9,12,.82)', borderLeft: '4px solid #e2513c', color: '#f6eedc', fontFamily: 'Inter', fontWeight: 700, fontSize: 30, letterSpacing: .15, lineHeight: 1.3, textAlign: 'center', textShadow: '0 2px 10px #000' }}>{activeCaption.text}</div>}
      </div>
      {narrationLengths.map((duration, i) => (
        <Sequence key={i} from={Math.round(partStarts[i] * 30)} durationInFrames={Math.round((partStarts[i] + duration) * 30) - Math.round(partStarts[i] * 30)}>
          <Audio src={staticFile(`audio/audio-0${i + 1}.wav`)} volume={1} />
        </Sequence>
      ))}
      <Audio src={staticFile('audio/ambient.wav')} volume={0.16} />
    </AbsoluteFill>
  );
};
