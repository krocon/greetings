import { Band } from './synth.mjs';

// „Grandhotel“, eigener Galopp für die Silvesterkarte vor dem Grandhotel. D-Dur, 150 Schläge je Minute.
//
// Die Einleitung zählt mit der Leuchttafel: stille Nacht über dem Platz (0 bis 1,6 s), dann schlägt
// alle 0,8 Sekunden die Zahl (10 bei 1,6 s, 1 bei 8,8 s) wie eine Uhr, dazwischen tickt es leise.
// Der Bass steigt mit jeder Zahl, die Streicher schwellen an, bei drei, zwei, eins kommen Horn und
// Paukenschlag dazu. Bei 9,6 Sekunden, wenn die Jahreszahl aufleuchtet und der Gruß erscheint,
// schlägt die Glocke Mitternacht, und der Galopp beginnt. Die Zeiten stehen auch in
// tools/card-film/grandhotel.py (BEAT, ZERO), beide Seiten nur gemeinsam ändern.

const THEME_AT = 9.6;
const BEAT = 0.8;
const STEP = 0.2;

/** Galopp-Begleitung: Bass auf jedem Schlag, gezupfter Akkord dazwischen. */
const hop = (bass, other, chord, strings) => ({
  harp: [bass, chord, other, chord, bass, chord, other, chord],
  strings: [strings],
});
const CHORDS = {
  D: hop('D2', 'A2', ['F#3', 'A3', 'D4'], ['A3', 'D4', 'F#4']),
  A7: hop('A2', 'E3', ['G3', 'C#4', 'E4'], ['G3', 'C#4', 'E4']),
  G: hop('G2', 'D3', ['G3', 'B3', 'D4'], ['B3', 'D4', 'G4']),
  E7: hop('E2', 'B2', ['G#3', 'B3', 'D4'], ['G#3', 'D4', 'E4']),
  Bm: hop('B2', 'F#2', ['F#3', 'B3', 'D4'], ['B3', 'D4', 'F#4']),
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln].
const RISE = [['D5', 1], ['F#5', 1], ['A5', 2], ['D6', 2], ['A5', 2]];
const BOW = [['B5', 1], ['A5', 1], ['F#5', 2], ['A5', 4]];
const FIRST = {
  chords: ['D', 'D', 'A7', 'A7', 'D', 'G', 'A7', 'D'],
  melody: [
    RISE,
    BOW,
    [['C#5', 1], ['E5', 1], ['G5', 2], ['C#6', 2], ['G5', 2]],
    [['A5', 1], ['G5', 1], ['E5', 2], ['G5', 4]],
    [['D5', 1], ['F#5', 1], ['A5', 2], ['D6', 2], ['F#6', 2]],
    [['E6', 2], ['D6', 1], ['B5', 1], ['G5', 2], ['B5', 2]],
    [['A5', 2], ['C#6', 2], ['E6', 2], ['C#6', 1], ['A5', 1]],
    [['D6', 4], ['A5', 2], ['D5', 2]],
  ],
};
const SWIRL = {
  chords: ['G', 'D', 'A7', 'D', 'G', 'D', 'E7', 'A7'],
  melody: [
    [['B5', 2], ['D6', 2], ['G6', 4]],
    [['A5', 2], ['D6', 2], ['F#6', 4]],
    [['G6', 1], ['F#6', 1], ['E6', 2], ['C#6', 2], ['A5', 2]],
    [['D6', 2], ['F#6', 2], ['A6', 4]],
    [['B5', 2], ['D6', 2], ['G6', 4]],
    [['A5', 2], ['D6', 2], ['F#6', 4]],
    [['G#5', 2], ['B5', 2], ['E6', 2], ['D6', 2]],
    [['C#6', 2], ['E6', 2], ['A5', 4]],
  ],
};
const CALM = {
  chords: ['Bm', 'G', 'D', 'A7', 'Bm', 'G', 'A7', 'A7'],
  melody: [
    [['F#5', 4], ['B5', 4]],
    [['D6', 4], ['B5', 4]],
    [['A5', 4], ['F#5', 2], ['A5', 2]],
    [['G5', 4], ['E5', 4]],
    [['F#5', 4], ['B5', 4]],
    [['D6', 4], ['E6', 4]],
    [['C#6', 2], ['E6', 2], ['G6', 4]],
    [['A5', 2], ['B5', 2], ['C#6', 2], ['E6', 2]],
  ],
};
const LAST = {
  chords: ['D', 'D', 'A7', 'A7', 'D', 'G', 'A7', 'D'],
  melody: [
    RISE,
    BOW,
    [['C#5', 1], ['E5', 1], ['G5', 2], ['C#6', 2], ['G5', 2]],
    [['A5', 1], ['G5', 1], ['E5', 2], ['G5', 4]],
    [['D5', 1], ['F#5', 1], ['A5', 2], ['D6', 2], ['F#6', 2]],
    [['G6', 2], ['E6', 1], ['D6', 1], ['B5', 2], ['D6', 2]],
    [['C#6', 2], ['E6', 2], ['A6', 2], ['G6', 1], ['E6', 1]],
    [['D6', 6], ['D6', 2]],
  ],
};

export function grandhotel(only) {
  const band = new Band(66, 2027, only);
  /** Ein gezupfter Streicherton, kurz und trocken */
  const pizz = (note, at, velocity = 0.45) => band.harp(note, at, velocity, 0.3, { reverb: 0.3 });

  // 0 bis 1,6 s: der Platz bei Nacht, das Hotel funkelt in der Ferne.
  band.strings(['D3', 'A3', 'E4'], 0.05, 1.8, { attack: 1.2, release: 1.4, bright: 0.3, level: 0.9 });
  ['A5', 'D6', 'F#6', 'E6'].forEach((note, i) => band.celesta(note, 0.25 + i * 0.3, 0.22, { reverb: 0.85 }));

  // 1,6 bis 8,8 s: der Countdown. Auf jede Zahl ein Schlag wie von einer Uhr, dazwischen ein leises Ticken.
  // Der Bass steigt die Tonleiter hinauf, die Streicher schwellen auf dem Dominantklang an.
  const CLIMB = ['A2', 'B2', 'C#3', 'D3', 'E3', 'F#3', 'G3', 'A3', 'B3', 'C#4'];
  CLIMB.forEach((note, i) => {
    const at = THEME_AT - (10 - i) * BEAT;
    const urge = i / 9;
    band.block(at, 0.5 + 0.25 * urge, false);
    band.block(at + BEAT / 2, 0.26 + 0.14 * urge, true);
    pizz(note, at, 0.46 + 0.2 * urge);
    band.bass(note, at, 0.42 + 0.2 * urge, 0.5);
    if (i % 2 === 0) band.celesta(['E6', 'G6', 'A6', 'C#7', 'E7'][i / 2], at + BEAT / 2, 0.16 + 0.08 * urge, { reverb: 0.8 });
  });
  band.strings(['A3', 'E4'], 1.5, 3.4, { attack: 2.4, release: 0.8, bright: 0.3, level: 0.75 });
  band.strings(['A3', 'C#4', 'E4', 'G4'], 4.7, 3.0, { attack: 2.2, release: 0.6, bright: 0.45, level: 1.0 });
  // Drei, zwei, eins (7,2 / 8,0 / 8,8 s): Horn und ein dumpfer Paukenschlag zählen mit.
  [['A3', 7.2], ['C#4', 8.0], ['E4', 8.8]].forEach(([note, at], i) => {
    band.horn(note, at, 0.4 + 0.08 * i, 0.55);
    band.thud(at, 0.3 + 0.12 * i);
  });
  band.strings(['A3', 'C#4', 'E4', 'G4', 'A4'], 7.5, 2.0, { attack: 1.5, release: 0.3, bright: 0.65, level: 1.25 });
  // 9,0 bis 9,6 s: Atem holen. Die Tafel ist kurz dunkel, ein Wirbel und ein Lauf nach oben.
  band.brush(9.0, 0.6, 0.5);
  ['A4', 'B4', 'C#5', 'E5', 'G5', 'A5', 'C#6'].forEach((note, i) => band.harp(note, 9.12 + i * 0.065, 0.3 + i * 0.03, 0.8, { reverb: 0.5 }));

  // 9,6 s: Mitternacht. Die Glocke schlägt, die Schellen rasseln, der Galopp beginnt.
  band.bell('D4', THEME_AT, 0.5, { pan: -0.1, reverb: 0.7 });
  band.bell('D5', THEME_AT, 0.28, { pan: 0.2, reverb: 0.8 });
  band.thud(THEME_AT, 0.55);
  band.bells(THEME_AT, 0.5, { reverb: 0.5 });
  band.brush(THEME_AT, 1.1, 0.45);

  let at = THEME_AT;
  const gallop = (section, options) => {
    const from = at;
    at = band.bars(at, section, CHORDS, { step: STEP, voice: 'flute', ring: 1.2, octave: 0.3, ...options });
    // Schellen auf den leichten Schlägen, der Bass verstärkt die Eins jedes Takts
    for (let time = from + 2 * STEP; time < at - 0.01; time += 4 * STEP) band.bells(time, 0.15, { pan: 0.25, reverb: 0.4 });
    section.chords.forEach((name, bar) => band.bass(CHORDS[name].harp[0], from + bar * 8 * STEP, 0.5, 0.5));
    // Korkenknall am Ende jeder Zeile: ein Schlag und ein heller Ton
    for (let line = from + 4 * 8 * STEP; line <= at + 0.01; line += 4 * 8 * STEP) {
      band.block(line - STEP, 0.4, true);
    }
  };
  gallop(FIRST, { harp: 0.85, strings: 0.85, lead: 0.66 });
  gallop(SWIRL, { harp: 0.9, strings: 1.1, bright: 0.52, lead: 0.66, octave: 0.36 });
  // Ruhigere Mitte: Das Horn singt, die Begleitung wird leiser.
  at = band.bars(at, CALM, CHORDS, { step: STEP, voice: 'horn', ring: 1.6, harp: 0.6, strings: 1.4, bright: 0.4, lead: 0.5 });
  ['A5', 'C#6', 'E6', 'G6', 'A6'].forEach((note, i) => band.celesta(note, at - 5 * STEP + i * STEP, 0.26 + i * 0.03, { reverb: 0.7 }));
  band.brush(at - 4 * STEP, 0.8, 0.4);
  band.thud(at, 0.4);
  band.bells(at, 0.4, { reverb: 0.5 });
  gallop(LAST, { harp: 0.95, strings: 1.25, bright: 0.58, lead: 0.7, octave: 0.42 });

  // Schluss: der Akkord, ein Lauf der Harfe und ein letzter Glockenschlag.
  const end = at - 8 * STEP;
  band.strings(['D3', 'A3', 'D4', 'F#4', 'A4'], end, 2.4, { attack: 0.2, release: 2.6, bright: 0.5, level: 1.25 });
  ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'F#4', 'A4', 'D5'].forEach((note, i) => band.harp(note, end + 4 * STEP + i * 0.035, 0.36, 4, { reverb: 0.5 }));
  ['D6', 'F#6', 'A6', 'D7'].forEach((note, i) => band.celesta(note, end + 4 * STEP + 0.3 + i * 0.1, 0.28, { reverb: 0.8 }));
  band.bell('D4', end + 4 * STEP, 0.3, { pan: -0.1, reverb: 0.8 });
  band.bells(end + 4 * STEP, 0.3, { reverb: 0.6 });

  return band.track.master();
}
