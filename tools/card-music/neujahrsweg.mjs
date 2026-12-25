import { Band } from './synth.mjs';

// „Neujahrsweg“, eigener Neujahrswalzer für die Silvesterkarte mit dem Waldweg. G-Dur, Dreivierteltakt.
// Ein Takt dauert genau eine Sekunde (30 Bilder), vier Takte passen in die Filmschleife, und das
// Feuerwerk des Films zündet auf den Zählzeiten.
//
// Die Einleitung folgt dem Film: Die letzten Sekunden des alten Jahres ticken, alle zwei Sekunden
// schlägt fern eine Glocke, und dazu platzen die ersten einzelnen Raketen (2,6 / 4,6 / 6,6 s).
// Ab 7,6 s folgen sie dichter (7,6 / 8,27 / 8,6 / 8,93 s), die Harfe läuft hinauf, während der
// Schneemann den Zylinder hebt, und mit der großen Bombe und dem Gruß bei 9,6 Sekunden beginnt der Walzer.

const THEME_AT = 9.6;
const STEP = 1 / 6; // eine Achtel
const BAR = 1;

/** Walzerbegleitung: Bass auf der Eins, Akkord auf Zwei und Drei. */
const waltz = (bass, chord) => ({ harp: [bass, null, chord, null, chord, null], strings: [chord] });
const CHORDS = {
  G: waltz('G2', ['B3', 'D4', 'G4']),
  'G/D': waltz('D3', ['B3', 'D4', 'G4']),
  D7: waltz('D3', ['F#3', 'A3', 'C4']),
  'D7/A': waltz('A2', ['F#3', 'C4', 'D4']),
  C: waltz('C3', ['G3', 'C4', 'E4']),
  'C/G': waltz('G2', ['G3', 'C4', 'E4']),
  Am: waltz('A2', ['A3', 'C4', 'E4']),
  Em: waltz('E3', ['G3', 'B3', 'E4']),
  'Em/B': waltz('B2', ['G3', 'B3', 'E4']),
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln].
/** Vordersatz: Der Dreiklang steigt auf wie eine Rakete und schwingt über der Dominante aus. */
const OPEN = {
  chords: ['G', 'G/D', 'D7', 'D7/A', 'D7', 'D7/A', 'G', 'G/D'],
  melody: [
    [['D5', 2], ['G5', 2], ['B5', 2]],
    [['D6', 4], ['B5', 2]],
    [['C6', 2], ['A5', 2], ['F#5', 2]],
    [['A5', 4], ['D5', 2]],
    [['D5', 2], ['F#5', 2], ['A5', 2]],
    [['C6', 4], ['A5', 2]],
    [['B5', 2], ['G5', 2], ['D5', 2]],
    [['G5', 4], ['D5', 2]],
  ],
  second: [
    [['B4', 2], ['D5', 2], ['G5', 2]],
    [['B5', 4], ['G5', 2]],
    [['A5', 2], ['F#5', 2], ['D5', 2]],
    [['F#5', 4], ['C5', 2]],
    [['C5', 2], ['D5', 2], ['F#5', 2]],
    [['A5', 4], ['F#5', 2]],
    [['G5', 2], ['D5', 2], ['B4', 2]],
    [['D5', 4], ['B4', 2]],
  ],
};
/** Nachsatz: derselbe Anfang, dann über die Subdominante hinauf und zurück zum Grundton. */
const CLOSE = {
  chords: ['G', 'G/D', 'C', 'C/G', 'Am', 'D7', 'G', 'G'],
  melody: [
    [['D5', 2], ['G5', 2], ['B5', 2]],
    [['D6', 4], ['E6', 2]],
    [['E6', 2], ['C6', 2], ['G5', 2]],
    [['C6', 4], ['E6', 2]],
    [['E6', 2], ['D6', 1], ['C6', 1], ['A5', 2]],
    [['F#5', 2], ['A5', 2], ['C6', 2]],
    [['B5', 3], ['A5', 1], ['G5', 2]],
    [['G5', 6]],
  ],
  second: [
    [['B4', 2], ['D5', 2], ['G5', 2]],
    [['B5', 4], ['C6', 2]],
    [['C6', 2], ['G5', 2], ['E5', 2]],
    [['G5', 4], ['C6', 2]],
    [['C6', 2], ['A5', 2], ['E5', 2]],
    [['D5', 2], ['F#5', 2], ['A5', 2]],
    [['G5', 3], ['F#5', 1], ['D5', 2]],
    [['B4', 6]],
  ],
};
/** Mittelteil: ruhiger, in e-Moll beginnend, am Ende zurück zur Dominante. */
const MIDDLE = {
  chords: ['Em', 'Em/B', 'C', 'C/G', 'Am', 'D7', 'G', 'D7/A'],
  melody: [
    [['G5', 4], ['F#5', 1], ['G5', 1]],
    [['B5', 4], ['G5', 2]],
    [['E5', 2], ['G5', 2], ['C6', 2]],
    [['E6', 4], ['C6', 2]],
    [['C6', 2], ['B5', 2], ['A5', 2]],
    [['A5', 2], ['F#5', 2], ['D5', 2]],
    [['G5', 2], ['B5', 2], ['D6', 2]],
    [['D6', 3], ['C6', 1], ['A5', 2]],
  ],
};

/** Eine Bombe platzt: dumpfer Schlag in der Ferne, darüber fallende Glitzertöne und ein Knistern. */
function burst(band, at, level, notes) {
  band.thud(at, 0.7 * level);
  notes.forEach((note, i) => band.celesta(note, at + 0.02 + i * 0.045, (0.3 - i * 0.03) * (0.6 + 0.4 * level), { reverb: 0.75 }));
  band.bells(at + 0.06, 0.16 * level, { pan: 0.25, reverb: 0.7 });
}

/** Eine Rakete steigt: ein leiser, schneller Lauf nach oben, der im Zündmoment ankommt. */
function rise(band, at, level, notes) {
  notes.forEach((note, i) => band.celesta(note, at - (notes.length - i) * 0.075, (0.12 + i * 0.02) * level, { reverb: 0.6 }));
}

export function neujahrsweg(only) {
  const band = new Band(72, 2027, only);

  // 0 bis 9,6 s: Nacht auf dem Waldweg. Leise Streicher, das alte Jahr tickt aus.
  band.strings(['E3', 'B3', 'G4'], 0.0, 4.4, { attack: 1.8, release: 1.4, bright: 0.2, level: 0.8 });
  band.strings(['C3', 'G3', 'E4'], 4.4, 2.1, { attack: 1.0, release: 1.2, bright: 0.28, level: 0.9 });
  band.strings(['D3', 'A3', 'C4', 'F#4'], 6.5, 2.9, { attack: 2.4, release: 0.5, bright: 0.55, level: 1.25 });
  for (let i = 0; i < 18; i++) {
    band.block(0.6 + i * 0.5, 0.24 + i * 0.016, i % 2 === 0);
  }
  // Die Glocke schlägt alle zwei Takte, immer auf die Eins.
  ['D4', 'D4', 'D4', 'D4'].forEach((note, i) => band.bell(note, 0.6 + i * 2, 0.17 + i * 0.025));
  // Schritte der Harfe dazwischen: Sie halten den Dreiertakt schon bereit.
  [
    ['E3', 1.6], ['B3', 1.933], ['E4', 2.267], ['E3', 3.6], ['B3', 3.933], ['G4', 4.267],
    ['C3', 5.6], ['G3', 5.933], ['E4', 6.267], ['D3', 7.6], ['A3', 7.933], ['F#4', 8.267],
  ].forEach(([note, at]) => band.harp(note, at, 0.3, 1.2));

  // Die ersten einzelnen Raketen, weit weg
  rise(band, 2.6, 0.8, ['D5', 'G5', 'B5', 'D6']);
  burst(band, 2.6, 0.45, ['B6', 'G6', 'D6']);
  rise(band, 4.6, 0.9, ['E5', 'G5', 'C6', 'E6']);
  burst(band, 4.6, 0.5, ['C7', 'G6', 'E6']);
  rise(band, 6.6, 1.0, ['F#5', 'A5', 'C6', 'D6']);
  burst(band, 6.6, 0.55, ['A6', 'F#6', 'D6']);
  // Jetzt dichter: vier Bomben in anderthalb Sekunden
  rise(band, 7.6, 1.1, ['A5', 'C6', 'D6', 'F#6']);
  burst(band, 7.6, 0.65, ['D7', 'A6', 'F#6']);
  burst(band, 8.267, 0.6, ['C7', 'A6', 'F#6']);
  burst(band, 8.6, 0.7, ['D7', 'C7', 'A6']);
  band.bells(8.933, 0.2, { pan: -0.2, reverb: 0.7 });
  band.bells(9.1, 0.16, { pan: 0.3, reverb: 0.7 });
  // 8,6 bis 9,6 s: Der Schneemann hebt den Zylinder, die Harfe läuft über die Dominante hinauf.
  ['D3', 'F#3', 'A3', 'C4', 'D4', 'F#4', 'A4', 'C5', 'D5', 'F#5', 'A5', 'C6'].forEach((note, i) => {
    band.harp(note, 8.6 + i * (0.96 / 12), 0.26 + i * 0.02, 1.4, { reverb: 0.5 });
  });
  ['D6', 'E6', 'F#6'].forEach((note, i) => band.flute(note, 9.3 + i * 0.09, 0.4 + i * 0.05, 0.09));

  // 9,6 s: die große Bombe, der Gruß und der Walzer.
  burst(band, THEME_AT, 1.0, ['G7', 'D7', 'B6', 'G6']);
  band.bell('G4', THEME_AT, 0.34);

  let at = THEME_AT;
  let bars = 0;
  const dance = (section, options) => {
    const from = at;
    at = band.bars(at, section, CHORDS, { step: STEP, ring: 2.5, ...options });
    // Alle vier Takte platzt im Film die große Bombe: ein ferner Schlag mit Glitzern auf die Eins.
    for (let time = from; time < at - 0.01; time += BAR, bars++) {
      if (bars % 4 === 0 && bars > 0) burst(band, time, 0.4, ['D7', 'B6', 'G6']);
    }
  };
  dance(OPEN, { voice: 'piano', lead: 0.84, octave: 0.26, harp: 0.78, strings: 0.9, bright: 0.45 });
  dance(CLOSE, { voice: 'piano', lead: 0.86, octave: 0.28, harp: 0.8, strings: 1.05, bright: 0.5 });
  dance({ chords: MIDDLE.chords, melody: MIDDLE.melody }, { voice: 'flute', lead: 0.6, octave: 0.16, harp: 0.8, strings: 1.3, bright: 0.42 });
  dance(OPEN, { voice: 'piano', lead: 0.88, octave: 0.3, harp: 0.82, strings: 1.2, bright: 0.52 });
  dance(CLOSE, { voice: 'piano', lead: 0.9, octave: 0.32, harp: 0.85, strings: 1.3, bright: 0.55 });
  dance({ chords: MIDDLE.chords, melody: MIDDLE.melody }, { voice: 'flute', lead: 0.62, octave: 0.2, harp: 0.82, strings: 1.4, bright: 0.46 });
  dance(CLOSE, { voice: 'piano', lead: 0.94, octave: 0.36, harp: 0.9, strings: 1.45, bright: 0.58 });

  // Schluss: Der Dreiklang steigt noch einmal auf, ein letzter Schlag, dann klingt der Akkord aus.
  const end = at - BAR;
  ['G4', 'B4', 'D5', 'G5', 'B5', 'D6', 'G6'].forEach((note, i) => band.celesta(note, end + i * (2 * STEP / 2), 0.32, { reverb: 0.7 }));
  band.strings(['G2', 'D3', 'G3', 'B3', 'D4', 'G4'], end + 0.9, 2.2, { attack: 0.2, release: 2.6, bright: 0.5, level: 1.2 });
  ['G2', 'D3', 'G3', 'B3', 'D4', 'G4', 'B4'].forEach((note, i) => band.harp(note, end + 1.0 + i * 0.03, 0.34, 4, { reverb: 0.5 }));
  burst(band, end + 1.0, 0.7, ['G7', 'D7', 'B6', 'G6']);
  band.bell('G4', end + 1.0, 0.3);

  return band.track.master();
}
