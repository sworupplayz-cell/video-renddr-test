// Every film in this project. A new film: copy films/starter (the minimal template, a day and a night look) or
// films/mill (the full worked example) to films/<name>, then add it here.
import { FilmDef } from '../types';
import { castle } from './castle';
import { mill } from './mill';
import { pawn } from './pawn';
import { phonecall } from './phonecall';
import { plague } from './plague';
import { prison } from './prison';
import { roman } from './roman';
import { starterDay, starterNight } from './starter';
import { tinypawn } from './tinypawn';
import { town } from './town';

export const FILMS: FilmDef[] = [tinypawn, phonecall, pawn, town, plague, castle, mill, roman, prison, starterDay, starterNight];
