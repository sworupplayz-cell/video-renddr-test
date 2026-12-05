export type VisualKind =
  | 'powers'
  | 'veil'
  | 'fruits'
  | 'triad'
  | 'crew'
  | 'cerberus'
  | 'evidence'
  | 'body'
  | 'lineage'
  | 'theory'
  | 'lock'
  | 'absorb'
  | 'board'
  | 'many'
  | 'signal'
  | 'balance'
  | 'question'
  | 'end';

export type LayoutKind = 'split' | 'hero' | 'center';

export interface Beat {
  id: string;
  start: number;
  end: number;
  chapter: string;
  eyebrow: string;
  headline: string[];
  copy: string;
  caption: string;
  visual: VisualKind;
  layout: LayoutKind;
  accent: string;
  evidence?: string;
}

export const FPS = 30;
// The selected narration takes are 270.36 seconds. The remaining time is the final branded end card.
export const DURATION_SECONDS = 276;
export const DURATION_FRAMES = DURATION_SECONDS * FPS;

export const BEATS: Beat[] = [
  {
    id: 'two-powers', start: 0, end: 14, chapter: 'THE IMPOSSIBLE RULE',
    eyebrow: 'ONE PIRATE · TWO DEVIL FRUITS', headline: ['ONE BODY.', 'TWO POWERS.'],
    copy: 'Blackbeard did what the world says no one can survive.', caption: 'A mystery hidden in plain sight.',
    visual: 'powers', layout: 'hero', accent: '#df5a43', evidence: 'THE QUESTION',
  },
  {
    id: 'the-rule', start: 14, end: 24, chapter: 'THE IMPOSSIBLE RULE',
    eyebrow: 'THE RULE SHOULD HOLD', headline: ['THE RULE', 'SHOULD STOP HIM.'],
    copy: 'So why is Teach still standing?', caption: 'Two powers should mean one impossible outcome.',
    visual: 'evidence', layout: 'split', accent: '#e2b65f', evidence: 'KNOWN',
  },
  {
    id: 'the-cloth', start: 24, end: 41, chapter: 'THE MISSING MOMENT',
    eyebrow: 'MARINEFORD · THE REVEAL', headline: ['WHAT HAPPENED', 'UNDER THE CLOTH?'],
    copy: 'We see the result. We never see the method.', caption: 'The scene cuts away at the exact moment that matters.',
    visual: 'veil', layout: 'split', accent: '#d95543', evidence: 'WITHHELD',
  },
  {
    id: 'two-fruits', start: 41, end: 56, chapter: 'WHAT WE KNOW',
    eyebrow: 'TWO DISTINCT POWERS', headline: ['DARKNESS.', 'THEN QUAKE.'],
    copy: 'The Dark-Dark Fruit came first. Whitebeard’s power came next.', caption: 'The result is clear. The transfer is not.',
    visual: 'fruits', layout: 'split', accent: '#8b89ed', evidence: 'CONFIRMED',
  },
  {
    id: 'three-skulls', start: 56, end: 70, chapter: 'THE POPULAR THEORY',
    eyebrow: 'THREE SKULLS · THREE SELVES?', headline: ['A VERY NEAT', 'ANSWER.'],
    copy: 'Three heads. Three powers. But a neat pattern is not proof.', caption: 'Cerberus is a theory—not a reveal.',
    visual: 'triad', layout: 'split', accent: '#e2b65f', evidence: 'SPECULATION',
  },
  {
    id: 'jaya', start: 70, end: 81, chapter: 'THE POPULAR THEORY',
    eyebrow: 'JAYA · CHAPTER 225', headline: ['“NOT JUST', 'ONE GUY.”'],
    copy: 'That line can point to Teach’s crew, not extra souls.', caption: 'A suggestive clue with more than one reading.',
    visual: 'crew', layout: 'split', accent: '#a8c9d8', evidence: 'AMBIGUOUS',
  },
  {
    id: 'cerberus-counter', start: 81, end: 96, chapter: 'A COUNTER-CLUE',
    eyebrow: 'LATER MANGA CLUE', headline: ['CERBERUS ISN’T', 'A CLEAN ANSWER.'],
    copy: 'A Cerberus-like form appears through Shamrock’s sword.', caption: 'That weakens the old hidden-fruit theory.',
    visual: 'cerberus', layout: 'split', accent: '#df5a43', evidence: 'CHAPTER 1138',
  },
  {
    id: 'turn', start: 96, end: 99, chapter: 'THE BETTER CLUES',
    eyebrow: 'LOOK CLOSER', headline: ['TWO QUIETER', 'CLUES.'],
    copy: 'The strongest evidence is less flashy.', caption: 'Body. Lineage.',
    visual: 'signal', layout: 'hero', accent: '#e2b65f', evidence: 'THE TURN',
  },
  {
    id: 'marco', start: 99, end: 113, chapter: 'CLUE ONE',
    eyebrow: 'MARCO · MARINEFORD', headline: ['AN ATYPICAL', 'BODY.'],
    copy: 'Marco points to Teach’s body as the possible reason.', caption: 'He names a physical difference—not a secret fruit.',
    visual: 'body', layout: 'split', accent: '#69c9d5', evidence: 'CHAPTER 577',
  },
  {
    id: 'davy-lineage', start: 113, end: 136, chapter: 'CLUE TWO',
    eyebrow: 'EGGHEAD → GOD VALLEY', headline: ['THE DAVY', 'CLAN.'],
    copy: 'A later flashback gives Saturn’s lineage clue a real name.', caption: 'Teach’s family is Davy. The body secret is still open.',
    visual: 'lineage', layout: 'split', accent: '#df5a43', evidence: 'CHAPTERS 1107 · 1159',
  },
  {
    id: 'buccaneer-caveat', start: 136, end: 148, chapter: 'KEEP THE FACTS STRAIGHT',
    eyebrow: 'A GUESS IS NOT A REVEAL', headline: ['DAVY CLAN', '≠ CONFIRMED BUCCANEER.'],
    copy: 'One Celestial Dragon guesses. Nobody confirms it.', caption: 'Do not turn a character’s guess into canon.',
    visual: 'board', layout: 'split', accent: '#e2b65f', evidence: 'CHAPTER 1160',
  },
  {
    id: 'theory', start: 148, end: 171.4, chapter: 'THE THEORY',
    eyebrow: 'PUT THE CLUES TOGETHER', headline: ['BODY +', 'DAVY BLOODLINE?'],
    copy: 'The lineage may explain the body. Darkness may help take a power.', caption: 'A possible chain—not confirmed canon.',
    visual: 'theory', layout: 'split', accent: '#e2b65f', evidence: 'HYPOTHESIS',
  },
  {
    id: 'lock', start: 171.4, end: 184, chapter: 'WHY THE DISTINCTION MATTERS',
    eyebrow: 'TWO DIFFERENT JOBS', headline: ['THE BODY', 'IS THE LOCK.'],
    copy: 'A strange body could make the impossible survivable.', caption: 'The lock is not the key.',
    visual: 'lock', layout: 'split', accent: '#69c9d5', evidence: 'POSSIBLE',
  },
  {
    id: 'absorb', start: 184, end: 194.7, chapter: 'WHY THE DISTINCTION MATTERS',
    eyebrow: 'THE DARK-DARK FRUIT', headline: ['PULLING ISN’T', 'THE SAME AS STORING.'],
    copy: 'Absorbing objects does not prove it can store another fruit.', caption: 'A useful power is not a full explanation.',
    visual: 'absorb', layout: 'split', accent: '#8b89ed', evidence: 'UNKNOWN',
  },
  {
    id: 'limits', start: 194.7, end: 213.8, chapter: 'WHAT IS STILL UNKNOWN',
    eyebrow: 'THE HONEST LIMIT', headline: ['A CLUE', 'IS NOT PROOF.'],
    copy: 'Marco is guessing. Saturn gives no cause. The cloth hides the method.', caption: 'The main question is still open.',
    visual: 'board', layout: 'split', accent: '#e2b65f', evidence: 'OPEN CASE',
  },
  {
    id: 'not-three', start: 213.8, end: 228, chapter: 'THE OTHER THEORY',
    eyebrow: 'MULTIPLE SELVES?', headline: ['POSSIBLE.', 'NOT PROVEN.'],
    copy: 'Unusual biology does not automatically mean three separate people.', caption: 'Do not mistake a symbol for a diagnosis.',
    visual: 'many', layout: 'split', accent: '#df5a43', evidence: 'UNCONFIRMED',
  },
  {
    id: 'flag', start: 228, end: 238.98, chapter: 'THE OTHER THEORY',
    eyebrow: 'READ THE SYMBOL CAREFULLY', headline: ['A FLAG ISN’T', 'A CONFESSION.'],
    copy: 'The three lights could mean more than one thing.', caption: 'Keep the clue. Hold the conclusion lightly.',
    visual: 'signal', layout: 'split', accent: '#e2b65f', evidence: 'OPEN TO READ',
  },
  {
    id: 'best-fit', start: 238.98, end: 254.64, chapter: 'THE BEST FIT SO FAR',
    eyebrow: 'THE SIMPLEST EXPLANATION', headline: ['BODY +', 'BLOODLINE.'],
    copy: 'The Davy family is confirmed. The body mechanism is not.', caption: 'A strong fit—not a confirmed answer.',
    visual: 'balance', layout: 'split', accent: '#69c9d5', evidence: 'BEST FIT',
  },
  {
    id: 'question', start: 254.64, end: 270.36, chapter: 'THE QUESTION TO WATCH',
    eyebrow: 'UNTIL THE CLOTH COMES OFF', headline: ['WHAT KIND OF BODY', 'CAN HOLD THAT POWER?'],
    copy: 'That is the question the story still owes us.', caption: 'Watch the body. Watch the bloodline.',
    visual: 'question', layout: 'hero', accent: '#df5a43', evidence: 'CASE OPEN',
  },
  {
    id: 'end-card', start: 270.36, end: 276, chapter: 'ONE PIECE · THEORY FILE 001',
    eyebrow: 'THE DAVY LINEAGE IS A CLUE', headline: ['THE MYSTERY', 'REMAINS.'],
    copy: 'A theory, not a verdict.', caption: 'More careful anime theories. No face. No shortcuts.',
    visual: 'end', layout: 'center', accent: '#e2b65f', evidence: 'NEXT FILE SOON',
  },
];
