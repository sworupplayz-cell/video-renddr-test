export type ChessColor = 'white' | 'black';

export type GameMove = {
  uci: string;
  san: string;
  isCapture: boolean;
  moveNumber: number;
  color: ChessColor;
};

export const gameMoves: GameMove[] = [
  {
    "uci": "e2e4",
    "san": "e4",
    "isCapture": false,
    "moveNumber": 1,
    "color": "white"
  },
  {
    "uci": "e7e5",
    "san": "e5",
    "isCapture": false,
    "moveNumber": 1,
    "color": "black"
  },
  {
    "uci": "g1f3",
    "san": "Nf3",
    "isCapture": false,
    "moveNumber": 2,
    "color": "white"
  },
  {
    "uci": "g8f6",
    "san": "Nf6",
    "isCapture": false,
    "moveNumber": 2,
    "color": "black"
  },
  {
    "uci": "d2d4",
    "san": "d4",
    "isCapture": false,
    "moveNumber": 3,
    "color": "white"
  },
  {
    "uci": "e5d4",
    "san": "exd4",
    "isCapture": true,
    "moveNumber": 3,
    "color": "black"
  },
  {
    "uci": "e4e5",
    "san": "e5",
    "isCapture": false,
    "moveNumber": 4,
    "color": "white"
  },
  {
    "uci": "f6e4",
    "san": "Ne4",
    "isCapture": false,
    "moveNumber": 4,
    "color": "black"
  },
  {
    "uci": "d1d4",
    "san": "Qxd4",
    "isCapture": true,
    "moveNumber": 5,
    "color": "white"
  },
  {
    "uci": "d7d5",
    "san": "d5",
    "isCapture": false,
    "moveNumber": 5,
    "color": "black"
  },
  {
    "uci": "e5d6",
    "san": "exd6",
    "isCapture": true,
    "moveNumber": 6,
    "color": "white"
  },
  {
    "uci": "e4d6",
    "san": "Nxd6",
    "isCapture": true,
    "moveNumber": 6,
    "color": "black"
  },
  {
    "uci": "b1c3",
    "san": "Nc3",
    "isCapture": false,
    "moveNumber": 7,
    "color": "white"
  },
  {
    "uci": "b8c6",
    "san": "Nc6",
    "isCapture": false,
    "moveNumber": 7,
    "color": "black"
  },
  {
    "uci": "d4a4",
    "san": "Qa4",
    "isCapture": false,
    "moveNumber": 8,
    "color": "white"
  },
  {
    "uci": "c8d7",
    "san": "Bd7",
    "isCapture": false,
    "moveNumber": 8,
    "color": "black"
  },
  {
    "uci": "c1e3",
    "san": "Be3",
    "isCapture": false,
    "moveNumber": 9,
    "color": "white"
  },
  {
    "uci": "d6f5",
    "san": "Nf5",
    "isCapture": false,
    "moveNumber": 9,
    "color": "black"
  },
  {
    "uci": "e1c1",
    "san": "O-O-O",
    "isCapture": false,
    "moveNumber": 10,
    "color": "white"
  },
  {
    "uci": "f5e3",
    "san": "Nxe3",
    "isCapture": true,
    "moveNumber": 10,
    "color": "black"
  },
  {
    "uci": "f2e3",
    "san": "fxe3",
    "isCapture": true,
    "moveNumber": 11,
    "color": "white"
  },
  {
    "uci": "a7a6",
    "san": "a6",
    "isCapture": false,
    "moveNumber": 11,
    "color": "black"
  },
  {
    "uci": "a4e4",
    "san": "Qe4+",
    "isCapture": false,
    "moveNumber": 12,
    "color": "white"
  },
  {
    "uci": "d8e7",
    "san": "Qe7",
    "isCapture": false,
    "moveNumber": 12,
    "color": "black"
  },
  {
    "uci": "e4f4",
    "san": "Qf4",
    "isCapture": false,
    "moveNumber": 13,
    "color": "white"
  },
  {
    "uci": "d7e6",
    "san": "Be6",
    "isCapture": false,
    "moveNumber": 13,
    "color": "black"
  },
  {
    "uci": "h2h4",
    "san": "h4",
    "isCapture": false,
    "moveNumber": 14,
    "color": "white"
  },
  {
    "uci": "a8d8",
    "san": "Rd8",
    "isCapture": false,
    "moveNumber": 14,
    "color": "black"
  },
  {
    "uci": "f1c4",
    "san": "Bc4",
    "isCapture": false,
    "moveNumber": 15,
    "color": "white"
  },
  {
    "uci": "e6c4",
    "san": "Bxc4",
    "isCapture": true,
    "moveNumber": 15,
    "color": "black"
  },
  {
    "uci": "f4c4",
    "san": "Qxc4",
    "isCapture": true,
    "moveNumber": 16,
    "color": "white"
  },
  {
    "uci": "e7e6",
    "san": "Qe6",
    "isCapture": false,
    "moveNumber": 16,
    "color": "black"
  },
  {
    "uci": "c3d5",
    "san": "Nd5",
    "isCapture": false,
    "moveNumber": 17,
    "color": "white"
  },
  {
    "uci": "f8d6",
    "san": "Bd6",
    "isCapture": false,
    "moveNumber": 17,
    "color": "black"
  },
  {
    "uci": "f3g5",
    "san": "Ng5",
    "isCapture": false,
    "moveNumber": 18,
    "color": "white"
  },
  {
    "uci": "e6g6",
    "san": "Qg6",
    "isCapture": false,
    "moveNumber": 18,
    "color": "black"
  },
  {
    "uci": "d5f4",
    "san": "Nf4",
    "isCapture": false,
    "moveNumber": 19,
    "color": "white"
  },
  {
    "uci": "d6f4",
    "san": "Bxf4",
    "isCapture": true,
    "moveNumber": 19,
    "color": "black"
  },
  {
    "uci": "d1d8",
    "san": "Rxd8+",
    "isCapture": true,
    "moveNumber": 20,
    "color": "white"
  },
  {
    "uci": "c6d8",
    "san": "Nxd8",
    "isCapture": true,
    "moveNumber": 20,
    "color": "black"
  },
  {
    "uci": "e3f4",
    "san": "exf4",
    "isCapture": true,
    "moveNumber": 21,
    "color": "white"
  },
  {
    "uci": "e8g8",
    "san": "O-O",
    "isCapture": false,
    "moveNumber": 21,
    "color": "black"
  },
  {
    "uci": "h4h5",
    "san": "h5",
    "isCapture": false,
    "moveNumber": 22,
    "color": "white"
  },
  {
    "uci": "g6f5",
    "san": "Qf5",
    "isCapture": false,
    "moveNumber": 22,
    "color": "black"
  },
  {
    "uci": "h5h6",
    "san": "h6",
    "isCapture": false,
    "moveNumber": 23,
    "color": "white"
  },
  {
    "uci": "b7b5",
    "san": "b5",
    "isCapture": false,
    "moveNumber": 23,
    "color": "black"
  },
  {
    "uci": "c4d4",
    "san": "Qd4",
    "isCapture": false,
    "moveNumber": 24,
    "color": "white"
  },
  {
    "uci": "g7h6",
    "san": "gxh6",
    "isCapture": true,
    "moveNumber": 24,
    "color": "black"
  },
  {
    "uci": "h1h6",
    "san": "Rxh6",
    "isCapture": true,
    "moveNumber": 25,
    "color": "white"
  },
  {
    "uci": "f7f6",
    "san": "f6",
    "isCapture": false,
    "moveNumber": 25,
    "color": "black"
  },
  {
    "uci": "g5h7",
    "san": "Nxh7",
    "isCapture": true,
    "moveNumber": 26,
    "color": "white"
  },
  {
    "uci": "d8e6",
    "san": "Ne6",
    "isCapture": false,
    "moveNumber": 26,
    "color": "black"
  },
  {
    "uci": "d4e3",
    "san": "Qe3",
    "isCapture": false,
    "moveNumber": 27,
    "color": "white"
  },
  {
    "uci": "f8d8",
    "san": "Rd8",
    "isCapture": false,
    "moveNumber": 27,
    "color": "black"
  },
  {
    "uci": "e3g3",
    "san": "Qg3+",
    "isCapture": false,
    "moveNumber": 28,
    "color": "white"
  },
  {
    "uci": "e6g7",
    "san": "Ng7",
    "isCapture": false,
    "moveNumber": 28,
    "color": "black"
  },
  {
    "uci": "h7f6",
    "san": "Nxf6+",
    "isCapture": true,
    "moveNumber": 29,
    "color": "white"
  },
  {
    "uci": "g8f7",
    "san": "Kf7",
    "isCapture": false,
    "moveNumber": 29,
    "color": "black"
  },
  {
    "uci": "f6h7",
    "san": "Nh7",
    "isCapture": false,
    "moveNumber": 30,
    "color": "white"
  },
  {
    "uci": "d8d6",
    "san": "Rd6",
    "isCapture": false,
    "moveNumber": 30,
    "color": "black"
  },
  {
    "uci": "h7g5",
    "san": "Ng5+",
    "isCapture": false,
    "moveNumber": 31,
    "color": "white"
  },
  {
    "uci": "f7g8",
    "san": "Kg8",
    "isCapture": false,
    "moveNumber": 31,
    "color": "black"
  },
  {
    "uci": "g3b3",
    "san": "Qb3+",
    "isCapture": false,
    "moveNumber": 32,
    "color": "white"
  },
  {
    "uci": "g8f8",
    "san": "Kf8",
    "isCapture": false,
    "moveNumber": 32,
    "color": "black"
  },
  {
    "uci": "h6h8",
    "san": "Rh8+",
    "isCapture": false,
    "moveNumber": 33,
    "color": "white"
  },
  {
    "uci": "f8e7",
    "san": "Ke7",
    "isCapture": false,
    "moveNumber": 33,
    "color": "black"
  },
  {
    "uci": "b3e3",
    "san": "Qe3+",
    "isCapture": false,
    "moveNumber": 34,
    "color": "white"
  },
  {
    "uci": "e7d7",
    "san": "Kd7",
    "isCapture": false,
    "moveNumber": 34,
    "color": "black"
  },
  {
    "uci": "g5f3",
    "san": "Nf3",
    "isCapture": false,
    "moveNumber": 35,
    "color": "white"
  },
  {
    "uci": "f5d5",
    "san": "Qd5",
    "isCapture": false,
    "moveNumber": 35,
    "color": "black"
  },
  {
    "uci": "f3e5",
    "san": "Ne5+",
    "isCapture": false,
    "moveNumber": 36,
    "color": "white"
  },
  {
    "uci": "d7e6",
    "san": "Ke6",
    "isCapture": false,
    "moveNumber": 36,
    "color": "black"
  },
  {
    "uci": "e5c6",
    "san": "Nc6+",
    "isCapture": false,
    "moveNumber": 37,
    "color": "white"
  },
  {
    "uci": "e6f7",
    "san": "Kf7",
    "isCapture": false,
    "moveNumber": 37,
    "color": "black"
  },
  {
    "uci": "e3e7",
    "san": "Qe7+",
    "isCapture": false,
    "moveNumber": 38,
    "color": "white"
  },
  {
    "uci": "f7g6",
    "san": "Kg6",
    "isCapture": false,
    "moveNumber": 38,
    "color": "black"
  },
  {
    "uci": "c6e5",
    "san": "Ne5+",
    "isCapture": false,
    "moveNumber": 39,
    "color": "white"
  },
  {
    "uci": "g6f5",
    "san": "Kf5",
    "isCapture": false,
    "moveNumber": 39,
    "color": "black"
  },
  {
    "uci": "g2g4",
    "san": "g4+",
    "isCapture": false,
    "moveNumber": 40,
    "color": "white"
  },
  {
    "uci": "f5e4",
    "san": "Ke4",
    "isCapture": false,
    "moveNumber": 40,
    "color": "black"
  },
  {
    "uci": "e5d3",
    "san": "Nd3+",
    "isCapture": false,
    "moveNumber": 41,
    "color": "white"
  },
  {
    "uci": "g7e6",
    "san": "Ne6",
    "isCapture": false,
    "moveNumber": 41,
    "color": "black"
  },
  {
    "uci": "e7h4",
    "san": "Qh4",
    "isCapture": false,
    "moveNumber": 42,
    "color": "white"
  },
  {
    "uci": "e4d4",
    "san": "Kd4",
    "isCapture": false,
    "moveNumber": 42,
    "color": "black"
  },
  {
    "uci": "h4f2",
    "san": "Qf2+",
    "isCapture": false,
    "moveNumber": 43,
    "color": "white"
  },
  {
    "uci": "d4e4",
    "san": "Ke4",
    "isCapture": false,
    "moveNumber": 43,
    "color": "black"
  },
  {
    "uci": "f2e2",
    "san": "Qe2+",
    "isCapture": false,
    "moveNumber": 44,
    "color": "white"
  },
  {
    "uci": "e4d4",
    "san": "Kd4",
    "isCapture": false,
    "moveNumber": 44,
    "color": "black"
  },
  {
    "uci": "c2c3",
    "san": "c3+",
    "isCapture": false,
    "moveNumber": 45,
    "color": "white"
  },
  {
    "uci": "d4c4",
    "san": "Kc4",
    "isCapture": false,
    "moveNumber": 45,
    "color": "black"
  },
  {
    "uci": "d3b4",
    "san": "Nb4+",
    "isCapture": false,
    "moveNumber": 46,
    "color": "white"
  },
  {
    "uci": "d5d3",
    "san": "Qd3",
    "isCapture": false,
    "moveNumber": 46,
    "color": "black"
  },
  {
    "uci": "b4d3",
    "san": "Nxd3",
    "isCapture": true,
    "moveNumber": 47,
    "color": "white"
  },
  {
    "uci": "e6c5",
    "san": "Nc5",
    "isCapture": false,
    "moveNumber": 47,
    "color": "black"
  },
  {
    "uci": "d3c5",
    "san": "Nxc5+",
    "isCapture": true,
    "moveNumber": 48,
    "color": "white"
  },
  {
    "uci": "c4c5",
    "san": "Kxc5",
    "isCapture": true,
    "moveNumber": 48,
    "color": "black"
  },
  {
    "uci": "e2e3",
    "san": "Qe3+",
    "isCapture": false,
    "moveNumber": 49,
    "color": "white"
  },
  {
    "uci": "c5d5",
    "san": "Kd5",
    "isCapture": false,
    "moveNumber": 49,
    "color": "black"
  },
  {
    "uci": "e3f3",
    "san": "Qf3+",
    "isCapture": false,
    "moveNumber": 50,
    "color": "white"
  },
  {
    "uci": "d5e6",
    "san": "Ke6",
    "isCapture": false,
    "moveNumber": 50,
    "color": "black"
  },
  {
    "uci": "f3e4",
    "san": "Qe4+",
    "isCapture": false,
    "moveNumber": 51,
    "color": "white"
  },
  {
    "uci": "e6f7",
    "san": "Kf7",
    "isCapture": false,
    "moveNumber": 51,
    "color": "black"
  },
  {
    "uci": "e4f5",
    "san": "Qf5+",
    "isCapture": false,
    "moveNumber": 52,
    "color": "white"
  },
  {
    "uci": "f7g7",
    "san": "Kg7",
    "isCapture": false,
    "moveNumber": 52,
    "color": "black"
  },
  {
    "uci": "f5f8",
    "san": "Qf8+",
    "isCapture": false,
    "moveNumber": 53,
    "color": "white"
  },
  {
    "uci": "g7g6",
    "san": "Kg6",
    "isCapture": false,
    "moveNumber": 53,
    "color": "black"
  },
  {
    "uci": "h8h6",
    "san": "Rh6#",
    "isCapture": false,
    "moveNumber": 54,
    "color": "white"
  }
];

export const whiteCaptureMoveIndexes = gameMoves
  .map((move, index) => (move.color === 'white' && move.isCapture ? index : -1))
  .filter((index) => index >= 0);

export const levelNames = [
  'STICK FIGURES',
  'CHUNKY PIXELS',
  'FINE PIXELS',
  'FLAT SILHOUETTES',
  'BEVELED SILHOUETTES',
  'LOW-POLY CHESS',
  '3D SHADED CHESS',
  'MARBLE & EBONY',
  'GOLD & OBSIDIAN',
  'GLOWING CRYSTAL',
  'REAL-LIFE FLAT',
  'REAL-LIFE SHADED',
  'MAGNUS PHOTO WRAP',
] as const;

export const gamePgn = `1. e4 e5 2. Nf3 Nf6 3. d4 exd4 4. e5 Ne4 5. Qxd4 d5 6. exd6 Nxd6 7. Nc3 Nc6 8. Qa4 Bd7 9. Be3 Nf5 10. O-O-O Nxe3 11. fxe3 a6 12. Qe4+ Qe7 13. Qf4 Be6 14. h4 Rd8 15. Bc4 Bxc4 16. Qxc4 Qe6 17. Nd5 Bd6 18. Ng5 Qg6 19. Nf4 Bxf4 20. Rxd8+ Nxd8 21. exf4 O-O 22. h5 Qf5 23. h6 b5 24. Qd4 gxh6 25. Rxh6 f6 26. Nxh7 Ne6 27. Qe3 Rd8 28. Qg3+ Ng7 29. Nxf6+ Kf7 30. Nh7 Rd6 31. Ng5+ Kg8 32. Qb3+ Kf8 33. Rh8+ Ke7 34. Qe3+ Kd7 35. Nf3 Qd5 36. Ne5+ Ke6 37. Nc6+ Kf7 38. Qe7+ Kg6 39. Ne5+ Kf5 40. g4+ Ke4 41. Nd3+ Ne6 42. Qh4 Kd4 43. Qf2+ Ke4 44. Qe2+ Kd4 45. c3+ Kc4 46. Nb4+ Qd3 47. Nxd3 Nc5 48. Nxc5+ Kxc5 49. Qe3+ Kd5 50. Qf3+ Ke6 51. Qe4+ Kf7 52. Qf5+ Kg7 53. Qf8+ Kg6 54. Rh6# 1-0`;
