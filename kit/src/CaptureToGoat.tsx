import React, {useMemo, useState} from 'react';
import {
  AbsoluteFill,
  Audio,
  Sequence,
  getRemotionEnvironment,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {gameMoves, levelNames, type ChessColor, type GameMove, whiteCaptureMoveIndexes} from './game';
import {narrationChunks} from './narration';
import './style.css';

type PieceType = 'p' | 'r' | 'n' | 'b' | 'q' | 'k';
type Piece = {id: string; type: PieceType; color: ChessColor; square: string};

const INTRO_FRAMES = 1080;
const OUTRO_FRAMES = 210;
// Durations are paced to the commentary beats rather than using a mechanical fixed clock.
const moveDurations = gameMoves.map((_, index) => {
  if (index < 8) return 94;
  if (index < 16) return 142;
  if (index < 42) return 110;
  if (index < 69) return 111;
  return 100;
});
const moveStarts = moveDurations.reduce<number[]>((starts, duration) => [...starts, starts[starts.length - 1] + duration], [0]);
const GAME_FRAMES = moveStarts[moveStarts.length - 1];
export const TOTAL_FRAMES = INTRO_FRAMES + GAME_FRAMES + OUTRO_FRAMES;
const files = 'abcdefgh';

const glyphs: Record<ChessColor, Record<PieceType, string>> = {
  white: {k: '♔', q: '♕', r: '♖', b: '♗', n: '♘', p: '♙'},
  black: {k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟'},
};

const makeInitialPieces = (): Piece[] => {
  const pieces: Piece[] = [];
  const layout: PieceType[] = ['r', 'n', 'b', 'q', 'k', 'b', 'n', 'r'];
  (['white', 'black'] as ChessColor[]).forEach((color) => {
    const home = color === 'white' ? '1' : '8';
    const pawnRank = color === 'white' ? '2' : '7';
    layout.forEach((type, i) => pieces.push({id: `${color}-${type}-${i}`, type, color, square: `${files[i]}${home}`}));
    files.split('').forEach((file, i) => pieces.push({id: `${color}-p-${i}`, type: 'p', color, square: `${file}${pawnRank}`}));
  });
  return pieces;
};

const squarePos = (square: string) => ({x: files.indexOf(square[0]), y: 7 - (Number(square[1]) - 1)});

const applyMove = (pieces: Piece[], move: GameMove): Piece[] => {
  const from = move.uci.slice(0, 2);
  const to = move.uci.slice(2, 4);
  const next = pieces.filter((piece) => piece.square !== to || piece.color === move.color).map((piece) => ({...piece}));
  const mover = next.find((piece) => piece.square === from && piece.color === move.color);
  if (!mover) return next;
  mover.square = to;
  if (mover.type === 'k' && Math.abs(files.indexOf(to[0]) - files.indexOf(from[0])) === 2) {
    const rookFrom = `${to[0] === 'g' ? 'h' : 'a'}${from[1]}`;
    const rookTo = `${to[0] === 'g' ? 'f' : 'd'}${from[1]}`;
    const rook = next.find((piece) => piece.square === rookFrom && piece.color === move.color && piece.type === 'r');
    if (rook) rook.square = rookTo;
  }
  return next;
};

const boardStates: Piece[][] = (() => {
  const states: Piece[][] = [makeInitialPieces()];
  gameMoves.forEach((move, index) => states.push(applyMove(states[index], move)));
  return states;
})();

const StickPiece: React.FC<{color: ChessColor}> = ({color}) => (
  <div className={`stick-piece ${color}`}>
    <i className="stick-head" /><i className="stick-body" /><i className="stick-arms" /><i className="stick-legs" />
  </div>
);

const PixelPiece: React.FC<{color: ChessColor; type: PieceType; fine: boolean}> = ({color, type, fine}) => (
  <span className={`pixel-piece ${color} ${fine ? 'fine' : 'chunky'}`}>{glyphs[color][type]}</span>
);

const CutoutShape: React.FC<{type: PieceType}> = ({type}) => {
  if (type === 'p') return <><path d="M28 102 L32 48 Q50 35 68 48 L72 102 Z" /><path d="M29 50 Q32 20 50 18 Q68 20 71 50 Z" /><rect x="62" y="53" width="6" height="51" transform="rotate(-28 65 78)" /></>;
  if (type === 'n') return <><path d="M25 105 Q28 61 39 31 Q47 14 64 22 Q76 30 69 51 L62 64 L75 105 Z" /><path d="M45 35 Q62 29 70 41" fill="none" /><path d="M34 48 Q46 53 59 49" fill="none" /><path d="M29 38 L23 27" fill="none" /></>;
  if (type === 'r') return <><path d="M24 105 L28 38 L72 38 L76 105 Z" /><path d="M25 39 L25 24 L35 24 L35 33 L45 33 L45 24 L55 24 L55 33 L65 33 L65 24 L75 24 L75 39 Z" /><path d="M67 26 L84 16 L67 19 Z" /></>;
  if (type === 'b') return <><path d="M27 106 Q30 68 42 48 L58 48 Q70 68 73 106 Z" /><path d="M36 47 L50 14 L64 47 Z" /><path d="M52 31 L69 61" fill="none" /><path d="M26 51 L23 100" fill="none" /></>;
  if (type === 'q') return <><path d="M24 106 L34 54 Q50 43 66 54 L76 106 Z" /><circle cx="50" cy="39" r="12" /><path d="M35 30 L41 15 L50 27 L59 15 L65 30 Z" /><path d="M70 64 L82 23" fill="none" /><circle cx="83" cy="20" r="4" /></>;
  return <><path d="M23 106 L30 58 Q50 43 70 58 L77 106 Z" /><circle cx="50" cy="40" r="13" /><path d="M34 28 L34 18 L43 18 L43 9 L57 9 L57 18 L66 18 L66 28 Z" /><path d="M38 48 Q50 69 62 48 Q62 71 50 75 Q38 71 38 48 Z" /><path d="M67 62 L82 100" fill="none" /><path d="M78 84 L88 84" fill="none" /></>;
};

const CutoutDetails: React.FC<{type: PieceType; color: string}> = ({type, color}) => {
  const stroke = {stroke: color, strokeWidth: 3, strokeLinecap: 'round' as const, fill: 'none'};
  if (type === 'p') return <><path d="M36 56 L64 56" {...stroke} /><path d="M39 68 L62 68" {...stroke} /><circle cx="44" cy="35" r="2" fill={color} /><circle cx="56" cy="35" r="2" fill={color} /></>;
  if (type === 'n') return <><circle cx="55" cy="36" r="2.5" fill={color} /><path d="M43 58 Q54 67 65 58" {...stroke} /><path d="M33 77 L68 77" {...stroke} /></>;
  if (type === 'r') return <><path d="M36 48 L36 98 M50 48 L50 98 M64 48 L64 98" {...stroke} /><path d="M30 62 L70 62" {...stroke} /></>;
  if (type === 'b') return <><path d="M42 58 L59 58 M39 69 L62 69" {...stroke} /><path d="M32 94 Q50 87 68 94" {...stroke} /></>;
  if (type === 'q') return <><path d="M39 58 Q50 65 61 58" {...stroke} /><path d="M34 91 L66 91" {...stroke} /><circle cx="46" cy="39" r="2" fill={color} /><circle cx="54" cy="39" r="2" fill={color} /></>;
  return <><path d="M40 59 Q50 67 60 59" {...stroke} /><path d="M34 88 L66 88" {...stroke} /><path d="M50 79 L50 98" {...stroke} /></>;
};

const RealPiece: React.FC<{piece: Piece; level: number; magnusImage: string | null}> = ({piece, level, magnusImage}) => {
  const id = `cutout-${piece.id}`;
  const detail = piece.color === 'white' ? '#6e4f2e' : '#d2c5a4';
  const flat = piece.color === 'white' ? '#f4e5bb' : '#26313a';
  const shaded = piece.color === 'white' ? `url(#${id}-light)` : `url(#${id}-dark)`;
  const hasPhoto = level === 12 && magnusImage;
  const fill = level === 10 ? flat : level === 12 && !hasPhoto ? `url(#${id}-gold)` : level === 12 ? `url(#${id}-photo)` : shaded;
  return (
    <svg className={`real-piece level-${level} ${piece.color}`} viewBox="0 0 100 120" aria-label={`${piece.type} cutout`}>
      <defs>
        <linearGradient id={`${id}-light`} x1="0" y1="0" x2="1" y2="1"><stop stopColor="#fff9dc" /><stop offset="0.48" stopColor="#e8bd72" /><stop offset="1" stopColor="#8c542f" /></linearGradient>
        <linearGradient id={`${id}-dark`} x1="0" y1="0" x2="1" y2="1"><stop stopColor="#71899a" /><stop offset="0.45" stopColor="#26343d" /><stop offset="1" stopColor="#080d13" /></linearGradient>
        <linearGradient id={`${id}-gold`} x1="0" y1="0" x2="1" y2="1"><stop stopColor="#fff0a6" /><stop offset="0.5" stopColor="#d49428" /><stop offset="1" stopColor="#754005" /></linearGradient>
        <clipPath id={`${id}-clip`}><CutoutShape type={piece.type} /></clipPath>
        {hasPhoto ? <pattern id={`${id}-photo`} width="100" height="120" patternUnits="userSpaceOnUse"><image href={magnusImage} width="100" height="120" preserveAspectRatio="xMidYMid slice" /></pattern> : null}
        <filter id={`${id}-shadow`} x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="2" dy="5" stdDeviation="2.6" floodOpacity="0.45" /></filter>
      </defs>
      {level >= 11 ? <ellipse cx="50" cy="107" rx="33" ry="7" fill="rgba(0,0,0,.28)" /> : null}
      <g fill={fill} stroke={level === 10 ? detail : piece.color === 'white' ? '#fff4c9' : '#0b141d'} strokeWidth="2.2" filter={level >= 11 ? `url(#${id}-shadow)` : undefined}>
        <CutoutShape type={piece.type} />
      </g>
      <CutoutDetails type={piece.type} color={level === 12 ? '#211300' : detail} />
      {level === 12 ? <path d="M30 100 Q50 105 70 100" stroke="#fff0bd" strokeWidth="1.5" fill="none" opacity=".8" /> : null}
    </svg>
  );
};

const PieceView: React.FC<{piece: Piece; x: number; y: number; opacity: number; level: number; scale: number; moving: boolean; magnusImage: string | null}> = ({piece, x, y, opacity, level, scale, moving, magnusImage}) => {
  const content = level === 0
    ? <StickPiece color={piece.color} />
    : level === 1
      ? <PixelPiece color={piece.color} type={piece.type} fine={false} />
      : level === 2
        ? <PixelPiece color={piece.color} type={piece.type} fine />
        : level >= 10
          ? <RealPiece piece={piece} level={level} magnusImage={magnusImage} />
          : <span className={`classic-piece level-${level} ${piece.color}`}>{glyphs[piece.color][piece.type]}</span>;
  return <div className={`piece ${moving ? 'moving' : ''}`} style={{left: `${x * 12.5}%`, top: `${y * 12.5}%`, opacity, transform: `scale(${scale})`}}>{content}</div>;
};

const ChessBoard: React.FC<{moveIndex: number; moveProgress: number; level: number; upgradeFlash: number; magnusImage: string | null}> = ({moveIndex, moveProgress, level, upgradeFlash, magnusImage}) => {
  const move = gameMoves[Math.min(moveIndex, gameMoves.length - 1)];
  const before = boardStates[Math.min(moveIndex, gameMoves.length)];
  const after = boardStates[Math.min(moveIndex + 1, gameMoves.length)];
  const isBeyondGame = moveIndex >= gameMoves.length;
  const from = move ? move.uci.slice(0, 2) : '';
  const to = move ? move.uci.slice(2, 4) : '';
  const mover = before.find((piece) => piece.square === from && piece.color === move?.color);
  const moveT = interpolate(moveProgress, [0, 0.13, 0.76, 1], [0, 0, 1, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const castling = mover?.type === 'k' && Math.abs(files.indexOf(to[0]) - files.indexOf(from[0])) === 2;
  const shown = isBeyondGame ? after : before;
  return (
    <div className="board-wrap" style={{'--upgrade-flash': upgradeFlash} as React.CSSProperties}>
      <div className="chess-board">
        <div className="squares">{Array.from({length: 64}).map((_, i) => <span key={i} className={(i % 8 + Math.floor(i / 8)) % 2 === 0 ? 'light' : 'dark'} />)}</div>
        <div className="coordinates files">{files.split('').map((f) => <b key={f}>{f}</b>)}</div>
        <div className="coordinates ranks">{['8', '7', '6', '5', '4', '3', '2', '1'].map((r) => <b key={r}>{r}</b>)}</div>
        {!isBeyondGame ? <div className="last-square" style={{left: `${squarePos(to || 'a1').x * 12.5}%`, top: `${squarePos(to || 'a1').y * 12.5}%`, opacity: .18 + moveProgress * .28}} /> : null}
        <div className="pieces-layer">
          {shown.map((piece) => {
            const pos = squarePos(piece.square);
            let x = pos.x;
            let y = pos.y;
            let opacity = 1;
            let isMoving = false;
            if (!isBeyondGame && mover && piece.id === mover.id) {
              const target = squarePos(to);
              x = interpolate(moveT, [0, 1], [pos.x, target.x]);
              y = interpolate(moveT, [0, 1], [pos.y, target.y]);
              isMoving = true;
            }
            if (!isBeyondGame && move?.isCapture && piece.square === to && piece.color !== move.color) {
              opacity = interpolate(moveProgress, [0, .36, .56], [1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
            }
            if (!isBeyondGame && castling && piece.type === 'r' && piece.color === move.color && piece.square === `${to[0] === 'g' ? 'h' : 'a'}${from[1]}`) {
              const rookTarget = squarePos(`${to[0] === 'g' ? 'f' : 'd'}${from[1]}`);
              x = interpolate(moveT, [0, 1], [pos.x, rookTarget.x]);
              y = interpolate(moveT, [0, 1], [pos.y, rookTarget.y]);
              isMoving = true;
            }
            return <PieceView key={piece.id} piece={piece} x={x} y={y} opacity={opacity} level={level} scale={1 + (isMoving ? Math.sin(moveT * Math.PI) * .085 : 0) + upgradeFlash * .05} moving={isMoving} magnusImage={magnusImage} />;
          })}
        </div>
      </div>
    </div>
  );
};

const AudioDesign: React.FC = () => (
  <>
    {narrationChunks.map((chunk, index) => <Sequence from={chunk.from} key={`narration-${index}`}><Audio src={staticFile(`audio/narration-${index + 1}.mp3`)} volume={.82} /></Sequence>)}
    {gameMoves.map((move, index) => {
      const moveStart = INTRO_FRAMES + moveStarts[index];
      return <React.Fragment key={`sfx-${index}`}>
        <Sequence from={moveStart + (move.isCapture ? 47 : 30)}><Audio src={staticFile(`audio/${move.isCapture ? 'chesscom-capture.mp3' : 'chesscom-move.mp3'}`)} volume={1} /></Sequence>
        {move.san.includes('+') ? <Sequence from={moveStart + 70}><Audio src={staticFile('audio/chesscom-check.mp3')} volume={.9} /></Sequence> : null}
        {move.color === 'white' && move.isCapture ? <Sequence from={moveStart + 60}><Audio src={staticFile('audio/upgrade.wav')} volume={.72} /></Sequence> : null}
      </React.Fragment>;
    })}
    <Sequence from={INTRO_FRAMES + moveStarts[gameMoves.length - 1] + 54}><Audio src={staticFile('audio/checkmate.wav')} volume={1} /></Sequence>
  </>
);

const captureCountAt = (moveIndex: number, moveProgress: number) => whiteCaptureMoveIndexes.filter((index) => index < moveIndex || (index === moveIndex && moveProgress >= .58)).length;

export const CaptureToGoat: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [magnusImage, setMagnusImage] = useState<string | null>(null);
  const gameFrame = frame - INTRO_FRAMES;
  const moveIndex = gameFrame < 0
    ? 0
    : moveStarts.findIndex((start, index) => gameFrame < start + moveDurations[index]);
  const activeMoveIndex = moveIndex === -1 ? gameMoves.length : moveIndex;
  const localFrame = activeMoveIndex >= gameMoves.length || gameFrame < 0 ? 0 : gameFrame - moveStarts[activeMoveIndex];
  const moveProgress = spring({frame: localFrame, fps, config: {damping: 17, mass: .85, stiffness: 105}});
  const ending = frame >= INTRO_FRAMES + GAME_FRAMES;
  const captures = captureCountAt(activeMoveIndex, moveProgress);
  const level = ending ? 12 : Math.min(captures, 11);
  const currentMove = gameMoves[Math.min(activeMoveIndex, gameMoves.length - 1)];
  const captureNow = !ending && currentMove?.color === 'white' && currentMove.isCapture;
  const upgradeFlash = captureNow ? interpolate(moveProgress, [.46, .63, 1], [0, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 0;
  const introOpacity = interpolate(frame, [0, 30, INTRO_FRAMES - 50, INTRO_FRAMES], [1, 1, 1, 0], {extrapolateRight: 'clamp'});
  const endOpacity = ending ? interpolate(frame - (INTRO_FRAMES + GAME_FRAMES), [0, 32, 105], [0, 1, 1], {extrapolateRight: 'clamp'}) : 0;
  const recentMoves = useMemo(() => gameMoves.slice(Math.max(0, activeMoveIndex - 3), Math.min(gameMoves.length, activeMoveIndex + 1)), [activeMoveIndex]);
  const isRendering = getRemotionEnvironment().isRendering;
  const onUpload: React.ChangeEventHandler<HTMLInputElement> = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => setMagnusImage(String(reader.result));
    reader.readAsDataURL(file);
  };

  return <AbsoluteFill className="video-stage">
    <AudioDesign />
    <div className="casual-title">CHESS, BUT MY PIECES UPGRADE</div>
    <div className="play-area">
      <div className="board-column">
        <ChessBoard moveIndex={activeMoveIndex} moveProgress={moveProgress} level={level} upgradeFlash={upgradeFlash} magnusImage={magnusImage} />
        <div className="turn-strip"><span>{currentMove?.color === 'white' ? 'MY MOVE' : 'OPPONENT MOVE'}</span><strong>{ending ? '54. Rh6#' : `${currentMove.moveNumber}${currentMove.color === 'white' ? '.' : '...'} ${currentMove.san}`}</strong><em>{captureNow ? 'CAPTURE!' : currentMove?.san.includes('+') ? 'CHECK!' : ''}</em></div>
      </div>
      <aside className="fun-sidebar">
        <div className="goal-note"><span>THE PLAN</span><b>1. WIN THE GAME</b><b>2. UPGRADE THE PIECES</b></div>
        <div className="level-note"><small>GRAPHICS LEVEL</small><strong>{level + 1}<i>/13</i></strong><b>{levelNames[level]}</b><div className="simple-meter">{levelNames.map((name, i) => <i key={name} className={i <= level ? 'on' : ''} />)}</div></div>
        <div className="moves-note"><small>LAST MOVES</small>{recentMoves.map((move) => <p key={`${move.moveNumber}-${move.color}`} className={move === currentMove && !ending ? 'now' : ''}><span>{move.moveNumber}{move.color === 'white' ? '.' : '...'}</span>{move.san}</p>)}</div>
        <div className="tiny-rule">Black is playing safe.<br />I have to force every capture.</div>
        {level === 12 && !isRendering ? <label className="magnus-upload"><input type="file" accept="image/*" onChange={onUpload} /><span>{magnusImage ? 'PHOTO WRAP ON' : 'UPLOAD MAGNUS PHOTO'}</span></label> : null}
      </aside>
    </div>
    {captureNow ? <div className="capture-pop" style={{opacity: upgradeFlash}}>CAPTURE = LEVEL UP!</div> : null}
    <div className="intro-card" style={{opacity: introOpacity}}><div className="intro-top">HEY GUYS, TODAY I AM PLAYING CHESS...</div><h1>BUT EVERY CAPTURE<br />UPGRADES MY PIECES</h1><p>Right now, I only have random black and white sticks.</p><div className="intro-goal">WIN THE GAME · FORCE CAPTURES · DO NOT GET CONFUSED</div></div>
    <div className="ending-card" style={{opacity: endOpacity}}><div>CHECKMATE!</div><strong>54. Rh6#</strong><p>FINAL UPGRADE: MAGNUS PHOTO WRAP</p><small>{magnusImage ? 'PHOTO APPLIED' : 'GOLD PLACEHOLDER · UPLOAD A PHOTO IN PREVIEW'}</small></div>
  </AbsoluteFill>;
};
