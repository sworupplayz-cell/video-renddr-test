import React from 'react';
import { VisualKind } from './timeline';

type Props = { kind: VisualKind; progress: number; accent: string; seed: string };

const DotField: React.FC<{ accent: string }> = ({ accent }) => (
  <g opacity="0.48">
    {Array.from({ length: 38 }, (_, i) => {
      const x = (i * 173 + 29) % 880 + 20;
      const y = (i * 97 + 17) % 600 + 20;
      const r = i % 7 === 0 ? 2.4 : 1.15;
      return <circle key={i} cx={x} cy={y} r={r} fill={accent} opacity={0.28 + (i % 4) * 0.12} />;
    })}
  </g>
);

const FacelessFigure: React.FC<{ x: number; y: number; scale?: number; fill?: string; accent?: string }> = ({ x, y, scale = 1, fill = '#05070c', accent = '#69c9d5' }) => (
  <g transform={`translate(${x} ${y}) scale(${scale})`}>
    {/* A back-facing, deliberately unidentifiable cutout. No eyes or facial detail. */}
    <path d="M-64 185 Q-60 117 -28 97 L-31 47 Q-29 8 0 3 Q31 8 33 47 L29 97 Q64 119 68 185 Z" fill={fill} stroke={accent} strokeWidth="3" />
    <path d="M-34 106 L0 145 L34 106" fill="none" stroke={accent} strokeWidth="2" opacity="0.62" />
    <path d="M-48 172 L-55 230 M48 172 L55 230" stroke={fill} strokeWidth="21" strokeLinecap="round" />
  </g>
);

const SmallPanel: React.FC<{ x: number; y: number; w: number; h: number; rotate?: number; accent: string; children?: React.ReactNode }> = ({ x, y, w, h, rotate = 0, accent, children }) => (
  <g transform={`translate(${x} ${y}) rotate(${rotate})`}>
    <rect x="0" y="0" width={w} height={h} rx="8" fill="#111725" stroke={accent} strokeWidth="2" />
    <path d={`M14 ${h - 14} H${w - 14}`} stroke={accent} strokeWidth="1" opacity="0.38" />
    {children}
  </g>
);

export const Artwork: React.FC<Props> = ({ kind, progress, accent, seed }) => {
  const drift = Math.sin(progress * Math.PI * 2) * 9;
  const lift = Math.sin(progress * Math.PI) * 13;
  const id = seed.replace(/[^a-z0-9-]/gi, '');
  const glow = `halo-${id}`;
  const blur = `soft-${id}`;

  return (
    <svg viewBox="0 0 920 640" width="100%" height="100%" aria-hidden="true" preserveAspectRatio="xMidYMid meet">
      <defs>
        <radialGradient id={glow} cx="50%" cy="44%" r="68%">
          <stop offset="0%" stopColor={accent} stopOpacity="0.22" />
          <stop offset="100%" stopColor="#090d16" stopOpacity="0" />
        </radialGradient>
        <filter id={blur} x="-60%" y="-60%" width="220%" height="220%">
          <feGaussianBlur stdDeviation="22" />
        </filter>
        <pattern id={`grid-${id}`} width="48" height="48" patternUnits="userSpaceOnUse">
          <path d="M48 0H0V48" fill="none" stroke="#d6dfeb" strokeOpacity="0.04" strokeWidth="1" />
        </pattern>
        <linearGradient id={`metal-${id}`} x1="0" x2="1" y1="0" y2="1">
          <stop offset="0" stopColor="#f8f0db" />
          <stop offset="0.5" stopColor="#8d96a7" />
          <stop offset="1" stopColor="#2c3545" />
        </linearGradient>
      </defs>
      <rect width="920" height="640" fill="#0b101c" />
      <rect width="920" height="640" fill={`url(#grid-${id})`} />
      <ellipse cx="460" cy="290" rx="390" ry="278" fill={`url(#${glow})`} />
      <DotField accent={accent} />

      {kind === 'powers' && (
        <g transform={`translate(${drift} ${lift})`}>
          <circle cx="315" cy="303" r="178" fill={accent} opacity="0.14" filter={`url(#${blur})`} />
          <circle cx="315" cy="303" r="125" fill="#05060b" stroke="#9b9af9" strokeWidth="4" />
          <circle cx="315" cy="303" r="104" fill="none" stroke="#c3c2ff" strokeOpacity="0.45" strokeWidth="2" strokeDasharray="8 13" />
          <path d="M269 221 Q318 205 352 251 Q378 289 343 334 Q315 374 264 350 Q225 331 236 280 Q242 246 269 221Z" fill="#0d1020" stroke="#8c88f3" strokeWidth="3" />
          <circle cx="637" cy="303" r="132" fill="#f2e7cd" opacity="0.14" filter={`url(#${blur})`} />
          <circle cx="637" cy="303" r="103" fill="#d6d6d1" stroke="#f7ecd7" strokeWidth="4" />
          <path d="M610 203 L624 271 L590 308 L650 329 L622 401 M647 203 L628 267 L688 291 L650 331 L672 390" fill="none" stroke="#343943" strokeWidth="5" />
          <path d="M441 303 H510" stroke={accent} strokeWidth="4" strokeDasharray="8 10" />
          <path d="M493 287 L513 303 L493 319" fill="none" stroke={accent} strokeWidth="4" />
          <text x="315" y="492" textAnchor="middle" fill="#d8d4ff" fontSize="21" fontWeight="900" letterSpacing="4">DARKNESS</text>
          <text x="637" y="492" textAnchor="middle" fill="#f5e8ce" fontSize="21" fontWeight="900" letterSpacing="4">QUAKE</text>
        </g>
      )}

      {kind === 'veil' && (
        <g transform={`translate(${drift * 0.5} ${lift * 0.25})`}>
          <path d="M92 450 Q210 405 348 438 T637 432 T856 451" fill="none" stroke="#516174" strokeWidth="3" opacity="0.35" />
          <path d="M72 490 Q216 456 372 488 T690 478 T900 495" fill="none" stroke="#516174" strokeWidth="2" opacity="0.26" />
          <path d="M242 435 L291 343 L355 318 L440 341 L510 321 L591 360 L656 440Z" fill="#080a10" stroke="#6f7884" strokeWidth="3" />
          <path d="M284 354 Q342 292 407 284 Q468 276 530 316 L626 431 Q556 464 445 441 Q341 470 243 429Z" fill="#05060b" stroke={accent} strokeWidth="4" />
          <path d="M317 359 Q411 400 510 333 M365 302 Q397 354 389 441 M514 322 Q487 377 552 443" fill="none" stroke="#39404a" strokeWidth="4" opacity="0.8" />
          <FacelessFigure x={195} y={271} scale={0.72} fill="#030408" accent="#5f6878" />
          <FacelessFigure x={719} y={266} scale={0.75} fill="#030408" accent="#5f6878" />
          <rect x="70" y="503" width="780" height="2" fill={accent} opacity="0.58" />
          <circle cx="444" cy="434" r="8" fill={accent} />
        </g>
      )}

      {kind === 'fruits' && (
        <g transform={`translate(${drift} ${lift})`}>
          <ellipse cx="295" cy="405" rx="170" ry="19" fill="#03050a" opacity="0.75" />
          <ellipse cx="630" cy="405" rx="170" ry="19" fill="#03050a" opacity="0.75" />
          <circle cx="293" cy="298" r="132" fill="#070812" stroke="#8c88f3" strokeWidth="3" />
          <path d="M293 173 C323 201 355 204 370 239 C396 293 369 367 293 402 C217 367 190 293 216 239 C232 204 263 201 293 173Z" fill="#111327" stroke="#a8a4ff" strokeWidth="4" />
          <path d="M255 217 Q299 266 260 312 Q241 337 258 362 M333 224 Q293 268 330 311 Q350 335 328 368" fill="none" stroke="#7370c9" strokeWidth="4" />
          <circle cx="626" cy="298" r="132" fill="#eee4d0" opacity="0.13" filter={`url(#${blur})`} />
          <path d="M626 177 C657 202 685 205 702 239 C730 294 700 367 626 402 C551 367 523 294 550 239 C567 205 596 202 626 177Z" fill="#c5c5bd" stroke="#f6ecd6" strokeWidth="4" />
          <path d="M590 203 L609 262 L571 300 L638 324 L612 389 M651 207 L628 262 L690 289 L638 324 L669 374" fill="none" stroke="#4a515d" strokeWidth="5" />
          <path d="M293 180 Q296 146 326 133 M626 184 Q627 150 657 139" fill="none" stroke="#9d8b61" strokeWidth="9" strokeLinecap="round" />
          <text x="293" y="483" textAnchor="middle" fill="#d6d2ff" fontSize="20" fontWeight="900" letterSpacing="3">YAMI YAMI</text>
          <text x="626" y="483" textAnchor="middle" fill="#f6ead0" fontSize="20" fontWeight="900" letterSpacing="3">GURA GURA</text>
        </g>
      )}

      {kind === 'triad' && (
        <g transform={`translate(${drift} ${lift})`}>
          <path d="M460 112 L693 455 H227 Z" fill="none" stroke={accent} strokeWidth="3" strokeDasharray="9 10" opacity="0.75" />
          {[{ x: 460, y: 152 }, { x: 692, y: 455 }, { x: 228, y: 455 }].map((n, i) => (
            <g key={i}>
              <circle cx={n.x} cy={n.y} r="88" fill={accent} opacity="0.14" filter={`url(#${blur})`} />
              <circle cx={n.x} cy={n.y} r="64" fill="#0a0e18" stroke="#d5d9e2" strokeWidth="3" />
              <circle cx={n.x} cy={n.y} r="37" fill="#030509" stroke={accent} strokeWidth="2" />
              <circle cx={n.x} cy={n.y} r="8" fill={accent} />
            </g>
          ))}
          <text x="460" y="336" textAnchor="middle" fill="#f0e7d7" fontSize="25" fontWeight="900" letterSpacing="6">THREE?</text>
          <text x="460" y="376" textAnchor="middle" fill="#b2bdcb" fontSize="16" letterSpacing="4">A PATTERN, NOT PROOF</text>
        </g>
      )}

      {kind === 'crew' && (
        <g transform={`translate(${drift} ${lift})`}>
          <path d="M115 431 Q300 408 474 430 T809 424" fill="none" stroke="#7791a0" strokeWidth="3" opacity="0.6" />
          <path d="M165 460 L743 460 L672 531 L250 531Z" fill="#070a11" stroke={accent} strokeWidth="3" />
          <path d="M455 133 V443 M460 152 L665 337 H460Z M439 199 L269 338 H439Z" fill="#151b26" stroke="#a5b5bd" strokeWidth="3" />
          <path d="M455 147 L455 436" stroke={accent} strokeWidth="4" />
          <FacelessFigure x={336} y={264} scale={0.64} fill="#05070c" accent="#97a5b2" />
          <FacelessFigure x={494} y={229} scale={0.82} fill="#05070c" accent={accent} />
          <FacelessFigure x={628} y={276} scale={0.59} fill="#05070c" accent="#97a5b2" />
          <text x="465" y="576" textAnchor="middle" fill="#e5ddcf" fontSize="18" fontWeight="900" letterSpacing="5">A CREW IS STILL “THEY”</text>
        </g>
      )}

      {kind === 'cerberus' && (
        <g transform={`translate(${drift} ${lift})`}>
          <circle cx="450" cy="330" r="205" fill={accent} opacity="0.12" filter={`url(#${blur})`} />
          <path d="M203 448 L710 448 L663 500 L252 500Z" fill="#05070c" stroke="#475160" strokeWidth="3" />
          <path d="M360 427 L482 302 L536 341 L609 265 L651 313 L583 414 L510 434Z" fill="#0b0f18" stroke="#aeb3bd" strokeWidth="4" />
          <path d="M385 423 L340 345 L366 259 L412 223 L455 272 L449 350 M500 354 L507 250 L556 192 L599 230 L586 327 M603 399 L635 318 L692 280 L727 321 L695 407" fill="#070a11" stroke={accent} strokeWidth="4" />
          <path d="M351 269 L329 219 L379 243 M551 200 L548 145 L596 189 M688 289 L723 244 L736 307" fill="#070a11" stroke="#aeb3bd" strokeWidth="3" />
          <path d="M234 150 L730 527" stroke={`url(#metal-${id})`} strokeWidth="13" strokeLinecap="round" />
          <path d="M224 142 L256 158 M725 514 L745 540" stroke="#f0e8d8" strokeWidth="6" strokeLinecap="round" />
          <text x="460" y="565" textAnchor="middle" fill="#e7e1d6" fontSize="18" fontWeight="900" letterSpacing="4">A MYTHIC SHADOW ≠ A REVEAL</text>
        </g>
      )}

      {kind === 'evidence' && (
        <g transform={`translate(${drift} ${lift})`}>
          <SmallPanel x={158} y={145} w={280} h={342} rotate={-4} accent={accent}>
            <text x="30" y="54" fill="#d6e0e8" fontSize="19" fontWeight="900" letterSpacing="3">THE RULE</text>
            <path d="M33 104 H244 M33 143 H206 M33 182 H233" stroke="#8491a1" strokeWidth="8" strokeLinecap="round" opacity="0.52" />
            <circle cx="141" cy="268" r="47" fill="#111a27" stroke="#df5a43" strokeWidth="3" />
            <path d="M120 247 L162 289 M162 247 L120 289" stroke="#df5a43" strokeWidth="7" strokeLinecap="round" />
          </SmallPanel>
          <SmallPanel x={488} y={184} w={280} h={342} rotate={4} accent="#69c9d5">
            <text x="30" y="54" fill="#d6e0e8" fontSize="19" fontWeight="900" letterSpacing="3">THE EXCEPTION</text>
            <path d="M33 104 H244 M33 143 H206 M33 182 H233" stroke="#8491a1" strokeWidth="8" strokeLinecap="round" opacity="0.52" />
            <circle cx="141" cy="268" r="47" fill="#111a27" stroke="#69c9d5" strokeWidth="3" />
            <path d="M118 270 L135 289 L167 248" fill="none" stroke="#69c9d5" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
          </SmallPanel>
          <path d="M442 319 H480" stroke={accent} strokeWidth="4" strokeDasharray="6 8" />
        </g>
      )}

      {kind === 'body' && (
        <g transform={`translate(${drift * 0.45} ${lift})`}>
          <circle cx="467" cy="293" r="230" fill={accent} opacity="0.13" filter={`url(#${blur})`} />
          <FacelessFigure x={460} y={120} scale={1.55} fill="#070a12" accent="#9babb7" />
          <circle cx="460" cy="350" r="50" fill={accent} opacity="0.18" filter={`url(#${blur})`} />
          <circle cx="460" cy="350" r="24" fill="#101926" stroke={accent} strokeWidth="4" />
          <circle cx="460" cy="350" r="8" fill="#f2e6c9" />
          {Array.from({ length: 9 }, (_, i) => {
            const a = (i / 9) * Math.PI * 2 + progress * 0.7;
            const x = 460 + Math.cos(a) * 115;
            const y = 350 + Math.sin(a) * 150;
            return <path key={i} d={`M460 350 L${x} ${y}`} stroke={accent} strokeWidth="2" opacity="0.35" />;
          })}
          <path d="M240 540 H685" stroke={accent} strokeWidth="2" opacity="0.56" />
          <text x="460" y="582" textAnchor="middle" fill="#e5e1d6" fontSize="20" fontWeight="900" letterSpacing="6">BODY / ATYPICAL</text>
        </g>
      )}

      {kind === 'lineage' && (
        <g transform={`translate(${drift} ${lift})`}>
          <path d="M460 278 V349" fill="none" stroke={accent} strokeWidth="4" />
          <circle cx="460" cy="207" r="87" fill={accent} opacity="0.12" filter={`url(#${blur})`} />
          <circle cx="460" cy="207" r="66" fill="#0c111c" stroke={accent} strokeWidth="3" />
          <circle cx="460" cy="207" r="28" fill="#252d3b" stroke={accent} strokeWidth="2" />
          <path d="M440 207 H480 M460 187 V227" fill="none" stroke="#e5dfd2" strokeWidth="3" opacity="0.82" />
          <circle cx="460" cy="414" r="87" fill={accent} opacity="0.12" filter={`url(#${blur})`} />
          <circle cx="460" cy="414" r="66" fill="#0c111c" stroke="#b6c0ca" strokeWidth="3" />
          <circle cx="460" cy="414" r="28" fill="#252d3b" stroke="#b6c0ca" strokeWidth="2" />
          <path d="M440 414 H480 M460 394 V434" fill="none" stroke="#e5dfd2" strokeWidth="3" opacity="0.82" />
          <text x="460" y="116" textAnchor="middle" fill="#e5dfd2" fontSize="19" fontWeight="900" letterSpacing="4">DAVY D. XEBEC</text>
          <text x="460" y="522" textAnchor="middle" fill="#e5dfd2" fontSize="19" fontWeight="900" letterSpacing="3">MARSHALL D. TEACH</text>
          <text x="460" y="581" textAnchor="middle" fill="#c7ced5" fontSize="17" fontWeight="900" letterSpacing="4">BLOODLINE, NOT MECHANISM</text>
        </g>
      )}

      {kind === 'theory' && (
        <g transform={`translate(${drift} ${lift})`}>
          <SmallPanel x={92} y={213} w={260} h={230} rotate={-3} accent="#69c9d5">
            <circle cx="130" cy="116" r="48" fill="#05070c" stroke="#69c9d5" strokeWidth="3" />
            <circle cx="130" cy="116" r="20" fill="#69c9d5" opacity="0.7" />
            <text x="130" y="194" textAnchor="middle" fill="#e4edf0" fontSize="18" fontWeight="900" letterSpacing="3">BODY</text>
          </SmallPanel>
          <SmallPanel x={567} y={213} w={260} h={230} rotate={3} accent="#9b96f4">
            <circle cx="130" cy="116" r="48" fill="#05070c" stroke="#9b96f4" strokeWidth="3" />
            <path d="M113 100 Q151 81 157 116 Q150 143 109 131 Q88 116 113 100Z" fill="#15132e" stroke="#bcb8ff" strokeWidth="2" />
            <text x="130" y="194" textAnchor="middle" fill="#e4e0ff" fontSize="18" fontWeight="900" letterSpacing="3">DARKNESS</text>
          </SmallPanel>
          <path d="M380 323 H532" stroke={accent} strokeWidth="5" strokeDasharray="10 11" />
          <path d="M511 307 L535 323 L511 339" fill="none" stroke={accent} strokeWidth="5" />
          <text x="460" y="512" textAnchor="middle" fill="#f1e9d9" fontSize="19" fontWeight="900" letterSpacing="4">ONE POSSIBLE CHAIN</text>
        </g>
      )}

      {kind === 'lock' && (
        <g transform={`translate(${drift} ${lift})`}>
          <rect x="310" y="287" width="300" height="234" rx="22" fill="#0a101b" stroke={accent} strokeWidth="5" />
          <path d="M366 289 V226 C366 107 555 107 555 226 V289" fill="none" stroke="#c3cbd3" strokeWidth="19" strokeLinecap="round" />
          <circle cx="460" cy="386" r="39" fill="#05070c" stroke={accent} strokeWidth="4" />
          <path d="M460 386 V449" stroke={accent} strokeWidth="10" strokeLinecap="round" />
          <circle cx="710" cy="191" r="64" fill="#11132b" stroke="#a6a2f8" strokeWidth="4" />
          <path d="M673 191 H747 M710 154 V228" stroke="#d2d0ff" strokeWidth="3" opacity="0.82" />
          <path d="M653 228 Q586 242 553 306" fill="none" stroke="#a6a2f8" strokeWidth="4" strokeDasharray="8 12" />
          <text x="460" y="566" textAnchor="middle" fill="#e5e1d6" fontSize="20" fontWeight="900" letterSpacing="5">VESSEL / TOOL</text>
        </g>
      )}

      {kind === 'absorb' && (
        <g transform={`translate(${drift} ${lift})`}>
          <circle cx="461" cy="320" r="177" fill="#07070d" stroke="#9691f4" strokeWidth="3" />
          <circle cx="461" cy="320" r="144" fill="none" stroke="#5f5dc0" strokeWidth="2" strokeDasharray="14 11" transform={`rotate(${progress * 360} 461 320)`} />
          <path d="M460 172 C590 213 591 424 444 450 C347 468 299 368 348 284 C386 219 482 246 496 316 C507 372 435 397 403 354 C378 321 406 285 439 293" fill="none" stroke={accent} strokeWidth="10" strokeLinecap="round" />
          <circle cx="461" cy="320" r="25" fill="#080a13" stroke="#e0dafe" strokeWidth="3" />
          <rect x="154" y="156" width="142" height="72" rx="8" fill="#e9e3d6" transform="rotate(-11 225 192)" />
          <path d="M204 191 L246 187" stroke="#141923" strokeWidth="5" />
          <path d="M283 211 Q344 240 369 286" fill="none" stroke="#e9e3d6" strokeWidth="3" strokeDasharray="6 10" />
          <text x="460" y="554" textAnchor="middle" fill="#e5e1d6" fontSize="20" fontWeight="900" letterSpacing="4">ABSORB ≠ STORE</text>
        </g>
      )}

      {kind === 'board' && (
        <g transform={`translate(${drift} ${lift})`}>
          <SmallPanel x={112} y={155} w={317} h={340} rotate={-4} accent="#69c9d5">
            <text x="30" y="56" fill="#d9edf0" fontSize="21" fontWeight="900" letterSpacing="3">WHAT WE KNOW</text>
            {['Two powers', 'Odd body', 'Special lineage'].map((t, i) => (
              <g key={t} transform={`translate(34 ${113 + i * 62})`}>
                <circle cx="9" cy="0" r="9" fill={accent} />
                <path d="M4 0 L8 4 L15 -5" fill="none" stroke="#071018" strokeWidth="2.5" />
                <text x="31" y="7" fill="#d6dce0" fontSize="17" fontWeight="700">{t}</text>
              </g>
            ))}
          </SmallPanel>
          <SmallPanel x={493} y={178} w={317} h={340} rotate={4} accent="#df5a43">
            <text x="30" y="56" fill="#f2dcd7" fontSize="21" fontWeight="900" letterSpacing="3">WHAT WE DON’T</text>
            {['How it happened', 'What the body is', 'If it can happen again'].map((t, i) => (
              <g key={t} transform={`translate(34 ${113 + i * 62})`}>
                <circle cx="9" cy="0" r="9" fill="none" stroke="#df5a43" strokeWidth="3" />
                <text x="31" y="7" fill="#d6dce0" fontSize="17" fontWeight="700">{t}</text>
              </g>
            ))}
          </SmallPanel>
        </g>
      )}

      {kind === 'many' && (
        <g transform={`translate(${drift} ${lift})`}>
          <ellipse cx="460" cy="501" rx="322" ry="32" fill="#03050a" opacity="0.85" />
          <FacelessFigure x={340} y={178} scale={1.22} fill="#060910" accent="#8995a2" />
          <FacelessFigure x={463} y={152} scale={1.52} fill="#070a12" accent={accent} />
          <FacelessFigure x={586} y={181} scale={1.15} fill="#05070c" accent="#8995a2" />
          <path d="M225 184 C336 78 583 85 698 196" fill="none" stroke={accent} strokeWidth="3" strokeDasharray="9 11" opacity="0.74" />
          <text x="460" y="570" textAnchor="middle" fill="#e5e1d6" fontSize="20" fontWeight="900" letterSpacing="4">A POSSIBILITY ≠ A FACT</text>
        </g>
      )}

      {kind === 'signal' && (
        <g transform={`translate(${drift} ${lift})`}>
          <path d="M291 126 V511" stroke="#c3cbd2" strokeWidth="13" />
          <path d="M306 145 Q512 132 674 201 L654 335 Q484 278 306 301Z" fill="#0c111c" stroke={accent} strokeWidth="4" />
          {[{ x: 392, y: 218 }, { x: 490, y: 224 }, { x: 589, y: 244 }].map((p, i) => (
            <g key={i}>
              <circle cx={p.x} cy={p.y} r="38" fill={accent} opacity="0.12" filter={`url(#${blur})`} />
              <circle cx={p.x} cy={p.y} r="22" fill="#070a12" stroke="#ece4d6" strokeWidth="3" />
              <circle cx={p.x} cy={p.y} r="7" fill={accent} />
            </g>
          ))}
          <path d="M164 518 H760" stroke="#788493" strokeWidth="2" />
          <text x="460" y="571" textAnchor="middle" fill="#e5e1d6" fontSize="20" fontWeight="900" letterSpacing="4">SYMBOLS NEED CONTEXT</text>
        </g>
      )}

      {kind === 'balance' && (
        <g transform={`translate(${drift} ${lift})`}>
          <path d="M458 169 V449 M292 247 H628 M460 177 L283 247 M460 177 L637 247" stroke="#d8d3c8" strokeWidth="6" />
          <circle cx="460" cy="174" r="20" fill={accent} />
          <path d="M207 253 L278 253 L246 340 Q243 351 232 351 Q221 351 218 340Z" fill="#111926" stroke="#69c9d5" strokeWidth="3" />
          <path d="M642 253 L713 253 L681 340 Q678 351 667 351 Q656 351 653 340Z" fill="#111926" stroke="#9b96f4" strokeWidth="3" />
          <path d="M320 449 H600 L645 482 H274Z" fill="#171e2a" stroke="#7d8795" strokeWidth="3" />
          <circle cx="247" cy="270" r="31" fill="#05070c" stroke="#69c9d5" strokeWidth="3" />
          <circle cx="677" cy="270" r="31" fill="#05070c" stroke="#9b96f4" strokeWidth="3" />
          <text x="460" y="556" textAnchor="middle" fill="#e5e1d6" fontSize="20" fontWeight="900" letterSpacing="4">BODY + BLOODLINE</text>
        </g>
      )}

      {kind === 'question' && (
        <g transform={`translate(${drift} ${lift})`}>
          <circle cx="460" cy="310" r="230" fill={accent} opacity="0.13" filter={`url(#${blur})`} />
          <path d="M156 522 Q459 436 763 522" fill="none" stroke="#63707f" strokeWidth="3" />
          <path d="M200 500 L456 112 L714 500Z" fill="#101522" fillOpacity="0.45" stroke="#8893a0" strokeWidth="2" />
          <circle cx="460" cy="353" r="102" fill="#070a12" stroke={accent} strokeWidth="4" />
          <text x="460" y="390" textAnchor="middle" fill="#f0e8d9" fontSize="137" fontFamily="Archivo Black" fontWeight="900">?</text>
          <path d="M460 493 V548" stroke={accent} strokeWidth="4" strokeDasharray="7 11" />
          <text x="460" y="590" textAnchor="middle" fill="#d8dce1" fontSize="18" fontWeight="900" letterSpacing="5">THE CASE IS STILL OPEN</text>
        </g>
      )}

      {kind === 'end' && (
        <g transform={`translate(${drift * 0.4} ${lift * 0.35})`}>
          <circle cx="676" cy="186" r="70" fill="#e3b65f" opacity="0.13" filter={`url(#${blur})`} />
          <circle cx="676" cy="186" r="46" fill="#e2b65f" opacity="0.8" />
          <path d="M0 458 Q194 404 377 455 T920 447 V640 H0Z" fill="#060911" />
          <path d="M0 508 Q225 473 420 510 T920 497" fill="none" stroke="#6f7b88" strokeWidth="3" opacity="0.5" />
          <path d="M0 548 Q220 525 430 552 T920 540" fill="none" stroke={accent} strokeWidth="2" opacity="0.34" />
          <FacelessFigure x={450} y={250} scale={1.02} fill="#04060b" accent="#707b89" />
          <text x="462" y="586" textAnchor="middle" fill="#ece6d9" fontSize="21" fontWeight="900" letterSpacing="7">THEORY FILE · 001</text>
        </g>
      )}
    </svg>
  );
};
