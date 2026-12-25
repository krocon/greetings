#!/usr/bin/env node
// Erzeugt die Musik der Videokarten und legt sie als AAC neben die Filme:
// apps/web/public/<vorlage>/musik.m4a. Braucht Node und ffmpeg.
//
// Aufruf: node tools/card-music/musik.mjs [vorlage ...]
// Zum Abhören eines einzelnen Instruments: NUR=celesta (oder harp, strings, flute, horn ...), die Datei heißt dann musik-<instrument>.m4a.

import { spawnSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { wav } from './synth.mjs';
import { alpendorf } from './alpendorf.mjs';
import { blumenwalzer } from './blumenwalzer.mjs';
import { funkelstart } from './funkelstart.mjs';
import { grandhotel } from './grandhotel.mjs';
import { heimweg } from './heimweg.mjs';
import { kaminpanne } from './kaminpanne.mjs';
import { koenigstein } from './koenigstein.mjs';
import { kullerei } from './kullerei.mjs';
import { lichtbluete } from './lichtbluete.mjs';
import { lichtersalat } from './lichtersalat.mjs';
import { mitternachtskuss } from './mitternachtskuss.mjs';
import { mondnacht } from './mondnacht.mjs';
import { neujahrsstaendchen } from './neujahrsstaendchen.mjs';
import { neujahrsweg } from './neujahrsweg.mjs';
import { schafspelz } from './schafspelz.mjs';
import { schlosshotel } from './schlosshotel.mjs';
import { schneeengel } from './schneeengel.mjs';
import { silvesternacht } from './silvesternacht.mjs';
import { tastentanz } from './tastentanz.mjs';
import { wichtelfest } from './wichtelfest.mjs';
import { winterbach } from './winterbach.mjs';
import { winterwald } from './winterwald.mjs';
import { wunderkerze } from './wunderkerze.mjs';

/** Name der Kartenvorlage und zugleich ihr Ordner in public/ */
const PIECES = { winterwald, alpendorf, mondnacht, winterbach, schneeengel, wichtelfest, blumenwalzer, heimweg, tastentanz, kaminpanne, lichtersalat, silvesternacht, neujahrsweg, grandhotel, mitternachtskuss, neujahrsstaendchen, schafspelz, koenigstein, kullerei, lichtbluete, funkelstart, wunderkerze, schlosshotel };
/** Alle Stücke sollen gleich laut wirken (Lautheit in LUFS), die Spitzen bleiben unter -1,5 dB. */
const LOUDNESS = -16;
const PEAK = -1.5;
const here = dirname(fileURLToPath(import.meta.url));
const only = process.env.NUR;
const names = process.argv.length > 2 ? process.argv.slice(2) : Object.keys(PIECES);

for (const name of names) {
  const piece = PIECES[name];
  if (!piece) throw new Error(`Unbekannte Vorlage: ${name}. Es gibt: ${Object.keys(PIECES).join(', ')}`);
  const folder = join(here, '../../apps/web/public', name);
  mkdirSync(folder, { recursive: true });
  const file = join(folder, only ? `musik-${only}.m4a` : 'musik.m4a');
  const sound = wav(piece(only));
  // Erst messen, dann beim Schreiben auf die gemeinsame Lautheit bringen.
  const measured = spawnSync(
    'ffmpeg',
    ['-hide_banner', '-nostats', '-i', 'pipe:0', '-af', 'ebur128=peak=true', '-f', 'null', '-'],
    { input: sound, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 },
  );
  if (measured.error) throw new Error('ffmpeg fehlt. Die Musik braucht ffmpeg zum Messen und Schreiben.');
  const summary = measured.stderr.slice(measured.stderr.lastIndexOf('Summary:'));
  const loudness = Number(/I:\s+(-?[\d.]+) LUFS/.exec(summary)?.[1]);
  const peak = Number(/Peak:\s+(-?[\d.]+) dBFS/.exec(summary)?.[1]);
  if (Number.isNaN(loudness) || Number.isNaN(peak)) throw new Error('ffmpeg konnte die Lautheit nicht messen.');
  const gain = Math.min(LOUDNESS - loudness, PEAK - peak);
  // Apples Encoder klingt etwas sauberer, überall sonst nimmt ffmpeg den eingebauten.
  const done = ['aac_at', 'aac'].some((codec) => {
    const result = spawnSync(
      'ffmpeg',
      ['-v', 'error', '-y', '-i', 'pipe:0', '-af', `volume=${gain.toFixed(2)}dB`,
        '-c:a', codec, '-b:a', '160k', '-movflags', '+faststart', file],
      { input: sound, stdio: ['pipe', 'inherit', codec === 'aac' ? 'inherit' : 'ignore'] },
    );
    return result.status === 0;
  });
  if (!done) throw new Error('ffmpeg konnte die Musik nicht schreiben.');
  console.log(`${file}  (${(loudness + gain).toFixed(1)} LUFS)`);
}
