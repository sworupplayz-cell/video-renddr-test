// Every film in this project. A new film: copy films/starter (the minimal template, a day and a night look) or
// films/mill (the full worked example) to films/<name>, then add it here.
import { FilmDef } from '../types';
import { castle } from './castle';
import { mill } from './mill';
import { plague } from './plague';
import { roman } from './roman';
import { starterDay, starterNight } from './starter';

export const FILMS: FilmDef[] = [plague, castle, mill, roman, starterDay, starterNight];
