import { Band } from './synth.mjs';

// „Nachtlied am Bach“, eigenes Stück für die Winterbach-Karte. G-Dur, Sechsachteltakt.
//
// Still und weit, eher Abendlied als Festmusik, ohne Glocken und Glitzern. Die Harfe fließt in
// Achteln wie das Wasser, eine Flöte singt die Melodie. Während des Gleitflugs über den Bach
// liegt nur ein dunkler Klang (0 bis 7,4 s). Wenn die Wolken aufreißen, hellt er sich auf, und
// bei 9,6 Sekunden beginnt mit dem Gruß das Thema. Zwei Takte dauern so lang wie die Filmschleife.

const THEME_AT = 9.6;
const STEP = 1 / 3;

const CHORDS = {
  G: { harp: ['G2', 'D3', 'G3', 'B3', 'D4', 'B3'], strings: [['G3', 'B3', 'D4']] },
  Em: { harp: ['E2', 'B2', 'E3', 'G3', 'B3', 'G3'], strings: [['E3', 'G3', 'B3']] },
  C: { harp: ['C3', 'G3', 'C4', 'E4', 'G4', 'E4'], strings: [['G3', 'C4', 'E4']] },
  D: { harp: ['D3', 'A3', 'D4', 'F#4', 'A4', 'F#4'], strings: [['F#3', 'A3', 'D4']] },
  'G/B': { harp: ['B2', 'G3', 'B3', 'D4', 'G4', 'D4'], strings: [['G3', 'B3', 'D4']] },
  'Am7-D7': {
    harp: ['A2', 'E3', 'G3', 'D3', 'A3', 'C4'],
    strings: [['E3', 'G3', 'A3', 'C4'], ['F#3', 'A3', 'C4']],
    split: 3,
  },
  Bm: { harp: ['B2', 'F#3', 'B3', 'D4', 'F#4', 'D4'], strings: [['F#3', 'B3', 'D4']] },
  Am: { harp: ['A2', 'E3', 'A3', 'C4', 'E4', 'C4'], strings: [['E3', 'A3', 'C4']] },
  Dsus: { harp: ['D3', 'A3', 'D4', 'G4', 'A4', 'G4'], strings: [['G3', 'A3', 'D4']] },
  D7: { harp: ['D3', 'A3', 'C4', 'F#4', 'A4', 'F#4'], strings: [['F#3', 'A3', 'C4']] },
  'C/G': { harp: ['G2', 'E3', 'G3', 'C4', 'E4', 'C4'], strings: [['G3', 'C4', 'E4']] },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln]. Die Linie sinkt in Ruhe und hebt sich einmal weit.
const FIRST = {
  chords: ['G', 'Em', 'C', 'D', 'G/B', 'C', 'Am7-D7', 'G'],
  melody: [
    [['D5', 3], ['B4', 2], ['G4', 1]],
    [['G4', 2], ['A4', 1], ['B4', 3]],
    [['E5', 3], ['C5', 2], ['G4', 1]],
    [['A4', 4], ['B4', 1], ['C5', 1]],
    [['D5', 3], ['G5', 3]],
    [['E5', 4], ['C5', 2]],
    [['C5', 3], ['A4', 2], ['F#4', 1]],
    [['G4', 6]],
  ],
};
const MIDDLE = {
  chords: ['Em', 'Bm', 'C', 'G', 'Am', 'C', 'Dsus', 'D7'],
  melody: [
    [['B4', 3], ['E5', 3]],
    [['D5', 4], ['B4', 2]],
    [['C5', 3], ['E5', 3]],
    [['D5', 4], ['B4', 2]],
    [['A4', 3], ['C5', 3]],
    [['E5', 3], ['G5', 3]],
    [['G5', 6]],
    [['F#5', 4], ['E5', 2]],
  ],
};
const CLOSE = [
  { chords: ['C/G'], melody: [[['E5', 3], ['C5', 3]]], step: 0.36 },
  { chords: ['G'], melody: [[['D5', 3], ['B4', 3]]], step: 0.4 },
];

export function winterbach(only) {
  const band = new Band(74, 1771, only);

  // Gleitflug über den Bach unter verhangenem Himmel: tief, dunkel, kaum Bewegung.
  band.strings(['G2', 'D3', 'G3'], 0.1, 7.2, { attack: 3, release: 2.2, bright: 0.15, level: 1.1 });
  band.strings(['D4', 'E4'], 2.4, 4.8, { attack: 2.4, release: 2, bright: 0.2, level: 0.6 });
  const water = ['G2', 'D3', 'G3', 'D3', 'E3', 'D3'];
  for (let i = 0; i < 21; i++) band.harp(water[i % 6], 0.6 + i * STEP, 0.2 + (i % 6 === 0 ? 0.07 : 0), 1.2);
  // Die Wolken reißen auf, der Mond steht über dem Tal: Der Klang öffnet sich nach oben.
  band.strings(['D3', 'A3', 'D4', 'G4'], 7.2, 2.3, { attack: 1.4, release: 1.3, bright: 0.55, level: 1.1 });
  band.strings(['A4', 'D5'], 7.6, 1.9, { attack: 1.4, release: 1.3, bright: 0.6, level: 0.7 });
  ['D3', 'A3', 'D4', 'G4', 'A4', 'D5', 'G5'].forEach((note, i) =>
    band.harp(note, 7.6 + i * 0.27, 0.26 + i * 0.03, 2.4, { reverb: 0.5 }),
  );

  // Thema, Mittelteil und Wiederkehr mit je acht Takten
  let at = THEME_AT;
  band.harp('G2', at, 0.5, 4);
  at = band.bars(at, FIRST, CHORDS, { step: STEP, voice: 'flute', harp: 0.85, strings: 1, lead: 0.62 });
  at = band.bars(at, MIDDLE, CHORDS, { step: STEP, voice: 'flute', strings: 1.3, bright: 0.55, lead: 0.7 });
  at = band.bars(at, FIRST, CHORDS, { step: STEP, voice: 'flute', harp: 0.95, strings: 1.2, bright: 0.5, lead: 0.64 });

  // Ausklang: langsamer werden und in der Tiefe zur Ruhe kommen.
  for (const bar of CLOSE) {
    at = band.bars(at, bar, CHORDS, { step: bar.step, voice: 'flute', harp: 0.75, lead: 0.52 });
  }
  band.strings(['G2', 'D3', 'G3', 'B3', 'D4'], at - 0.2, 4, { attack: 1, release: 3.4, bright: 0.35 });
  ['G2', 'D3', 'G3', 'B3', 'D4', 'G4'].forEach((note, i) => band.harp(note, at + i * 0.09, 0.36, 6, { reverb: 0.5 }));
  band.flute('G4', at + 0.3, 0.5, 3.4);

  return band.track.master();
}
