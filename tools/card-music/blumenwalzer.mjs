import { Band, shift } from './synth.mjs';

// Blumenwalzer aus dem „Nussknacker“ von Pjotr Tschaikowski (1892, gemeinfrei), eigener Satz in D-Dur.
// Melodie und Harmonien des Hornthemas stammen von Tschaikowski. Besetzung, Einleitung, Begleitung
// und Schluss sind für diese Karte neu gesetzt. Es wird keine Aufnahme verwendet.
//
// Die Karte bewegt sich im Walzerraster: Ein Takt dauert 0,96 Sekunden, Takt 1 beginnt bei 0.
// Zehn Takte Einleitung: Die Kamera gleitet zur Vase (Takt 1 und 2), auf jeder Zählzeit landet
// ein Stiel, die großen Blüten auf der Eins (Takt 3 bis 9), die Kerzen gehen an (ab 7,7 s), und
// in Takt 10 öffnet sich die große Blüte. Mit Takt 11 bei 9,6 Sekunden beginnt das Thema.

const STEP = 0.16;
const BAR = 6 * STEP;
const THIRD = 2 / 3;

/** Walzerbegleitung: Bass auf der Eins, Akkord auf Zwei und Drei. */
const waltz = (bass, chord) => ({ harp: [bass, null, chord, null, chord, null], strings: [chord] });
const CHORDS = {
  D: waltz('D3', ['F#3', 'A3', 'D4']),
  'D/A': waltz('A2', ['F#3', 'A3', 'D4']),
  'A7/E': waltz('E3', ['G3', 'A3', 'C#4']),
  A7: waltz('A2', ['G3', 'C#4', 'E4']),
  'A#dim': waltz('A#2', ['G3', 'C#4', 'E4']),
  Baug: waltz('B2', ['G3', 'B3', 'D#4']),
  C: waltz('C3', ['G3', 'C4', 'E4']),
  'D/F#': waltz('F#2', ['A3', 'D4', 'F#4']),
  Fdim: waltz('F2', ['G#3', 'B3', 'D4']),
};

// Das Hornthema: je Takt eine Liste aus [Ton, Länge in Achteln]. Eine Triole füllt eine Zählzeit.
const HEAD = [
  [['F#4', 4], ['C#4', 2]],
  [['E4', 4], ['B3', 2]],
  [['D4', 4], ['G3', 2]],
  [['C#4', THIRD], ['D4', THIRD], ['C#4', THIRD], ['B#3', 2], ['C#4', 2]],
];
const BODY = [
  ...HEAD,
  [['G4', 4], ['D4', 2]],
  [['F#4', 4], ['C#4', 2]],
  [['E4', 4], ['A3', 2]],
  [['D4', THIRD], ['E4', THIRD], ['D4', THIRD], ['C#4', 2], ['C#4', 2]],
  ...HEAD,
];
const BODY_CHORDS = ['D', 'D/A', 'A7/E', 'A7', 'A7/E', 'A7', 'D', 'D/A', 'D', 'D/A', 'A7/E', 'A7'];
/** Erster Durchgang: Er steigt chromatisch an und bleibt auf der Dominante offen. */
const OPEN = {
  chords: [...BODY_CHORDS, 'A#dim', 'Baug', 'C', 'A7'],
  melody: [
    ...BODY,
    [['G4', 4], ['D4', 2]],
    [['G4', 4], ['D#4', 2]],
    [['G4', 4], ['E4', 2]],
    [['A4', 1], ['A3', 1], ['B3', 1], ['C#4', 1], ['D4', 1], ['E4', 1]],
  ],
};
/** Zweiter Durchgang: Er schließt auf dem Grundton. */
const CLOSED = {
  chords: [...BODY_CHORDS, 'D/F#', 'Fdim', 'A7/E', 'D'],
  melody: [
    ...BODY,
    [['B4', 4], ['A4', 2]],
    [['B4', 4], ['A4', 2]],
    [['C#5', 2], ['A4', 1], ['A#4', 1], ['B4', 1], ['C#5', 1]],
    [['D5', 2]],
  ],
};

export function blumenwalzer(only) {
  const band = new Band(76, 1892, only);
  const bar = (number, eighth = 0) => (number - 1) * BAR + eighth * STEP;

  // Takt 1 und 2: dunkle Bühne, leise Streicher, die Harfe steigt auf.
  band.strings(['A2', 'E3', 'A3'], 0.05, 8.3, { attack: 2, release: 1, bright: 0.25, level: 0.9 });
  ['A2', 'E3', 'A3', 'C#4', 'E4', 'G4', 'A4', 'C#5', 'E5', 'G5', 'A5', 'G5'].forEach((note, i) =>
    band.harp(note, bar(1, i), 0.24 + i * 0.008, 2.5, { reverb: 0.5 }),
  );
  // Takt 3 bis 9: Auf jeder Zählzeit landet ein Stiel, die großen Blüten auf der Eins. Es wird lauter.
  for (let number = 3; number <= 9; number++) {
    const grow = (number - 3) / 6;
    const chord = number % 2 ? ['G3', 'C#4', 'E4'] : ['A3', 'C#4', 'G4'];
    band.harp(number % 2 ? 'A2' : 'E3', bar(number), 0.4 + 0.18 * grow, 1.2);
    for (const beat of [1, 2]) {
      chord.forEach((note) => band.harp(note, bar(number, beat * 2), 0.26 + 0.14 * grow, 0.5));
    }
    if (number >= 6) {
      band.strings(chord, bar(number) - 0.1, BAR, { attack: 0.3, release: 0.5, bright: 0.35 + 0.3 * grow, level: 0.5 + 0.7 * grow });
    }
  }
  // Ab 7,7 s gehen die Kerzen an: je ein heller Ton.
  ['E5', 'G5', 'A5', 'C#6', 'E6', 'G6'].forEach((note, i) => band.celesta(note, 7.7 + i * 0.27, 0.26 + i * 0.03, { reverb: 0.7 }));
  // Takt 10: Die große Blüte öffnet sich, goldener Staub steigt auf.
  band.harp('A2', bar(10), 0.6, 1.5);
  band.strings(['G3', 'A3', 'C#4', 'E4', 'G4'], bar(10) - 0.1, BAR * 0.9, { attack: 0.4, release: 0.3, bright: 0.7, level: 1.4 });
  const run = ['A3', 'C#4', 'E4', 'G4', 'A4', 'C#5', 'E5', 'G5', 'A5', 'C#6', 'E6'];
  run.forEach((note, i) => band.harp(note, bar(10) + 0.06 + (0.8 * i) / run.length, 0.3 + i * 0.02, 1.4, { reverb: 0.5 }));
  ['A6', 'C#7', 'E7', 'G7', 'A7'].forEach((note, i) => band.celesta(note, bar(10, 3) + i * 0.07, 0.2 + i * 0.015, { reverb: 0.8 }));

  // Takt 11: das Thema, zuerst im Horn, dann mit Streichern und Glanz von der Celesta.
  let at = bar(11);
  const sparkle = { step: STEP, accompany: false, lead: 0.3 };
  at = band.bars(at, OPEN, CHORDS, { step: STEP, voice: 'horn', ring: 1.6, harp: 0.8, strings: 1, lead: 0.7 });
  at = band.bars(at, CLOSED, CHORDS, {
    step: STEP, voice: 'horn', ring: 1.6, harp: 0.85, strings: 1.3, bright: 0.5, lead: 0.74, octave: 0.3, shine: 2,
  });
  // Zweite Hälfte: Die Flöte trägt das Thema eine Oktave höher, das Horn kommt zum Schluss dazu.
  band.bars(at, { ...OPEN, melody: shift(OPEN.melody, 2) }, CHORDS, sparkle);
  at = band.bars(at, { ...OPEN, melody: shift(OPEN.melody, 1) }, CHORDS, {
    step: STEP, voice: 'flute', ring: 1.6, harp: 0.8, strings: 1.4, bright: 0.5, lead: 0.62,
  });
  band.bars(at, { ...CLOSED, melody: shift(CLOSED.melody, 1) }, CHORDS, { step: STEP, voice: 'flute', accompany: false, lead: 0.56 });
  at = band.bars(at, CLOSED, CHORDS, {
    step: STEP, voice: 'horn', ring: 1.6, harp: 0.95, strings: 1.8, bright: 0.6, lead: 0.78, octave: 0.36, shine: 2,
  });

  // Schlussakkord. Der letzte Thementakt hat ihn auf der Eins schon erreicht.
  const end = at - BAR;
  band.strings(['D3', 'A3', 'D4', 'F#4', 'A4'], end, 2.6, { attack: 0.15, release: 2.8, bright: 0.55, level: 1.2 });
  ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'F#4', 'A4', 'D5'].forEach((note, i) => band.harp(note, end + i * 0.035, 0.3, 5, { reverb: 0.5 }));
  ['D6', 'F#6', 'A6', 'D7'].forEach((note, i) => band.celesta(note, end + 0.5 + i * 0.16, 0.3 - i * 0.03, { reverb: 0.8 }));

  return band.track.master();
}
