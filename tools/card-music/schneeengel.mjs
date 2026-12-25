import { Band } from './synth.mjs';

// „Sternenlicht“, eigenes Stück für die Schneeengel-Karte. A-Dur, Viervierteltakt.
//
// Still und andächtig wie ein Choral: Die Streicher tragen, die Harfe geht in ruhigen Vierteln,
// die Celesta singt. Im Nachtflug zur Waldkapelle läutet fern ihr Glöckchen (0 bis 7,4 s).
// Wenn das Sternenlicht auf die Schneeengel fällt, blüht der Klang auf und Funken steigen
// (ab 7,4 s). Bei 9,6 Sekunden beginnt mit dem Gruß das Thema.

const THEME_AT = 9.6;
const STEP = 5 / 12;

const CHORDS = {
  A: { harp: ['A2', null, 'E3', null, 'A3', null, 'C#4', null], strings: [['A3', 'C#4', 'E4']] },
  'D/A': { harp: ['A2', null, 'F#3', null, 'A3', null, 'D4', null], strings: [['A3', 'D4', 'F#4']] },
  'A/C#': { harp: ['C#3', null, 'E3', null, 'A3', null, 'E4', null], strings: [['A3', 'C#4', 'E4']] },
  E: { harp: ['E2', null, 'B2', null, 'E3', null, 'G#3', null], strings: [['G#3', 'B3', 'E4']] },
  'F#m': { harp: ['F#2', null, 'C#3', null, 'F#3', null, 'A3', null], strings: [['F#3', 'A3', 'C#4']] },
  D: { harp: ['D3', null, 'A3', null, 'D4', null, 'F#4', null], strings: [['F#3', 'A3', 'D4']] },
  'Bm7-E7': {
    harp: ['B2', null, 'F#3', null, 'E3', null, 'G#3', null],
    strings: [['F#3', 'A3', 'B3', 'D4'], ['G#3', 'B3', 'D4', 'E4']],
    split: 4,
  },
  Bm: { harp: ['B2', null, 'F#3', null, 'B3', null, 'D4', null], strings: [['F#3', 'B3', 'D4']] },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln].
const HYMN = {
  chords: ['A', 'D/A', 'A/C#', 'E', 'F#m', 'D', 'Bm7-E7', 'A'],
  melody: [
    [['E5', 4], ['A5', 4]],
    [['F#5', 2], ['A5', 2], ['F#5', 4]],
    [['E5', 4], ['C#5', 4]],
    [['B4', 6], ['E5', 2]],
    [['A5', 4], ['C#6', 4]],
    [['D6', 2], ['C#6', 2], ['A5', 4]],
    [['B5', 4], ['G#5', 4]],
    [['A5', 8]],
  ],
};
const MIDDLE = {
  chords: ['D', 'A/C#', 'Bm', 'E'],
  melody: [
    [['F#5', 2], ['A5', 2], ['D6', 4]],
    [['C#6', 4], ['A5', 4]],
    [['B5', 2], ['D6', 2], ['F#6', 4]],
    [['E6', 4], ['B5', 2], ['G#5', 2]],
  ],
};
const RETURN = { chords: HYMN.chords.slice(4), melody: HYMN.melody.slice(4) };

export function schneeengel(only) {
  const band = new Band(74, 1223, only);

  // Nachtflug unter Sternen: weite, leise Streicher, fern das Glöckchen der Kapelle.
  band.strings(['A2', 'E3', 'B3', 'E4'], 0.1, 7, { attack: 3, release: 2, bright: 0.25, level: 1 });
  [0.9, 3.7, 6.5].forEach((at, i) => band.bell('E5', at, 0.1 + i * 0.015));
  [['E6', 1.9], ['B6', 2.8], ['A6', 4.6], ['C#7', 5.5], ['E6', 6.1]].forEach(([note, at]) =>
    band.celesta(note, at, 0.22, { reverb: 0.85 }),
  );
  // Das Sternenlicht fällt auf die Schneeengel: Der Klang blüht auf, Funken steigen.
  band.strings(['A3', 'D4', 'F#4', 'A4'], 7.2, 1.3, { attack: 1, release: 1.2, bright: 0.5, level: 1.1 });
  band.strings(['G#3', 'B3', 'D4', 'E4'], 8.5, 1, { attack: 0.6, release: 1, bright: 0.6, level: 1.1 });
  ['A2', 'A3', 'D4', 'F#4'].forEach((note, i) => band.harp(note, 7.4 + i * 0.12, 0.36, 2.2));
  ['E3', 'B3', 'D4', 'G#4'].forEach((note, i) => band.harp(note, 8.6 + i * 0.1, 0.4, 1.6));
  [
    ['D6', 'F#6', 'A6', 'D7'],
    ['E6', 'G#6', 'B6', 'E7'],
  ].forEach((wave, w) =>
    wave.forEach((note, i) => band.celesta(note, 7.5 + w * 1.05 + i * 0.16, 0.2 + w * 0.05 + i * 0.015, { reverb: 0.8 })),
  );

  // Choral, Mittelteil und Wiederkehr der zweiten Choralhälfte
  let at = THEME_AT;
  band.harp('A1', at, 0.45, 5);
  at = band.bars(at, HYMN, CHORDS, { step: STEP, harp: 0.9, strings: 1.5, bright: 0.42, lead: 0.62 });
  at = band.bars(at, MIDDLE, CHORDS, { step: STEP, strings: 1.8, bright: 0.58, lead: 0.7, octave: 0.25 });
  at = band.bars(at, RETURN, CHORDS, { step: STEP, strings: 1.7, bright: 0.5, lead: 0.66, octave: 0.4 });

  // Ausklang: ein leises Amen, dann noch einmal das Glöckchen.
  at = band.bars(at, { chords: ['D/A'], melody: [[['F#5', 4], ['D5', 4]]] }, CHORDS, { step: 0.48, strings: 1.5, lead: 0.5 });
  band.strings(['A2', 'E3', 'A3', 'C#4', 'E4'], at - 0.2, 4, { attack: 1, release: 3.4, bright: 0.4, level: 1.4 });
  ['A2', 'E3', 'A3', 'C#4', 'E4', 'A4'].forEach((note, i) => band.harp(note, at + i * 0.08, 0.36, 6, { reverb: 0.5 }));
  band.celesta('E5', at + 0.3, 0.5);
  band.celesta('A6', at + 1.8, 0.24, { reverb: 0.85 });
  band.bell('E5', at + 2.6, 0.11);

  return band.track.master();
}
