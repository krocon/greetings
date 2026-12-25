import { Band } from './synth.mjs';

// „Sternenstaub“, eigenes Stück für die Mondnacht-Karte. F-Dur, Viervierteltakt.
//
// Die Einleitung begleitet den Film: Der Schlitten zieht mit Schellen von links nach rechts am Mond
// vorbei und streut Sternenstaub (0 bis 4 s), die Kamera sinkt auf die Dorfstraße (3,5 bis 7,5 s),
// und die Lichter gehen in einer Welle an (6,5 bis 9,5 s). Bei 9,6 Sekunden erscheint der Gruß und
// das Thema beginnt. Im Thema dauert ein Takt 4 Sekunden, so lang wie die Filmschleife.

const THEME_AT = 9.6;
const STEP = 0.5;

const CHORDS = {
  F: { harp: ['F2', 'C3', 'F3', 'A3', 'C4', 'A3', 'F3', 'C3'], strings: [['A3', 'C4', 'F4']] },
  Dm7: { harp: ['D2', 'A2', 'F3', 'A3', 'C4', 'A3', 'F3', 'A2'], strings: [['F3', 'A3', 'C4']] },
  Bb: { harp: ['Bb2', 'F3', 'Bb3', 'D4', 'F4', 'D4', 'Bb3', 'F3'], strings: [['F3', 'Bb3', 'D4']] },
  'Csus-C7': {
    harp: ['C3', 'G3', 'C4', 'F4', 'C3', 'G3', 'Bb3', 'E4'],
    strings: [['G3', 'C4', 'F4'], ['G3', 'Bb3', 'E4']],
    split: 4,
  },
  'F/A': { harp: ['A2', 'F3', 'A3', 'C4', 'F4', 'C4', 'A3', 'F3'], strings: [['A3', 'C4', 'F4']] },
  Gm7: { harp: ['G2', 'D3', 'G3', 'Bb3', 'D4', 'Bb3', 'F3', 'D3'], strings: [['F3', 'Bb3', 'D4']] },
  C7: { harp: ['C3', 'G3', 'Bb3', 'E4', 'G4', 'E4', 'Bb3', 'G3'], strings: [['G3', 'Bb3', 'E4']] },
  'Bb/F': { harp: ['F2', 'Bb2', 'D3', 'F3', 'Bb3', 'F3', 'D3', 'Bb2'], strings: [['F3', 'Bb3', 'D4']] },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln]. Das Motiv ist ein staunender Sprung nach oben.
const FIRST = {
  chords: ['F', 'Dm7', 'Bb', 'Csus-C7'],
  melody: [
    [['C5', 2], ['A5', 4], ['G5', 1], ['F5', 1]],
    [['A5', 3], ['F5', 1], ['D5', 4]],
    [['D5', 2], ['Bb5', 4], ['A5', 1], ['G5', 1]],
    [['F5', 4], ['E5', 4]],
  ],
};
const MIDDLE = {
  chords: ['Bb', 'F/A', 'Gm7', 'C7'],
  melody: [
    [['F5', 2], ['D6', 4], ['C6', 1], ['Bb5', 1]],
    [['C6', 3], ['A5', 1], ['F5', 4]],
    [['G5', 2], ['Bb5', 2], ['D6', 3], ['C6', 1]],
    [['C6', 4], ['Bb5', 2], ['G5', 2]],
  ],
};
const CLOSE = [
  { chords: ['F'], melody: [[['F5', 6], ['C5', 2]]], step: STEP, lead: 0.54 },
  { chords: ['Bb/F'], melody: [[['D5', 2], ['Bb5', 6]]], step: 0.56, lead: 0.5 },
];

export function mondnacht(only) {
  const band = new Band(76, 2412, only);

  // Der Schlitten zieht vorbei: Schellen im Trab, von links nach rechts, erst näher, dann ferner.
  for (let i = 0; i < 18; i++) {
    const at = 0.15 + i * 0.25;
    const pass = at / 4.5;
    const near = Math.sin(Math.PI * Math.min(1, pass)) ** 1.5;
    band.bells(at, (i % 2 ? 0.16 : 0.3) * (0.25 + near), { pan: -0.85 + 1.7 * pass, reverb: 0.7 });
  }
  // Sternenstaub rieselt hinter ihm herab.
  const dust = ['A7', 'F7', 'G7', 'D7', 'C7', 'A6', 'D7', 'G6', 'C7', 'F6', 'A6', 'D6'];
  dust.forEach((note, i) => band.celesta(note, 1 + i * 0.27 + band.late(0.08), 0.16 + (i % 3) * 0.03, { reverb: 0.85 }));

  // Der Nachthimmel: Die Streicher kommen aus der Stille.
  band.strings(['F3', 'C4', 'G4'], 0.1, 3.6, { attack: 2.6, release: 2, bright: 0.3, level: 0.9 });
  // Die Kamera sinkt ins Dorf: Die Harfe steigt langsam ab.
  band.strings(['D3', 'F3', 'A3', 'C4'], 3.5, 3.2, { attack: 1.2, release: 1.6, bright: 0.35 });
  ['C5', 'A4', 'F4', 'D4', 'A3', 'D3'].forEach((note, i) => band.harp(note, 3.6 + i * 0.62, 0.34 - i * 0.008, 3.5));
  // Die Lichter gehen an: drei Wellen nach oben, jede etwas heller, dann rauscht die Harfe auf.
  band.strings(['G3', 'C4', 'F4'], 6.9, 2.5, { attack: 1.1, release: 1.2, bright: 0.5 });
  band.harp('C3', 7.2, 0.4, 2.4);
  [
    ['C5', 'F5', 'G5', 'C6'],
    ['F5', 'G5', 'C6', 'F6'],
    ['G5', 'C6', 'F6', 'G6', 'C7'],
  ].forEach((wave, w) =>
    wave.forEach((note, i) => band.celesta(note, 6.6 + w * 0.9 + i * 0.13, 0.2 + w * 0.05 + i * 0.01, { reverb: 0.75 })),
  );
  const run = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'Bb4', 'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'Bb5'];
  run.forEach((note, i) => {
    const share = i / run.length;
    band.harp(note, 8.5 + 1.1 * share ** 0.85, 0.18 + 0.22 * share, 1.6, { reverb: 0.5 });
  });

  // Thema, Mittelteil und Wiederkehr mit je vier Takten
  let at = THEME_AT;
  at = band.bars(at, FIRST, CHORDS, { step: STEP, harp: 0.9, strings: 0.9 });
  at = band.bars(at, MIDDLE, CHORDS, { step: STEP, harp: 1.05, strings: 1.25, bright: 0.58, lead: 0.7 });
  at = band.bars(at, FIRST, CHORDS, { step: STEP, strings: 1.1, bright: 0.5, lead: 0.66, octave: 0.4 });

  // Ausklang: Das Motiv klingt noch einmal an, in der Ferne läuten die Schellen.
  const farewell = at;
  for (const bar of CLOSE) at = band.bars(at, bar, CHORDS, { step: bar.step, harp: 0.8, lead: bar.lead });
  for (let i = 0; i < 12; i++) band.bells(farewell + 1 + i * 0.5, 0.1 * (1 - i / 14), { pan: 0.5, reverb: 0.95 });
  band.strings(['F3', 'C4', 'F4', 'A4'], at - 0.2, 3.6, { attack: 0.9, release: 3.2, bright: 0.4 });
  ['F2', 'C3', 'F3', 'A3', 'C4', 'F4', 'A4', 'C5'].forEach((note, i) =>
    band.harp(note, at + i * 0.05, 0.4 + i * 0.01, 6, { reverb: 0.5 }),
  );
  band.celesta('A5', at + 0.4, 0.5);
  [['C6', 1.3], ['F6', 1.9], ['A6', 2.5], ['F7', 3.4]].forEach(([note, wait], i) =>
    band.celesta(note, at + wait, 0.34 - i * 0.04, { reverb: 0.8 }),
  );

  return band.track.master();
}
