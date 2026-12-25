import { Band } from './synth.mjs';

// „Kullerei“, eigenes Stück für die Osterkarte. D-Dur, Sechsachteltakt, eine Achtel dauert 0,2 Sekunden.
//
// Hell, leicht und rollend wie das Ei im Film: gezupfte Saiten laufen in Sechsachteln, eine Flöte
// spielt die Melodie, ein Holzblock klopft, wo das Ei anstößt. Nichts daran ist weihnachtlich.
// Die Einleitung folgt dem Film auf den Schlag (ein Schlag sind drei Achtel, 0,6 s):
//   0,3 s  das Küken schubst (zwei Klopfer)      0,6 s  das Ei kippt über den Korbrand und fällt
//   1,2 s  es landet im Gras und rollt los       3,0 s  hinein in den hohlen Stamm, 3,6 s wieder heraus
//   5,4 s  Sprung über den Maulwurfshügel        6,0 s  es setzt auf und rollt weiter
//   9,2 s  Hüpfer über den Nestrand              9,6 s  es landet im Nest: Der Gruß erscheint, das Thema beginnt
// Dieselben Zeiten stehen oben in tools/card-film/kullerei.py. Wer eine Seite ändert, muss die andere mitziehen.

const THEME_AT = 9.6;
const STEP = 0.2;

// Die Harfe rollt je Takt einmal hinauf und hinunter, auf der Eins liegt der Bass darunter.
const CHORDS = {
  D: { harp: [['D2', 'D3'], 'A3', 'F#4', 'A3', 'D4', 'F#4'], strings: [['F#3', 'A3', 'D4']] },
  G: { harp: [['G2', 'G3'], 'B3', 'D4', 'G3', 'B3', 'D4'], strings: [['G3', 'B3', 'D4']] },
  'D/F#': { harp: [['F#2', 'F#3'], 'A3', 'D4', 'A3', 'D4', 'F#4'], strings: [['F#3', 'A3', 'D4']] },
  Em: { harp: [['E2', 'E3'], 'G3', 'B3', 'E3', 'G3', 'B3'], strings: [['E3', 'G3', 'B3']] },
  A7: { harp: [['A2', 'E3'], 'G3', 'C#4', 'E3', 'G3', 'C#4'], strings: [['E3', 'G3', 'C#4']] },
  E7: { harp: [['E2', 'E3'], 'G#3', 'D4', 'B3', 'D4', 'G#3'], strings: [['E3', 'G#3', 'D4']] },
  Bm: { harp: [['B2', 'F#3'], 'B3', 'D4', 'F#3', 'B3', 'D4'], strings: [['F#3', 'B3', 'D4']] },
};

// Melodie der Flöte: je Takt eine Liste aus [Ton, Länge in Achteln]. Das Motiv hüpft hinauf und kullert herunter.
const FIRST = {
  chords: ['D', 'D', 'G', 'D/F#', 'Em', 'A7', 'A7', 'D'],
  melody: [
    [['F#5', 1], ['A5', 1], ['D6', 1], ['C#6', 1], ['B5', 1], ['A5', 1]],
    [['F#5', 2], ['A5', 1], ['F#5', 3]],
    [['G5', 1], ['B5', 1], ['D6', 1], ['E6', 1], ['D6', 1], ['B5', 1]],
    [['A5', 2], ['F#5', 1], ['A5', 3]],
    [['G5', 1], ['B5', 1], ['E6', 1], ['D6', 1], ['B5', 1], ['G5', 1]],
    [['A5', 1], ['C#6', 1], ['E6', 1], ['G6', 1], ['E6', 1], ['C#6', 1]],
    [['E6', 2], ['C#6', 1], ['A5', 1], ['B5', 1], ['C#6', 1]],
    [['D6', 6]],
  ],
};
const MIDDLE = {
  chords: ['G', 'D/F#', 'Em', 'A7', 'G', 'D/F#', 'E7', 'A7'],
  melody: [
    [['B5', 3], ['D6', 2], ['B5', 1]],
    [['A5', 3], ['F#5', 2], ['A5', 1]],
    [['G5', 3], ['B5', 2], ['G5', 1]],
    [['A5', 2], ['B5', 1], ['C#6', 3]],
    [['D6', 3], ['G6', 2], ['D6', 1]],
    [['F#6', 3], ['D6', 2], ['A5', 1]],
    [['E6', 1], ['G#5', 1], ['B5', 1], ['E6', 1], ['D6', 1], ['B5', 1]],
    [['C#6', 2], ['E6', 1], ['A5', 3]],
  ],
};
// Zweite Stimme für die Wiederkehr: Das Cello singt ruhig darunter.
const UNDER = [
  [['D4', 6]], [['A3', 3], ['D4', 3]], [['B3', 6]], [['A3', 3], ['F#3', 3]], [['G3', 3], ['B3', 3]], [['A3', 6]], [['G3', 3], ['E3', 3]], [['F#3', 6]],
];

export function kullerei(only) {
  const band = new Band(75, 412, only);
  const roll = (name, at, level = 1, ring = 1.5) =>
    CHORDS[name].harp.forEach((entry, i) => {
      for (const note of [entry].flat()) band.harp(note, at + i * STEP, (i % 3 === 0 ? 0.46 : 0.32) * level, ring * STEP);
    });

  // Am Korb: Das Küken stemmt sich gegen das Ei, es kippt, fällt und landet im Gras.
  band.strings(['D3', 'A3', 'E4'], 0.0, 1.2, { attack: 0.5, release: 0.8, bright: 0.5, level: 0.7 });
  band.block(0.27, 0.42, true);
  band.block(0.45, 0.5, true);
  band.flute('A5', 0.6, 0.5, 0.14);
  ['F#6', 'D6', 'A5', 'F#5', 'D5'].forEach((note, i) => band.celesta(note, 0.66 + i * 0.1, 0.4 - i * 0.03, { reverb: 0.5 }));
  band.thud(1.2, 0.34);
  band.bass('D2', 1.2, 0.6, 0.5);

  // Es rollt los: erst leise, dann läuft die Harfe in Sechsachteln, die Flöte pfeift dazu.
  roll('D', 1.2, 0.8);
  roll('G', 2.4, 0.95, 1.2);
  [['F#5', 1.8, 1], ['A5', 2.0, 1], ['D6', 2.2, 1], ['B5', 2.4, 2], ['G5', 2.8, 1]].forEach(([note, at, length]) => band.flute(note, at, 0.46, length * STEP * 0.85));
  // Im hohlen Stamm: Die Musik duckt sich, nur Bass und Holz sind zu hören.
  band.block(3.0, 0.6);
  ['G2', 'G2', 'G2'].forEach((note, i) => band.bass(note, 3.0 + i * 0.2, 0.42, 0.16));
  band.block(3.2, 0.3);
  band.block(3.4, 0.34);
  // Wieder draußen: heller als zuvor
  ['B5', 'D6', 'G6'].forEach((note, i) => band.celesta(note, 3.6 + i * 0.05, 0.36, { reverb: 0.6 }));
  roll('D/F#', 3.6, 1.0);
  roll('Em', 4.8, 0.55, 1.0);
  [['A5', 3.6, 2], ['F#5', 4.0, 1], ['A5', 4.2, 2], ['D6', 4.6, 1], ['E6', 4.8, 1], ['G6', 5.0, 1], ['B6', 5.2, 1]].forEach(([note, at, length]) =>
    band.flute(note, at, 0.5, length * STEP * 0.85),
  );
  band.strings(['F#3', 'A3', 'D4'], 3.5, 1.8, { attack: 0.5, release: 0.6, bright: 0.5, level: 0.7 });
  // Sprung über den Maulwurfshügel: ein Lauf nach oben, oben steht die Musik kurz still, dann setzt das Ei auf.
  ['E4', 'G4', 'B4', 'E5', 'G5', 'B5', 'E6'].forEach((note, i) => band.harp(note, 5.4 + i * 0.045, 0.34 + i * 0.02, 0.9, { reverb: 0.55 }));
  band.celesta('E7', 5.72, 0.36, { reverb: 0.8 });
  band.thud(6.0, 0.3);
  band.block(6.0, 0.5);
  // Weiter den Hang hinab, dem Nest entgegen: Die Streicher öffnen sich, der Bass steigt.
  roll('A7', 6.0, 1.0);
  roll('G', 7.2, 1.05);
  [['C#6', 6.0, 2], ['A5', 6.4, 1], ['E6', 6.6, 3], ['D6', 7.2, 1], ['B5', 7.4, 1], ['G5', 7.6, 1], ['B5', 7.8, 1], ['D6', 8.0, 1], ['G6', 8.2, 1]].forEach(([note, at, length]) =>
    band.flute(note, at, 0.52, length * STEP * 0.85),
  );
  band.strings(['E3', 'G3', 'C#4'], 5.9, 1.3, { attack: 0.6, release: 0.5, bright: 0.5, level: 0.8 });
  band.strings(['G3', 'B3', 'D4', 'G4'], 7.1, 1.3, { attack: 0.6, release: 0.5, bright: 0.55, level: 0.95 });
  ['A2', 'E3', 'A3', 'C#4', 'E4', 'G4'].forEach((note, i) => band.harp(note, 8.4 + i * 0.13, 0.36 + i * 0.03, 1.2));
  band.strings(['E3', 'A3', 'C#4', 'G4'], 8.3, 1.3, { attack: 0.7, release: 0.5, bright: 0.62, level: 1.1 });
  // Hüpfer über den Nestrand, dann landet es
  ['A5', 'C#6', 'E6', 'A6'].forEach((note, i) => band.flute(note, 9.2 + i * 0.08, 0.44 + i * 0.04, 0.075));
  band.block(9.2, 0.4, true);

  // Im Nest: Der Garten blüht auf. Thema, Echo, Mittelteil, Wiederkehr und noch einmal Mittelteil und Thema.
  const land = (time, sparkle = ['D6', 'F#6', 'A6', 'D7']) => {
    band.thud(time, 0.26);
    ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4'].forEach((note, i) => band.harp(note, time + i * 0.025, 0.4, 2.2));
    sparkle.forEach((note, i) => band.celesta(note, time + 0.02 + i * 0.07, 0.34, { reverb: 0.7 }));
  };
  const play = { step: STEP, voice: 'flute', ring: 1.5 };
  let at = THEME_AT;
  land(at);
  // Blüten gehen auf: einzelne helle Tupfer über dem ersten Durchgang
  [[0, 4, 'A6'], [1, 3, 'F#6'], [2, 4, 'B6'], [3, 3, 'A6'], [4, 4, 'G6'], [5, 4, 'C#7'], [7, 3, 'F#6']].forEach(([bar, eighth, note]) =>
    band.celesta(note, at + (bar * 6 + eighth) * STEP, 0.26, { reverb: 0.75 }),
  );
  at = band.bars(at, FIRST, CHORDS, { ...play, harp: 1.0, strings: 0.75, lead: 0.66 });
  // Das Klavier wiederholt das Thema leiser, wie ein Echo aus dem Garten.
  at = band.bars(at, FIRST, CHORDS, { ...play, voice: 'piano', harp: 0.85, strings: 0.5, lead: 0.5 });
  at = band.bars(at, MIDDLE, CHORDS, { ...play, harp: 0.9, strings: 1.05, bright: 0.55, lead: 0.6 });
  land(at);
  [0, 2, 4, 6].forEach((bar) => [0, 3].forEach((eighth) => band.block(at + (bar * 6 + eighth) * STEP + 0.4, 0.2, eighth === 3)));
  at = band.bars(at, { ...FIRST, second: undefined }, CHORDS, { ...play, harp: 1.05, strings: 0.9, bright: 0.55, lead: 0.7, octave: 0.28 });
  // Ruhiger: Das Cello übernimmt die Melodie des Mittelteils eine Oktave tiefer, die Flöte schweigt.
  const low = MIDDLE.melody.map((bar) => bar.map(([note, length]) => [note.replace(/\d/, (d) => String(Number(d) - 2)), length]));
  at = band.bars(at, { chords: MIDDLE.chords, melody: low }, CHORDS, { ...play, voice: 'cello', harp: 0.8, strings: 0.9, lead: 0.62 });
  land(at, ['A6', 'D7', 'F#7']);
  UNDER.forEach((bar, i) => {
    let eighths = 0;
    for (const [note, length] of bar) {
      band.cello(note, at + (i * 6 + eighths) * STEP, 0.4, length * STEP);
      eighths += length;
    }
  });
  at = band.bars(at, FIRST, CHORDS, { ...play, harp: 1.1, strings: 1.0, bright: 0.6, lead: 0.72, octave: 0.3 });

  // Schluss: Das Motiv kullert ein letztes Mal herunter und bleibt liegen.
  [['D6', 0], ['A5', 1], ['F#5', 2], ['D5', 3]].forEach(([note, eighth]) => band.flute(note, at + eighth * STEP * 1.15, 0.56 - eighth * 0.03, STEP * 0.9));
  ['A2', 'E3', 'G3', 'C#4'].forEach((note, i) => band.harp(note, at + i * STEP * 1.15, 0.4, 0.6));
  at += 5 * STEP * 1.15;
  ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'F#4'].forEach((note, i) => band.harp(note, at + i * 0.06, 0.42, 5, { reverb: 0.5 }));
  band.flute('D5', at + 0.1, 0.5, 2.0);
  band.strings(['D3', 'A3', 'D4', 'F#4'], at - 0.1, 2.6, { attack: 0.5, release: 3, bright: 0.45, level: 1.0 });
  ['A6', 'D7'].forEach((note, i) => band.celesta(note, at + 0.9 + i * 0.5, 0.26, { reverb: 0.8 }));

  return band.track.master();
}
