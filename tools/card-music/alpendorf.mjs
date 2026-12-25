import { Band } from './synth.mjs';

// „Stille Nacht“ für die Alpendorf-Karte, eigener Satz in C-Dur im Sechsachteltakt.
// Die Melodie schrieb Franz Xaver Gruber 1818 in Oberndorf bei Salzburg, sie ist gemeinfrei.
// Wie damals begleitet ein Zupfinstrument: Die Harfe spielt hier, was Gruber der Gitarre gab.
//
// Der Film ist gleich aufgebaut wie beim Winterwald: vier Takte Einleitung bis 9,6 Sekunden,
// dann beginnt mit dem Aufleuchten des Baums die Strophe.

const THEME_AT = 9.6;
const STEP = 0.4;

const CHORDS = {
  C: { harp: ['C3', 'G3', 'C4', 'E4', 'C4', 'G3'], strings: [['G3', 'C4', 'E4']] },
  'F/C': { harp: ['C3', 'F3', 'A3', 'C4', 'A3', 'F3'], strings: [['F3', 'A3', 'C4']] },
  F: { harp: ['F2', 'C3', 'F3', 'A3', 'F3', 'C3'], strings: [['F3', 'A3', 'C4']] },
  G7: { harp: ['G2', 'D3', 'F3', 'B3', 'F3', 'D3'], strings: [['F3', 'G3', 'B3', 'D4']] },
  'C-G7': {
    harp: ['G2', 'E3', 'C4', 'G2', 'F3', 'B3'],
    strings: [['G3', 'C4', 'E4'], ['F3', 'G3', 'B3', 'D4']],
    split: 3,
  },
};

const CALL = [['G5', 1.5], ['A5', 0.5], ['G5', 1], ['E5', 3]];
const ANSWER = [['A5', 2], ['A5', 1], ['C6', 1.5], ['B5', 0.5], ['A5', 1]];
const VERSE = {
  chords: ['C', 'C', 'G7', 'C', 'F', 'C', 'F', 'C', 'G7', 'C', 'C-G7', 'C'],
  melody: [
    CALL,
    CALL,
    [['D6', 2], ['D6', 1], ['B5', 3]],
    [['C6', 2], ['C6', 1], ['G5', 3]],
    ANSWER,
    CALL,
    ANSWER,
    CALL,
    [['D6', 2], ['D6', 1], ['F6', 1.5], ['D6', 0.5], ['B5', 1]],
    [['C6', 3], ['E6', 3]],
    [['C6', 1], ['G5', 1], ['E5', 1], ['G5', 1.5], ['F5', 0.5], ['D5', 1]],
    [['C5', 6]],
  ],
};
/** Die letzte Zeile noch einmal, mit einer zweiten Stimme in Terzen und Sexten und zum Schluss langsamer */
const REPRISE = [
  {
    chords: ['G7', 'C'],
    melody: VERSE.melody.slice(8, 10),
    second: [
      [['B5', 2], ['B5', 1], ['D6', 1.5], ['B5', 0.5], ['G5', 1]],
      [['G5', 3], ['C6', 3]],
    ],
    step: STEP,
  },
  {
    chords: ['C-G7'],
    melody: VERSE.melody.slice(10, 11),
    second: [[['E5', 1], ['E5', 1], ['C5', 1], ['B4', 1.5], ['D5', 0.5], ['B4', 1]]],
    step: 0.46,
  },
];

export function alpendorf(only) {
  const band = new Band(55, 1818, only);
  const intro = (bar, eighth = 0) => (bar * 6 + eighth) * STEP;

  // Einleitung: Die Harfe beginnt allein, die Streicher kommen leise dazu.
  band.strings(['G3', 'C4', 'E4'], 0.6, 4, { attack: 2.6, release: 1.8, bright: 0.3, level: 0.8 });
  band.strings(['F3', 'A3', 'C4'], intro(1) - 0.2, 2.2, { attack: 0.9, release: 1.4, bright: 0.35, level: 0.8 });
  band.strings(['G3', 'C4', 'E4'], intro(2) - 0.2, 2.2, { attack: 0.9, release: 1.4, bright: 0.35, level: 0.8 });
  band.strings(['F3', 'G3', 'B3', 'D4'], intro(3) - 0.2, 2.2, { attack: 0.9, release: 1.2, bright: 0.45 });
  ['C', 'F/C', 'C', 'G7'].forEach((name, bar) =>
    CHORDS[name].harp.forEach((note, i) => {
      // Im letzten Takt macht die zweite Hälfte dem Aufrauschen Platz.
      if (bar === 3 && i > 2) return;
      band.harp(note, intro(bar, i), (i === 0 ? 0.42 : 0.3) + bar * 0.02, (i === 0 ? 6 : 4) * STEP);
    }),
  );
  [['G6', 0, 4], ['A6', 1, 2], ['F6', 1, 5], ['E6', 2, 2], ['G6', 2, 5], ['D6', 3, 1]].forEach(
    ([note, bar, eighth]) => band.celesta(note, intro(bar, eighth), 0.28, { reverb: 0.8 }),
  );
  // Die Lichter gehen an: Die Harfe rauscht nach oben, darüber glitzert es.
  const run = ['G3', 'A3', 'B3', 'C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4', 'C5', 'D5', 'E5', 'F5'];
  run.forEach((note, i) => {
    const share = i / run.length;
    band.harp(note, intro(3, 3) + 1.2 * share ** 0.85, 0.2 + 0.24 * share, 1.6, { reverb: 0.5 });
  });
  ['G6', 'B6', 'D7', 'F7', 'G7'].forEach((note, i) =>
    band.celesta(note, THEME_AT - 0.42 + i * 0.08, 0.17 + i * 0.012, { reverb: 0.8 }),
  );

  // Strophe
  let at = THEME_AT;
  band.harp('C2', at, 0.5, 4);
  at = band.bars(at, VERSE, CHORDS, { step: STEP, harp: 1.05, strings: 0.9, lead: 0.66 });

  // Die letzte Zeile kehrt voller zurück und wird zum Schluss langsamer.
  for (const part of REPRISE) {
    at = band.bars(at, part, CHORDS, { step: part.step, strings: 1.25, bright: 0.58, lead: 0.68, octave: 0.35 });
  }
  band.strings(['C3', 'G3', 'C4', 'E4', 'G4'], at - 0.2, 3.6, { attack: 0.9, release: 3.2, bright: 0.4 });
  ['C2', 'G2', 'C3', 'E3', 'G3', 'C4', 'E4', 'G4', 'C5'].forEach((note, i) =>
    band.harp(note, at + i * 0.05, 0.4 + i * 0.01, 6, { reverb: 0.5 }),
  );
  band.celesta('C5', at + 0.4, 0.55);
  band.celesta('E5', at + 0.4, 0.3);
  [['G5', 1.3], ['C6', 1.9], ['E6', 2.5], ['C7', 3.4]].forEach(([note, wait], i) =>
    band.celesta(note, at + wait, 0.34 - i * 0.04, { reverb: 0.8 }),
  );

  return band.track.master();
}
