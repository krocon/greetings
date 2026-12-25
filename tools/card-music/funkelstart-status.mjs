#!/usr/bin/env node
// Schreibt die kurze Musik zum Film „Funkelstart“ im Format 9:16 (15 Sekunden) als AAC. Das Stück steht in
// funkelstart.mjs neben der Musik für das Portal, tools/card-film/funkelstart.sh legt es unter den Film.
//
// Aufruf: node tools/card-music/funkelstart-status.mjs DATEI.m4a
// Mit FASSUNG=portal entsteht stattdessen das lange Stück des Portals, zum Prüfen ohne musik.mjs.

import { spawnSync } from 'node:child_process';
import { wav } from './synth.mjs';
import { funkelstart, funkelstartStatus } from './funkelstart.mjs';

/** Dieselben Zielwerte wie in musik.mjs: Lautheit in LUFS, Spitzen in dB. */
const LOUDNESS = -16;
const PEAK = -1.5;
const file = process.argv[2];
if (!file) throw new Error('Aufruf: node tools/card-music/funkelstart-status.mjs DATEI.m4a');

const sound = wav((process.env.FASSUNG === 'portal' ? funkelstart : funkelstartStatus)(process.env.NUR));
const measured = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', 'pipe:0', '-af', 'ebur128=peak=true', '-f', 'null', '-'],
  { input: sound, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
if (measured.error) throw new Error('ffmpeg fehlt. Die Musik braucht ffmpeg zum Messen und Schreiben.');
const summary = measured.stderr.slice(measured.stderr.lastIndexOf('Summary:'));
const loudness = Number(/I:\s+(-?[\d.]+) LUFS/.exec(summary)?.[1]);
const peak = Number(/Peak:\s+(-?[\d.]+) dBFS/.exec(summary)?.[1]);
if (Number.isNaN(loudness) || Number.isNaN(peak)) throw new Error('ffmpeg konnte die Lautheit nicht messen.');
const gain = Math.min(LOUDNESS - loudness, PEAK - peak);
// Apples Encoder klingt etwas sauberer, überall sonst nimmt ffmpeg den eingebauten.
const done = ['aac_at', 'aac'].some((codec) => spawnSync('ffmpeg',
  ['-v', 'error', '-y', '-i', 'pipe:0', '-af', `volume=${gain.toFixed(2)}dB`, '-c:a', codec, '-b:a', '160k', '-movflags', '+faststart', file],
  { input: sound, stdio: ['pipe', 'inherit', codec === 'aac' ? 'inherit' : 'ignore'] }).status === 0);
if (!done) throw new Error('ffmpeg konnte die Musik nicht schreiben.');
console.log(`${file}  (${(loudness + gain).toFixed(1)} LUFS)`);
