import React, {useMemo} from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Sequence,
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

const FPS = 30;
const INTRO_FRAMES = 360;
const MOVE_FRAMES = 90;
const OUTRO_FRAMES = 330;
export const TOTAL_FRAMES = INTRO_FRAMES + gameMoves.length * MOVE_FRAMES + OUTRO_FRAMES;

const glyphs: Record<ChessColor, Record<PieceType, string>> = {
  white: {k: '♔', q: '♕', r: '♖', b: '♗', n: '♘', p: '♙'},
  black: {k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟'},
};

const files = 'abcdefgh';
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

const squarePos = (square: string) => {
  const file = files.indexOf(square[0]);
  const rank = Number(square[1]) - 1;
  return {x: file, y: 7 - rank};
};

const applyMove = (pieces: Piece[], move: GameMove): Piece[] => {
  const from = move.uci.slice(0, 2);
  const to = move.uci.slice(2, 4);
  const next = pieces.filter((piece) => piece.square !== to || piece.color === move.color).map((piece) => ({...piece}));
  const mover = next.find((piece) => piece.square === from && piece.color === move.color);
  if (!mover) return next;
  mover.square = to;

  // The game includes kingside castling for both sides. Move the rook with the king.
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

const Square: React.FC<{file: number; rank: number}> = ({file, rank}) => {
  const isLight = (file + rank) % 2 === 0;
  return <div className={`square ${isLight ? 'light' : 'dark'}`} />;
};

const PieceView: React.FC<{
  piece: Piece;
  x: number;
  y: number;
  opacity: number;
  level: number;
  scale: number;
  moving: boolean;
}> = ({piece, x, y, opacity, level, scale, moving}) => {
  const size = 12.5;
  const className = `piece ${piece.color} level-${level} ${moving ? 'moving' : ''}`;
  return (
    <div
      className={className}
      style={{
        left: `${x * size}%`,
        top: `${y * size}%`,
        opacity,
        transform: `scale(${scale})`,
      }}
    >
      {glyphs[piece.color][piece.type]}
    </div>
  );
};

const ChessBoard: React.FC<{moveIndex: number; moveProgress: number; level: number; upgradeFlash: number}> = ({
  moveIndex,
  moveProgress,
  level,
  upgradeFlash,
}) => {
  const move = gameMoves[Math.min(moveIndex, gameMoves.length - 1)];
  const before = boardStates[Math.min(moveIndex, gameMoves.length)];
  const after = boardStates[Math.min(moveIndex + 1, gameMoves.length)];
  const isBeyondGame = moveIndex >= gameMoves.length;
  const from = move ? move.uci.slice(0, 2) : '';
  const to = move ? move.uci.slice(2, 4) : '';
  const moverBefore = before.find((piece) => piece.square === from && piece.color === move?.color);
  const t = interpolate(moveProgress, [0, 0.08, 0.78, 1], [0, 0, 1, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const castling = moverBefore?.type === 'k' && Math.abs(files.indexOf(to[0]) - files.indexOf(from[0])) === 2;

  const movingPieces = isBeyondGame
    ? after
    : before.map((piece) => {
        if (piece.id === moverBefore?.id) return piece;
        return piece;
      });

  return (
    <div className="board-shell">
      <div className="board-glow" style={{opacity: 0.15 + upgradeFlash * 0.85}} />
      <div className="board">
        <div className="squares">
          {Array.from({length: 64}).map((_, index) => <Square key={index} file={index % 8} rank={Math.floor(index / 8)} />)}
        </div>
        <div className="coords files">{files.split('').map((file) => <span key={file}>{file}</span>)}</div>
        <div className="coords ranks">{['8','7','6','5','4','3','2','1'].map((rank) => <span key={rank}>{rank}</span>)}</div>
        <div className="pieces-layer">
          {movingPieces.map((piece) => {
            const base = squarePos(piece.square);
            let x = base.x;
            let y = base.y;
            let opacity = 1;
            let isMoving = false;
            if (!isBeyondGame && moverBefore && piece.id === moverBefore.id) {
              const target = squarePos(to);
              x = interpolate(t, [0, 1], [base.x, target.x]);
              y = interpolate(t, [0, 1], [base.y, target.y]);
              isMoving = true;
            }
            if (!isBeyondGame && move?.isCapture && piece.square === to && piece.color !== move.color) {
              opacity = interpolate(moveProgress, [0, 0.38, 0.56], [1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
            }
            if (!isBeyondGame && castling && piece.type === 'r' && piece.color === move.color && piece.square === `${to[0] === 'g' ? 'h' : 'a'}${from[1]}`) {
              const rookTarget = squarePos(`${to[0] === 'g' ? 'f' : 'd'}${from[1]}`);
              x = interpolate(t, [0, 1], [base.x, rookTarget.x]);
              y = interpolate(t, [0, 1], [base.y, rookTarget.y]);
              isMoving = true;
            }
            const scale = 1 + (isMoving ? Math.sin(t * Math.PI) * 0.09 : 0) + upgradeFlash * 0.06;
            return <PieceView key={piece.id} piece={piece} x={x} y={y} opacity={opacity} level={level} scale={scale} moving={isMoving} />;
          })}
        </div>
        <div className="last-move" style={{left: `${squarePos(to || 'a1').x * 12.5}%`, top: `${squarePos(to || 'a1').y * 12.5}%`, opacity: isBeyondGame ? 0 : 0.2 + moveProgress * 0.45}} />
      </div>
    </div>
  );
};

const AudioDesign: React.FC = () => (
  <>
    {narrationChunks.map((chunk, index) => (
      <Sequence from={chunk.from} key={`narration-${index}`}>
        <Audio src={staticFile(`audio/narration-${index + 1}.mp3`)} volume={0.94} />
      </Sequence>
    ))}
    {gameMoves.map((move, index) => {
      const frame = INTRO_FRAMES + index * MOVE_FRAMES + 22;
      const capture = move.isCapture;
      return (
        <React.Fragment key={`sfx-${index}`}>
          <Sequence from={frame}><Audio src={staticFile(`audio/${capture ? 'capture' : 'move'}.wav`)} volume={capture ? 0.62 : 0.24} /></Sequence>
          {move.color === 'white' && capture ? (
            <Sequence from={frame + 15}><Audio src={staticFile('audio/upgrade.wav')} volume={0.48} /></Sequence>
          ) : null}
        </React.Fragment>
      );
    })}
    <Sequence from={INTRO_FRAMES + (gameMoves.length - 1) * MOVE_FRAMES + 47}>
      <Audio src={staticFile('audio/checkmate.wav')} volume={0.7} />
    </Sequence>
  </>
);

const captureCountAt = (moveIndex: number, moveProgress: number) => {
  return whiteCaptureMoveIndexes.filter((index) => index < moveIndex || (index === moveIndex && moveProgress >= 0.55)).length;
};

export const CaptureToGoat: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const gameFrame = frame - INTRO_FRAMES;
  const rawMoveIndex = gameFrame < 0 ? 0 : Math.floor(gameFrame / MOVE_FRAMES);
  const moveIndex = Math.min(rawMoveIndex, gameMoves.length);
  const localFrame = gameFrame < 0 ? 0 : gameFrame % MOVE_FRAMES;
  const moveProgress = spring({frame: localFrame, fps, config: {damping: 18, mass: 0.8, stiffness: 110}});
  const ending = frame >= INTRO_FRAMES + gameMoves.length * MOVE_FRAMES;
  const captureCount = captureCountAt(moveIndex, moveProgress);
  const level = ending ? 12 : Math.min(captureCount, 11);
  const currentMove = gameMoves[Math.min(moveIndex, gameMoves.length - 1)];
  const isWhiteCapture = !ending && currentMove?.color === 'white' && currentMove.isCapture;
  const upgradeFlash = isWhiteCapture
    ? interpolate(moveProgress, [0.45, 0.62, 1], [0, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})
    : 0;
  const introOpacity = interpolate(frame, [0, 25, INTRO_FRAMES - 45, INTRO_FRAMES], [1, 1, 1, 0], {extrapolateRight: 'clamp'});
  const endOpacity = ending ? interpolate(frame - (INTRO_FRAMES + gameMoves.length * MOVE_FRAMES), [0, 35, OUTRO_FRAMES - 45], [0, 1, 1], {extrapolateRight: 'clamp'}) : 0;
  const moveLabel = ending ? '54. Rh6#' : `${currentMove.moveNumber}${currentMove.color === 'black' ? '...' : '.'} ${currentMove.san}`;
  const activeCaptureName = isWhiteCapture ? `CAPTURE + UPGRADE ${Math.min(captureCount, 11)} / 11` : null;

  const recentMoves = useMemo(() => {
    const start = Math.max(0, moveIndex - 6);
    return gameMoves.slice(start, Math.min(gameMoves.length, moveIndex + 1));
  }, [moveIndex]);

  return (
    <AbsoluteFill className="stage">
      <AbsoluteFill className="ambient-grid" />
      <AudioDesign />
      <div className="topbar">
        <div className="brand"><span className="dot" /> CAPTURE = REALISM</div>
        <div className="meta">1080P · 30 FPS · PETROV KING HUNT</div>
      </div>
      <div className="content">
        <section className="left-zone">
          <ChessBoard moveIndex={moveIndex} moveProgress={moveProgress} level={level} upgradeFlash={upgradeFlash} />
          <div className="status-row">
            <span className="white-chip">YOU · WHITE</span>
            <span className="versus">VS</span>
            <span className="black-chip">BLACK</span>
            <span className="live-dot">LIVE GAME</span>
          </div>
        </section>
        <aside className="sidebar">
          <div className="level-card">
            <div className="eyebrow">CURRENT REALISM LEVEL</div>
            <div className="level-number">{String(level + 1).padStart(2, '0')}<span>/13</span></div>
            <div className="level-name">{levelNames[level]}</div>
            <div className="level-bar">
              {levelNames.map((name, index) => <span key={name} className={index <= level ? 'filled' : ''} />)}
            </div>
          </div>
          <div className={`move-card ${isWhiteCapture ? 'capture-card' : ''}`}>
            <div className="eyebrow">NOW PLAYING</div>
            <div className="move-label">{moveLabel}</div>
            <div className="move-subtitle">{currentMove?.color === 'white' ? 'YOUR MOVE' : 'BLACK RESPONDS'}</div>
          </div>
          <div className="log-card">
            <div className="eyebrow">GAME LOG</div>
            {recentMoves.map((move, i) => {
              const index = Math.max(0, moveIndex - 6) + i;
              return <div className={`log-line ${index === moveIndex && !ending ? 'active' : ''}`} key={`${index}-${move.san}`}><span>{move.moveNumber}{move.color === 'white' ? '.' : '...'}</span><b>{move.san}</b></div>;
            })}
          </div>
          <div className="rule-card">
            <span>RULE</span>
            <p>Every White capture makes the entire army more real.</p>
          </div>
        </aside>
      </div>
      {activeCaptureName ? <div className="upgrade-banner" style={{opacity: upgradeFlash}}><span>✦</span>{activeCaptureName}<span>✦</span></div> : null}
      <div className="intro" style={{opacity: introOpacity}}>
        <div className="intro-kicker">ONE GAME. ELEVEN CAPTURES. THIRTEEN LEVELS.</div>
        <h1>CAPTURE<br /><i>=</i> REALISM</h1>
        <p>Every piece we take upgrades the whole army.</p>
        <div className="intro-rule">WIN CONDITION: CHECKMATE + MAGNUS GOAT WRAP</div>
      </div>
      <div className="ending" style={{opacity: endOpacity}}>
        <div className="mate-stamp">CHECKMATE</div>
        <div className="end-copy">54. Rh6# <span>·</span> WE WON</div>
        <div className="goat-caption">ALL REMAINING PIECES: MAGNUS CARLSEN GOAT WRAP UNLOCKED</div>
      </div>
    </AbsoluteFill>
  );
};
