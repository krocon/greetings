import { Band } from './synth.mjs';

// „Kaminpanne“, eigenes heiteres Stück für die Karte mit dem Weihnachtsmann im Schornstein. G-Dur.
//
// Die Einleitung erzählt den Film mit: stille Mondnacht mit fernen Schellen (0 bis 2 s), die
// Rentiere starren, dazu schleicht ein Pizzicato (ab 2 s), bei 3,6 s das „Hoppla“: Töne purzeln
// abwärts und landen dumpf. Holzblock und kurze Töne begleiten die Strampler (3,6 bis 5,0 und
// 7,8 bis 8,8 s), bei 5,6 s pufft der Ruß, bei 6,4 s halten alle den Atem an. Mit dem Gruß bei
// 9,6 Sekunden beginnt ein warmes, festliches Thema, das am Ende jeder Zeile zwinkert.

const THEME_AT = 9.6;
const STEP = 0.2;

/** Begleitung im Wechsel: Bass auf Eins und Drei, gezupfter Akkord auf Zwei und Vier. */
const hop = (bass, other, chord) => ({ harp: [bass, null, chord, null, other, null, chord, null], strings: [chord] });
const CHORDS = {
  G: hop('G2', 'D3', ['B3', 'D4', 'G4']),
  C: hop('C3', 'G2', ['C4', 'E4', 'G4']),
  Em: hop('E2', 'B2', ['B3', 'E4', 'G4']),
  A7: hop('A2', 'E3', ['C#4', 'E4', 'G4']),
  D7: hop('D3', 'A2', ['C4', 'D4', 'F#4']),
  'G/D-D7': {
    harp: ['D3', null, ['B3', 'D4', 'G4'], null, 'A2', null, ['C4', 'D4', 'F#4'], null],
    strings: [['B3', 'D4', 'G4'], ['C4', 'D4', 'F#4']],
    split: 4,
  },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln].
const HOP = [['D5', 2], ['G5', 2], ['B5', 2], ['G5', 2]];
const NOD = [['A5', 1], ['B5', 1], ['A5', 2], ['G5', 4]];
const CLIMB = [['E5', 2], ['G5', 2], ['C6', 2], ['G5', 2]];
const FIRST = {
  chords: ['G', 'G', 'C', 'G', 'G', 'Em', 'A7', 'D7'],
  melody: [
    HOP,
    NOD,
    CLIMB,
    [['B5', 1], ['C6', 1], ['B5', 2], ['G5', 4]],
    [['D5', 2], ['G5', 2], ['B5', 2], ['D6', 2]],
    [['B5', 2], ['G5', 2], ['E5', 4]],
    [['C#6', 2], ['A5', 2], ['G5', 2], ['E5', 2]],
    [['F#5', 2], ['A5', 2], ['C6', 2], ['A5', 2]],
  ],
};
const SECOND = {
  chords: ['G', 'G', 'C', 'G', 'C', 'G/D-D7', 'G', 'G'],
  melody: [
    HOP,
    NOD,
    CLIMB,
    [['B5', 1], ['C6', 1], ['D6', 2], ['B5', 4]],
    [['C6', 2], ['B5', 1], ['A5', 1], ['G5', 2], ['E5', 2]],
    [['D5', 2], ['G5', 2], ['F#5', 2], ['A5', 2]],
    [['G5', 2], ['B5', 2], ['D6', 2], ['B5', 2]],
    [['G5', 6]],
  ],
};
const MIDDLE = {
  chords: ['C', 'G', 'D7', 'G', 'C', 'G', 'A7', 'D7'],
  melody: [
    [['E5', 4], ['G5', 4]],
    [['D5', 4], ['G5', 4]],
    [['F#5', 2], ['A5', 2], ['C6', 4]],
    [['B5', 8]],
    [['C6', 4], ['G5', 4]],
    [['B5', 4], ['D5', 4]],
    [['E5', 2], ['G5', 2], ['A5', 2], ['C#6', 2]],
    [['D6', 4], ['C6', 2], ['A5', 2]],
  ],
};

export function kaminpanne(only) {
  const band = new Band(66, 2512, only);
  /** Ein gezupfter Streicherton, kurz und trocken */
  const pizz = (note, at, velocity = 0.45) => band.harp(note, at, velocity, 0.3, { reverb: 0.3 });

  // 0 bis 2 s: stille Mondnacht, die Kamera sinkt aufs Dach, fern läuten Schellen.
  band.strings(['G3', 'D4', 'A4'], 0.05, 1.9, { attack: 1.3, release: 1.2, bright: 0.3, level: 0.9 });
  for (let i = 0; i < 5; i++) band.bells(0.2 + i * 0.4, 0.1 + i * 0.01, { pan: -0.5 + i * 0.1, reverb: 0.9 });
  [['D6', 0.6], ['B6', 1.3]].forEach(([note, at]) => band.celesta(note, at, 0.24, { reverb: 0.8 }));
  // 2,0 bis 3,4 s: Die Rentiere starren. Ein Pizzicato schleicht auf Zehenspitzen heran.
  ['G3', 'A3', 'A#3', 'B3'].forEach((note, i) => pizz(note, 2 + i * 0.4, 0.36 + i * 0.03));
  band.flute('D5', 2.9, 0.4, 0.14);
  band.flute('F5', 3.1, 0.44, 0.2);
  // 3,4 s Schwenk, 3,6 s „Hoppla“: Die Töne purzeln abwärts und landen mit einem dumpfen Schlag.
  ['E6', 'C6', 'A5', 'F#5', 'D#5', 'C5'].forEach((note, i) => band.celesta(note, 3.38 + i * 0.035, 0.32, { reverb: 0.4 }));
  band.thud(3.6, 0.9);
  pizz('C2', 3.6, 0.5);
  ['C3', 'F#3', 'A#3'].forEach((note) => pizz(note, 3.6, 0.3));
  // 3,6 bis 5,0 s: erster Strampler. Der Holzblock zappelt mit, die Geigen zupfen ratlos.
  [3.8, 4.0, 4.2, 4.4, 4.6, 4.8].forEach((at, i) => {
    band.block(at, 0.4 + (i % 2) * 0.12, i % 2 === 1);
    pizz(i % 2 ? 'E5' : 'D#5', at, 0.3);
  });
  // 5,0 bis 6,2 s: Die Beine sinken erschöpft, bei 5,6 s pufft der Ruß.
  [['D5', 5.0], ['C5', 5.2], ['A4', 5.4]].forEach(([note, at], i) => pizz(note, at, 0.36 - i * 0.04));
  band.brush(5.58, 0.45, 0.6);
  band.thud(5.6, 0.35);
  pizz('D2', 5.6, 0.5);
  [['F#3', 5.9], ['D3', 6.15]].forEach(([note, at]) => pizz(note, at, 0.28));
  // 6,4 s: Die Rentiere sehen sich an. Atempause, nur ein einzelner fragender Ton.
  band.celesta('A5', 6.42, 0.2, { reverb: 0.7 });
  // 7,3 s: wieder zum Schornstein, auf Zehenspitzen.
  ['D4', 'F#4'].forEach((note, i) => pizz(note, 7.3 + i * 0.25, 0.36));
  // 7,8 bis 8,8 s: zweiter Strampler, bei 8,4 s legt ein Rentier den Kopf schief.
  [7.8, 8.0, 8.2, 8.4, 8.6].forEach((at, i) => {
    band.block(at, 0.42 + (i % 2) * 0.12, i % 2 === 1);
    pizz(i % 2 ? 'F#5' : 'E5', at, 0.3);
  });
  band.flute('A5', 8.4, 0.42, 0.1);
  band.flute('C6', 8.52, 0.46, 0.22);
  // 8,8 bis 9,6 s: Anlauf zum Thema, die Schellen kommen näher.
  band.strings(['C4', 'D4', 'F#4', 'A4'], 8.7, 0.8, { attack: 0.6, release: 0.3, bright: 0.6, level: 1.1 });
  ['D4', 'E4', 'F#4', 'A4', 'C5', 'D5', 'F#5', 'A5'].forEach((note, i) => pizz(note, 8.8 + i * 0.1, 0.34 + i * 0.03));
  [9.0, 9.2, 9.4].forEach((at, i) => band.bells(at, 0.2 + i * 0.07, { pan: -0.2, reverb: 0.5 }));

  // Ab 9,6 s das Thema: gezupfter Bass im Wechsel, Schellen auf Zwei und Vier, Flöte und Celesta singen.
  let at = THEME_AT;
  const festive = (section, options) => {
    const from = at;
    at = band.bars(at, section, CHORDS, { step: STEP, voice: 'flute', ring: 1.6, octave: 0.32, ...options });
    for (let time = from + 2 * STEP; time < at - 0.01; time += 4 * STEP) band.bells(time, 0.16, { pan: 0.25, reverb: 0.45 });
    // Das Schmunzeln: zwei Holzblockschläge am Ende jeder Zeile
    for (let line = from + 4 * 8 * STEP; line <= at + 0.01; line += 4 * 8 * STEP) {
      band.block(line - 2 * STEP, 0.36, false);
      band.block(line - STEP, 0.42, true);
    }
  };
  band.thud(at, 0.3);
  festive(FIRST, { harp: 0.95, strings: 0.9, lead: 0.64 });
  festive(SECOND, { strings: 1.1, bright: 0.5, lead: 0.68 });
  at = band.bars(at, MIDDLE, CHORDS, { step: STEP, voice: 'flute', ring: 3, harp: 0.8, strings: 1.5, bright: 0.52, lead: 0.6 });
  festive(SECOND, { harp: 1.05, strings: 1.3, bright: 0.56, lead: 0.7, octave: 0.4 });

  // Schluss: ein letzter Hüpfer, der Akkord, und ganz am Ende noch ein Tock.
  const end = at - 8 * STEP;
  band.strings(['G3', 'B3', 'D4', 'G4'], end, 2.2, { attack: 0.2, release: 2.4, bright: 0.5, level: 1.2 });
  ['G2', 'D3', 'G3', 'B3', 'D4', 'G4'].forEach((note, i) => band.harp(note, end + 6 * STEP + i * 0.03, 0.34, 4, { reverb: 0.5 }));
  ['G6', 'B6', 'D7'].forEach((note, i) => band.celesta(note, end + 6 * STEP + 0.2 + i * 0.1, 0.28, { reverb: 0.8 }));
  band.bells(end + 6 * STEP, 0.3, { reverb: 0.6 });
  band.block(end + 12 * STEP, 0.4, true);

  return band.track.master();
}
