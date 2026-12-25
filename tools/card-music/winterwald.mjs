import { Band } from './synth.mjs';

// „Laternenlicht“, eigenes Stück für die Winterwald-Karte. D-Dur, Dreivierteltakt.
//
// Der Ablauf folgt dem Film: Während die Kamera in den Wald fliegt, schwebt eine ruhige Einleitung
// (vier Takte, 9,6 Sekunden). Wenn der Baum aufleuchtet und der Gruß erscheint, setzt das Thema ein.
// Im Thema dauern zwei Takte 4 Sekunden, genau so lang wie die Filmschleife auf der Lichtung.

const THEME_AT = 9.6;
/** Dauer einer Achtel in der Einleitung und im Thema (75 und 90 Viertel pro Minute) */
const SLOW = 0.4;
const STEP = 1 / 3;

/** Je Takt eine Harfenfigur in Achteln und ein oder zwei Streicherakkorde. */
const CHORDS = {
  D: { harp: ['D3', 'A3', 'D4', 'F#4', 'D4', 'A3'], strings: [['A3', 'D4', 'F#4']] },
  Bm: { harp: ['B2', 'F#3', 'B3', 'D4', 'B3', 'F#3'], strings: [['F#3', 'B3', 'D4']] },
  G: { harp: ['G2', 'D3', 'G3', 'B3', 'G3', 'D3'], strings: [['G3', 'B3', 'D4']] },
  A: { harp: ['A2', 'E3', 'A3', 'C#4', 'A3', 'E3'], strings: [['E3', 'A3', 'C#4']] },
  'D/F#': { harp: ['F#2', 'D3', 'A3', 'D4', 'A3', 'D3'], strings: [['A3', 'D4', 'F#4']] },
  'Em7-A7': {
    harp: ['E2', 'B2', 'G3', 'D4', 'A2', 'G3'],
    strings: [['E3', 'G3', 'B3', 'D4'], ['E3', 'G3', 'A3', 'C#4']],
    split: 4,
  },
  'F#m': { harp: ['F#2', 'C#3', 'F#3', 'A3', 'F#3', 'C#3'], strings: [['F#3', 'A3', 'C#4']] },
  Em: { harp: ['E2', 'B2', 'E3', 'G3', 'E3', 'B2'], strings: [['E3', 'G3', 'B3']] },
  Asus: { harp: ['A2', 'E3', 'A3', 'D4', 'A3', 'E3'], strings: [['E3', 'A3', 'D4']] },
  A7: { harp: ['A2', 'E3', 'G3', 'C#4', 'G3', 'E3'], strings: [['E3', 'G3', 'A3', 'C#4']] },
  'G/D': { harp: ['D3', 'G3', 'B3', 'D4', 'B3', 'G3'], strings: [['G3', 'B3', 'D4']] },
  'Gm/D': { harp: ['D3', 'G3', 'Bb3', 'D4', 'Bb3', 'G3'], strings: [['G3', 'Bb3', 'D4']] },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln].
const FIRST = {
  chords: ['D', 'Bm', 'G', 'A', 'D/F#', 'G', 'Em7-A7', 'D'],
  melody: [
    [['F#5', 4], ['A5', 2]],
    [['B5', 3], ['A5', 1], ['F#5', 2]],
    [['G5', 4], ['B5', 2]],
    [['A5', 4], ['B5', 1], ['C#6', 1]],
    [['D6', 3], ['C#6', 1], ['A5', 2]],
    [['B5', 4], ['A5', 2]],
    [['G5', 2], ['F#5', 2], ['E5', 2]],
    [['D5', 6]],
  ],
};
const MIDDLE = {
  chords: ['Bm', 'F#m', 'G', 'D/F#', 'Em', 'G', 'Asus', 'A7'],
  melody: [
    [['F#5', 2], ['B5', 2], ['D6', 2]],
    [['C#6', 4], ['A5', 2]],
    [['D6', 2], ['B5', 2], ['G5', 2]],
    [['A5', 4], ['F#5', 2]],
    [['E5', 2], ['G5', 2], ['B5', 2]],
    [['D6', 4], ['E6', 2]],
    [['D6', 6]],
    [['C#6', 4], ['A5', 2]],
  ],
};
/** Ausklang, jeder Takt etwas langsamer als der davor */
const CLOSE = [
  { chords: ['G/D'], melody: [[['B5', 4], ['G5', 2]]], step: STEP, lead: 0.56 },
  { chords: ['D'], melody: [[['A5', 6]]], step: 0.36, lead: 0.52 },
  { chords: ['Gm/D'], melody: [[['Bb5', 4], ['G5', 2]]], step: 0.4, lead: 0.5 },
];

export function winterwald(only) {
  const band = new Band(72, 1224, only);
  const intro = (bar, eighth = 0) => (bar * 6 + eighth) * SLOW;

  // Einleitung: Die Streicher kommen aus der Stille, die Harfe steigt langsam auf.
  band.strings(['D3', 'A3', 'E4', 'F#4'], 0.1, 4.5, { attack: 3.2, release: 2, bright: 0.3, level: 0.9 });
  band.strings(['D3', 'G3', 'B3', 'E4'], intro(2) - 0.3, 2.3, { attack: 1.2, release: 1.6, bright: 0.35 });
  band.strings(['E3', 'G3', 'A3', 'D4'], intro(3) - 0.3, 2.3, { attack: 1, release: 1.2, bright: 0.45 });
  ['D3', 'A3', 'E4', 'F#4', 'A4', 'D5'].forEach((note, i) => band.harp(note, intro(0, i * 2), 0.3 + i * 0.012, 4));
  ['D3', 'G3', 'B3'].forEach((note, i) => band.harp(note, intro(2, i * 2), 0.32, 3));
  ['A2', 'E3', 'G3', 'A3'].forEach((note, i) => band.harp(note, intro(3, i), 0.34, 2.5));
  // Einzelne hohe Töne wie fallende Flocken
  [
    ['A6', 0, 3], ['F#6', 1, 1], ['E6', 1, 4], ['B6', 2, 1],
    ['G6', 2, 3], ['E6', 2, 5], ['D6', 3, 1],
  ].forEach(([note, bar, eighth]) => band.celesta(note, intro(bar, eighth), 0.3, { reverb: 0.8 }));
  // Der Baum leuchtet auf: Die Harfe rauscht nach oben, darüber glitzert es.
  const run = ['D4', 'E4', 'F#4', 'G4', 'A4', 'B4', 'C#5', 'D5', 'E5', 'F#5', 'G5', 'A5', 'B5', 'C#6'];
  run.forEach((note, i) => {
    const share = i / run.length;
    band.harp(note, intro(3, 3) + 1.2 * share ** 0.85, 0.2 + 0.24 * share, 1.6, { reverb: 0.5 });
  });
  ['A6', 'B6', 'D7', 'E7', 'F#7', 'A7'].forEach((note, i) =>
    band.celesta(note, THEME_AT - 0.5 + i * 0.08, 0.17 + i * 0.012, { reverb: 0.8 }),
  );

  // Thema, Mittelteil und Wiederkehr mit je acht Takten
  let at = THEME_AT;
  band.harp('D2', at, 0.55, 4);
  at = band.bars(at, FIRST, CHORDS, { step: STEP, harp: 0.9, strings: 0.85 });
  at = band.bars(at, MIDDLE, CHORDS, { step: STEP, harp: 1.08, strings: 1.25, bright: 0.6, lead: 0.72 });
  band.harp('D2', at, 0.5, 4);
  at = band.bars(at, FIRST, CHORDS, { step: STEP, strings: 1.1, bright: 0.52, lead: 0.66, octave: 0.42 });

  // Ausklang: Die Musik wird langsamer und endet mit einem aufgefächerten Akkord.
  for (const bar of CLOSE) at = band.bars(at, bar, CHORDS, { step: bar.step, harp: 0.8, lead: bar.lead });
  band.strings(['D3', 'A3', 'D4', 'F#4', 'A4'], at - 0.2, 3.6, { attack: 0.9, release: 3.2, bright: 0.4 });
  ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'F#4', 'A4', 'D5'].forEach((note, i) =>
    band.harp(note, at + i * 0.05, 0.4 + i * 0.01, 6, { reverb: 0.5 }),
  );
  band.celesta('F#5', at + 0.4, 0.5);
  [['A5', 1.3], ['D6', 1.9], ['F#6', 2.5], ['D7', 3.4]].forEach(([note, wait], i) =>
    band.celesta(note, at + wait, 0.34 - i * 0.04, { reverb: 0.8 }),
  );

  return band.track.master();
}
