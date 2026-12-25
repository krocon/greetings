import { Band, RATE, hz } from './synth.mjs';

// „Neujahrsständchen“ für die Karte mit den vier Bläsern auf dem Rathausbalkon. Eigene Melodie und eigener Satz
// für zwei Trompeten, Posaune und Tuba in B-Dur, im ruhigen Marschschritt: ein Takt dauert zwei Sekunden.
//
// Einleitung (0 bis 9,6 s): Die erste Trompete setzt allein an, dann spielen die vier einen leisen Choral. Im
// Dachreiter beginnt die Glocke zu schlagen, auf dem Platz gehen die Wunderkerzen an, hinter dem Dach zerplatzen
// die ersten Raketen. Mit der goldenen Weide und dem Gruß beginnt bei 9,6 Sekunden das Ständchen.
// Die Zeiten stehen als THEME, BELL_FROM, SPARKS und BOMBS (in Bildern, 30 je Sekunde) in
// tools/card-film/neujahrsstaendchen.py, beide Seiten nur gemeinsam ändern.

const THEME_AT = 9.6;
const STEP = 0.25; // eine Achtel
const BAR = 8 * STEP;
/** Glockenschläge vor dem Thema: Bild 288 - 30 * k, erst leise, weil die Glocke noch ausholt */
const STROKES = [[4.6, 0.07], [5.6, 0.1], [6.6, 0.13], [7.6, 0.15], [8.6, 0.17]];
/** Zündungen des Feuerwerks vor dem Thema: Bilder 213, 228, 243, 258 und 273 */
const BURSTS = [213, 228, 243, 258, 273].map((frame) => frame / 30);

/**
 * Blechblasinstrument: Der Ton öffnet sich beim Anblasen von dumpf nach hell, lange Töne bekommen ein leichtes
 * Vibrato. bright von 0 (Tuba) bis 1 (strahlende Trompete), hold ist die Tonlänge in Sekunden.
 */
function brass(freq, velocity, hold, random, { bright = 0.6, vibrato = 0, attack = 0.028 } = {}) {
  const release = 0.11;
  const sound = new Float32Array(Math.ceil((hold + release) * RATE));
  const count = Math.max(1, Math.min(14, Math.floor(9000 / freq)));
  const logs = Array.from({ length: count }, (_, k) => Math.log(k + 1));
  const levels = new Float32Array(count);
  const step = (2 * Math.PI * freq) / RATE;
  const wobble = (2 * Math.PI * (5 + random() * 0.6)) / RATE;
  const holdEnd = hold * RATE;
  let phase = random() * 6.28;
  for (let i = 0; i < sound.length; i++) {
    const time = i / RATE;
    if (i % 32 === 0) {
      const open = 1 - Math.exp(-time / 0.06);
      const fade = 1 - 0.25 * Math.min(1, time / 1.6);
      const slope = 2.5 - 1.5 * bright * Math.sqrt(velocity) * open * fade;
      for (let k = 0; k < count; k++) levels[k] = Math.exp(-slope * logs[k]);
    }
    const depth = vibrato * Math.min(1, Math.max(0, (time - 0.22) / 0.3));
    // Beim Ansetzen liegt der Ton einen Hauch zu tief und findet sich sofort.
    phase += step * (1 - 0.006 * Math.exp(-time / 0.025) + depth * Math.sin(wobble * i));
    let value = 0;
    for (let k = 0; k < count; k++) value += levels[k] * Math.sin((k + 1) * phase);
    let envelope = (1 - Math.exp(-time / attack)) * (1 + 0.18 * Math.exp(-time / 0.09));
    if (i > holdEnd) envelope *= 0.5 + 0.5 * Math.cos((Math.PI * (i - holdEnd)) / (release * RATE));
    sound[i] = value * envelope;
  }
  const gain = velocity ** 1.2 * 0.42;
  for (let i = 0; i < sound.length; i++) sound[i] *= gain;
  return sound;
}

/** Die vier auf dem Balkon, von links nach rechts wie im Bild: Tuba, Trompete, Kornett, Posaune. */
const SEATS = {
  t1: { pan: -0.15, bright: 0.78, level: 0.62, legato: 0.93, vibrato: 0.003 },
  t2: { pan: 0.15, bright: 0.62, level: 0.44, legato: 0.93, vibrato: 0.002 },
  tb: { pan: 0.45, bright: 0.5, level: 0.44, legato: 0.95, vibrato: 0.0015 },
  tu: { pan: -0.45, bright: 0.38, level: 0.56, legato: 0.82, vibrato: 0, attack: 0.04 },
};

// Jede Stimme je Takt als Liste aus [Ton, Länge in Achteln], null ist eine Pause.
const INTRO = [
  { t1: [['D5', 4], ['F5', 4]], t2: [['Bb4', 4], ['D5', 4]], tb: [['F4', 8]], tu: [['Bb2', 8]] },
  { t1: [['G5', 4], ['F5', 4]], t2: [['Eb5', 4], ['D5', 4]], tb: [['Bb4', 8]], tu: [['Eb3', 4], ['D3', 4]] },
  { t1: [['Eb5', 4], ['C5', 4]], t2: [['C5', 4], ['A4', 4]], tb: [['G4', 4], ['Eb4', 4]], tu: [['C3', 4], ['F2', 4]] },
  { t1: [['D5', 4], ['C5', 2], ['F4', 2]], t2: [['Bb4', 4], ['A4', 4]], tb: [['F4', 4], ['Eb4', 4]], tu: [['F2', 8]] },
];

const A = [
  { chords: ['Bb'], t1: [['Bb4', 3], ['C5', 1], ['D5', 2], ['F5', 2]], t2: [['F4', 4], ['Bb4', 2], ['D5', 2]], tb: [['D4', 4], ['F4', 4]], tu: [['Bb2', 4], ['F2', 4]] },
  { chords: ['Bb'], t1: [['F5', 3], ['D5', 1], ['Bb4', 4]], t2: [['D5', 3], ['Bb4', 1], ['F4', 4]], tb: [['F4', 4], ['D4', 4]], tu: [['Bb2', 4], ['D3', 4]] },
  { chords: ['Eb'], t1: [['G5', 3], ['F5', 1], ['Eb5', 2], ['G5', 2]], t2: [['Eb5', 3], ['D5', 1], ['Bb4', 2], ['Eb5', 2]], tb: [['G4', 4], ['G4', 4]], tu: [['Eb3', 4], ['Bb2', 4]] },
  { chords: ['Bb'], t1: [['F5', 6], ['D5', 2]], t2: [['D5', 6], ['Bb4', 2]], tb: [['F4', 6], ['F4', 2]], tu: [['Bb2', 4], ['D3', 4]] },
  { chords: ['F7'], t1: [['C5', 3], ['D5', 1], ['Eb5', 2], ['C5', 2]], t2: [['A4', 4], ['C5', 2], ['A4', 2]], tb: [['F4', 4], ['Eb4', 4]], tu: [['F2', 4], ['C3', 4]] },
  { chords: ['Bb', 'Gm'], t1: [['D5', 3], ['Eb5', 1], ['F5', 2], ['D5', 2]], t2: [['Bb4', 4], ['D5', 2], ['Bb4', 2]], tb: [['F4', 4], ['G4', 4]], tu: [['Bb2', 4], ['G2', 4]] },
  { chords: ['Cm7', 'F7'], t1: [['Eb5', 2], ['D5', 2], ['C5', 2], ['A4', 2]], t2: [['C5', 2], ['Bb4', 2], ['A4', 2], ['F4', 2]], tb: [['G4', 4], ['Eb4', 4]], tu: [['C3', 4], ['F2', 4]] },
  { chords: ['Bb'], t1: [['Bb4', 6], ['F4', 2]], t2: [['F4', 6], [null, 2]], tb: [['D4', 6], [null, 2]], tu: [['Bb2', 2], ['F2', 2], ['Bb1', 2], [null, 2]] },
];

// Mittelteil: leichter, die Posaune spielt Nachschläge.
const B1 = { chords: ['Eb'], t1: [['G5', 4], ['Eb5', 2], ['G5', 2]], t2: [['Eb5', 4], ['Bb4', 2], ['Eb5', 2]], tb: [[null, 2], ['G4', 2], [null, 2], ['G4', 2]], tu: [['Eb3', 4], ['Bb2', 4]] };
const B = [
  B1,
  { chords: ['Bb'], t1: [['F5', 4], ['D5', 2], ['F5', 2]], t2: [['D5', 4], ['Bb4', 2], ['D5', 2]], tb: [[null, 2], ['F4', 2], [null, 2], ['F4', 2]], tu: [['Bb2', 4], ['F2', 4]] },
  { chords: ['F7'], t1: [['Eb5', 2], ['F5', 2], ['Eb5', 2], ['C5', 2]], t2: [['C5', 2], ['A4', 2], ['C5', 2], ['A4', 2]], tb: [[null, 2], ['Eb4', 2], [null, 2], ['Eb4', 2]], tu: [['F2', 4], ['A2', 4]] },
  { chords: ['Bb'], t1: [['D5', 6], ['Bb4', 2]], t2: [['Bb4', 6], ['F4', 2]], tb: [[null, 2], ['F4', 2], [null, 2], ['D4', 2]], tu: [['Bb2', 4], ['F2', 4]] },
  B1,
  { chords: ['Bb', 'Gm'], t1: [['F5', 3], ['G5', 1], ['F5', 2], ['D5', 2]], t2: [['D5', 4], ['D5', 2], ['Bb4', 2]], tb: [[null, 2], ['F4', 2], [null, 2], ['G4', 2]], tu: [['Bb2', 4], ['G2', 4]] },
  { chords: ['C7'], t1: [['E5', 2], ['G5', 2], ['E5', 2], ['C5', 2]], t2: [['C5', 2], ['E5', 2], ['C5', 2], ['G4', 2]], tb: [['Bb4', 4], ['G4', 2], ['E4', 2]], tu: [['C3', 4], ['C3', 4]] },
  { chords: ['F7'], t1: [['F5', 4], ['Eb5', 2], ['F4', 2]], t2: [['C5', 4], ['A4', 2], [null, 2]], tb: [['F4', 4], ['Eb4', 2], [null, 2]], tu: [['F2', 4], ['F2', 2], [null, 2]] },
];

/** Schlusstakt der Wiederholung: Die Stimmen steigen zum letzten Akkord auf. */
const LAST = { chords: ['Bb'], t1: [['Bb4', 4], ['D5', 2], ['F5', 2]], t2: [['F4', 4], ['Bb4', 2], ['D5', 2]], tb: [['D4', 4], ['F4', 2], ['Bb4', 2]], tu: [['Bb2', 4], ['F2', 2], ['F2', 2]] };

/** Leise Streicher unter den Bläsern */
const PAD = {
  Bb: ['Bb2', 'F3', 'Bb3', 'D4'],
  Eb: ['Eb3', 'G3', 'Bb3', 'Eb4'],
  F7: ['F2', 'Eb3', 'A3', 'C4'],
  Gm: ['G2', 'D3', 'G3', 'Bb3'],
  Cm7: ['C3', 'G3', 'Bb3', 'Eb4'],
  C7: ['C3', 'E3', 'Bb3', 'C4'],
};
/** Funkeln der Wunderkerzen: Töne der B-Dur-Pentatonik für die Celesta */
const GLITTER = ['Bb6', 'D7', 'F6', 'G6', 'C7', 'F7', 'D6', 'Bb5', 'G7', 'C6'];

const octaveUp = (note) => note.slice(0, -1) + (Number(note.at(-1)) + 1);

for (const [name, bars] of Object.entries({ INTRO, A, B, LAST: [LAST] })) {
  bars.forEach((bar, i) => {
    for (const voice of Object.keys(SEATS)) {
      const eighths = bar[voice].reduce((sum, [, length]) => sum + length, 0);
      if (eighths !== 8) throw new Error(`${name}, Takt ${i + 1}, Stimme ${voice}: ${eighths} statt 8 Achtel`);
    }
  });
}

export function neujahrsstaendchen(only) {
  const band = new Band(65, 1231, only);

  /** Ein Ton einer der vier Stimmen. NUR=brass spielt alle vier, NUR=t1 (t2, tb, tu) nur eine. */
  const blow = (voice, note, at, seconds, loud = 1) => {
    if (!note || (only && only !== 'brass' && only !== voice)) return;
    const seat = SEATS[voice];
    const sound = brass(hz(note), seat.level * loud * band.vary(0.05), seconds * seat.legato, band.random, seat);
    band.track.add(sound, at + band.late(0.012), { gain: 0.5, pan: seat.pan, reverb: 0.4 });
  };

  /** Spielt Takte ab at und liefert ihr Ende. shine: Die Celesta verdoppelt die Melodie eine Oktave höher. */
  const play = (at, bars, { step = STEP, loud = 1, pad = 0, shine = 0, pluck = 0.4 } = {}) => {
    for (const bar of bars) {
      for (const voice of Object.keys(SEATS)) {
        let eighths = 0;
        for (const [note, length] of bar[voice]) {
          const time = at + eighths * step;
          // Die Eins bekommt etwas mehr Gewicht.
          blow(voice, note, time, length * step, loud * (eighths === 0 ? 1.05 : 0.96));
          if (note && voice === 't1' && shine) band.celesta(octaveUp(note), time, shine, { reverb: 0.7 });
          // Ein gezupfter Bass gibt der Tuba einen deutlichen Ansatz.
          if (note && voice === 'tu' && pluck) band.bass(note, time, pluck, 0.4);
          eighths += length;
        }
      }
      if (pad && bar.chords) {
        const each = (8 * step) / bar.chords.length;
        bar.chords.forEach((name, i) =>
          band.strings(PAD[name], at + i * each - 0.2, each, { attack: 0.6, release: 1.2, bright: 0.4, level: pad }),
        );
      }
      at += 8 * step;
    }
    return at;
  };

  /** Eine Rakete zerplatzt hinter dem Dach: ein ferner Schlag, dann rieseln Funken herab. */
  const burst = (at, strength, sparks) => {
    band.thud(at, strength);
    sparks.forEach((note, i) => band.celesta(note, at + 0.06 + i * 0.1, 0.24 - i * 0.03, { reverb: 0.85 }));
  };
  const bell = (at, velocity) => band.bell('F5', at, velocity, { pan: 0, reverb: 0.85 });

  // Einleitung: Die erste Trompete setzt allein an, dann der leise Choral der vier.
  const introAt = THEME_AT - INTRO.length * BAR; // 1,6 s
  blow('t1', 'F4', introAt - 4 * STEP, 2 * STEP, 0.72);
  blow('t1', 'Bb4', introAt - 2 * STEP, 2 * STEP, 0.78);
  INTRO.forEach((bar, i) => play(introAt + i * BAR, [bar], { loud: 0.7 + 0.09 * i, pluck: 0 }));
  band.strings(['Bb2', 'F3', 'Bb3'], 3.2, 3.6, { attack: 2.2, release: 1.6, bright: 0.25, level: 0.5 });
  band.strings(['F2', 'C3', 'Eb3', 'A3'], 7.2, 2.1, { attack: 1.2, release: 0.9, bright: 0.45, level: 0.8 });

  // Die Glocke im Dachreiter holt aus, auf dem Platz gehen nach und nach die Wunderkerzen an.
  STROKES.forEach(([at, velocity]) => bell(at, velocity));
  for (let i = 0; i < 18; i++) {
    const share = i / 17;
    const at = 5.6 + 3.7 * share ** 0.8 + band.late(0.08);
    band.celesta(GLITTER[i % GLITTER.length], at, 0.08 + 0.1 * share, { reverb: 0.85 });
  }
  // Die ersten Raketen, die Harfe rauscht zum Thema hinauf.
  const sparks = [['F6', 'D6', 'Bb5'], ['G6', 'Eb6', 'C6'], ['A6', 'F6', 'C6'], ['C7', 'A6', 'F6'], ['Eb7', 'C7', 'A6']];
  BURSTS.forEach((at, i) => burst(at, 0.26 + i * 0.04, sparks[i]));
  ['F3', 'A3', 'C4', 'Eb4', 'F4', 'A4', 'C5', 'Eb5', 'F5', 'A5', 'C6'].forEach((note, i, run) => {
    const share = i / run.length;
    band.harp(note, 8.5 + 1.05 * share ** 0.85, 0.2 + 0.24 * share, 1.4, { reverb: 0.5 });
  });

  // Das Ständchen: Die goldene Weide zündet, die Glocke schlägt, die vier spielen ihr Lied.
  let at = THEME_AT;
  band.thud(at, 0.5);
  bell(at, 0.2);
  band.harp('Bb1', at, 0.45, 4);
  const first = at;
  at = play(at, A, { loud: 0.95, pad: 0.45 });
  for (let bar = 1; bar < A.length; bar++) bell(first + bar * BAR, 0.1);

  // Mittelteil: leichter und etwas leiser, mit Nachschlägen und einzelnen Funken.
  const middle = at;
  at = play(at, B, { loud: 0.84, pad: 0.35 });
  B.forEach((bar, i) => {
    if (bar.chords[0] !== 'C7') bell(middle + i * BAR, 0.08);
    band.celesta(GLITTER[(i * 3) % GLITTER.length], middle + i * BAR + 3 * STEP, 0.13, { reverb: 0.85 });
    band.celesta(GLITTER[(i * 3 + 4) % GLITTER.length], middle + i * BAR + 7 * STEP, 0.11, { reverb: 0.85 });
  });

  // Wiederholung: voll, die Celesta glänzt über der Melodie, die Glocke schlägt auf eins und drei.
  const again = at;
  band.thud(at, 0.45);
  at = play(at, A.slice(0, 6), { loud: 1.08, pad: 0.7, shine: 0.16 });
  for (let half = 0; half < 12; half++) bell(again + half * BAR / 2, half % 2 ? 0.08 : 0.13);
  // Die letzten beiden Takte werden breiter.
  at = play(at, A.slice(6, 7), { step: 0.28, loud: 1.1, pad: 0.75, shine: 0.16 });
  at = play(at, [LAST], { step: 0.32, loud: 1.12, pad: 0.8, shine: 0.16 });

  // Schlussakkord mit Glocke und einem letzten Funkeln.
  band.thud(at, 0.5);
  bell(at, 0.2);
  blow('t1', 'Bb5', at, 2.8, 1.1);
  blow('t2', 'F5', at, 2.8, 1.15);
  blow('tb', 'D5', at, 2.8, 1.15);
  blow('tu', 'Bb1', at, 2.8, 1.1);
  blow('tu', 'Bb2', at, 2.8, 0.8);
  band.strings(['Bb2', 'F3', 'Bb3', 'D4', 'F4'], at - 0.2, 3.0, { attack: 0.5, release: 3, bright: 0.45 });
  ['Bb2', 'F3', 'Bb3', 'D4', 'F4', 'Bb4', 'D5', 'F5', 'Bb5'].forEach((note, i) =>
    band.harp(note, at + i * 0.05, 0.38 + i * 0.01, 6, { reverb: 0.5 }),
  );
  [['D6', 0.5], ['F6', 1.1], ['Bb6', 1.7], ['D7', 2.4], ['F7', 3.1]].forEach(([note, wait], i) =>
    band.celesta(note, at + wait, 0.3 - i * 0.04, { reverb: 0.85 }),
  );
  bell(at + 2.0, 0.12);

  return band.track.master();
}
