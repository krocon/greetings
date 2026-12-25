import { Band } from './synth.mjs';

// „Wunderkerze“, eigenes Spieluhrstück für die gezeichnete Silvesterkarte. A-Dur, Viervierteltakt, 75 Schläge
// je Minute: Eine Achtel dauert 0,4 Sekunden (12 Bilder), ein Takt 3,2 Sekunden. Der Film liegt auf demselben
// Raster, seine Schleife (4 Sekunden) ist zehn Achtel lang. Melodie und Satz sind eigens geschrieben: ruhig und
// schrittweise wie ein Wiegenlied, die Celesta führt, die Harfe zupft gebrochene Akkorde.
//
// Die Einleitung folgt dem Film (Zeiten in Bildern stehen in tools/card-film/wunderkerze.py, beide Seiten nur
// gemeinsam ändern): Nacht am Bach. Von 0,8 bis 1,6 s fällt die Sternschnuppe, bei 1,6 s brennt die erste
// Wunderkerze, bei 3,6 s die zweite. Bei 4,8 / 5,2 / 5,6 s gehen im Haus die Fenster an, von 6,0 bis 7,2 s läuft
// die Lichterkette über das Brückengeländer. Von 7,6 bis 8,6 s heben beide die Wunderkerzen, bei 8,8 s löst sich
// der Funke und steigt, bei 9,6 s zerspringt er zum ersten Feuerwerk: Der Gruß erscheint, das Thema setzt ein.

const THEME_AT = 9.6;
const STEP = 0.4; // eine Achtel
const BAR = 3.2;
const LOOP = 4; // so oft zündet im Film das große Feuerwerk wieder

/** Begleitung: je Achtel ein gezupfter Ton, der Akkord steigt auf und sinkt zurück. */
const broken = (notes, strings) => ({ harp: [...notes, notes[3], notes[2], notes[1]], strings: [strings] });
const CHORDS = {
  A: broken(['A2', 'E3', 'A3', 'C#4', 'E4'], ['A2', 'E3', 'C#4']),
  'A/C#': broken(['C#3', 'A3', 'C#4', 'E4', 'A4'], ['C#3', 'A3', 'E4']),
  D: broken(['D3', 'A3', 'D4', 'F#4', 'A4'], ['D3', 'A3', 'F#4']),
  E: broken(['E3', 'B3', 'E4', 'G#4', 'B4'], ['E3', 'B3', 'G#4']),
  E7: broken(['E3', 'B3', 'D4', 'G#4', 'B4'], ['E3', 'B3', 'D4', 'G#4']),
  'F#m': broken(['F#2', 'C#3', 'F#3', 'A3', 'C#4'], ['F#2', 'C#3', 'A3']),
  Bm: broken(['B2', 'F#3', 'B3', 'D4', 'F#4'], ['B2', 'F#3', 'D4']),
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln].
/** Thema: zwei Viertakter. Der erste fragt und bleibt auf der Dominante stehen, der zweite steigt höher und schließt. */
const THEME = {
  chords: ['A', 'D', 'A/C#', 'E', 'F#m', 'D', 'E7', 'A'],
  melody: [
    [['C#5', 3], ['D5', 1], ['E5', 2], ['A5', 2]],
    [['F#5', 3], ['E5', 1], ['D5', 4]],
    [['E5', 3], ['F#5', 1], ['E5', 2], ['C#5', 2]],
    [['B4', 6], ['E5', 2]],
    [['C#5', 3], ['D5', 1], ['E5', 2], ['A5', 2]],
    [['B5', 3], ['A5', 1], ['F#5', 4]],
    [['E5', 2], ['F#5', 2], ['G#5', 3], ['B5', 1]],
    [['A5', 8]],
  ],
  second: [
    [['A4', 3], ['B4', 1], ['C#5', 2], ['E5', 2]],
    [['D5', 3], ['C#5', 1], ['A4', 4]],
    [['C#5', 3], ['D5', 1], ['C#5', 2], ['A4', 2]],
    [['G#4', 6], ['B4', 2]],
    [['A4', 3], ['B4', 1], ['C#5', 2], ['F#5', 2]],
    [['F#5', 3], ['F#5', 1], ['D5', 4]],
    [['C#5', 2], ['D5', 2], ['E5', 3], ['G#5', 1]],
    [['E5', 8]],
  ],
};
/** Mittelteil: vier Takte in fis-Moll, die Flöte führt. Er endet auf der Dominante und führt zurück. */
const MIDDLE = {
  chords: ['F#m', 'D', 'Bm', 'E7'],
  melody: [
    [['A5', 4], ['G#5', 1], ['F#5', 1], ['C#5', 2]],
    [['D5', 2], ['F#5', 2], ['A5', 3], ['B5', 1]],
    [['D6', 3], ['C#6', 1], ['B5', 2], ['F#5', 2]],
    [['G#5', 4], ['B5', 2], ['E5', 2]],
  ],
};

/** Ein Licht geht an: ein heller Ton mit einem Hauch Schellen. */
function twinkle(band, at, level, notes) {
  notes.forEach((note, i) => band.celesta(note, at + i * 0.035, level * (0.5 - i * 0.06), { reverb: 0.75 }));
  band.bells(at + 0.03, 0.1 * level, { pan: 0.2, reverb: 0.7 });
}

/** Das gezeichnete Feuerwerk: kein Knall, nur ein ferner weicher Schlag und Glitzern. */
function burst(band, at, level, notes) {
  band.thud(at, 0.45 * level);
  notes.forEach((note, i) => band.celesta(note, at + 0.02 + i * 0.05, (0.28 - i * 0.03) * (0.6 + 0.4 * level), { reverb: 0.8 }));
  band.bells(at + 0.06, 0.13 * level, { pan: 0.25, reverb: 0.75 });
}

export function wunderkerze(only) {
  const band = new Band(80, 2027, only);

  // 0 bis 9,6 s: Nacht am Bach. Ein leiser Streicherteppich, darüber die Lichter des Films.
  band.strings(['A2', 'E3', 'C#4'], 0.0, 3.4, { attack: 1.6, release: 1.4, bright: 0.2, level: 0.85 });
  band.strings(['D3', 'A3', 'F#4'], 3.4, 2.4, { attack: 1.0, release: 1.2, bright: 0.26, level: 0.9 });
  band.strings(['E2', 'B2', 'E3', 'G#3', 'D4'], 5.8, 3.7, { attack: 2.6, release: 0.5, bright: 0.5, level: 1.2 });
  // 0,8 bis 1,6 s: Die Sternschnuppe fällt, eine Kette heller Töne abwärts. Bei 1,6 s zündet sie die erste Wunderkerze.
  ['E7', 'C#7', 'A6', 'F#6', 'E6', 'C#6', 'B5'].forEach((note, i) => band.celesta(note, 0.8 + i * (0.8 / 7), 0.2 + i * 0.03, { reverb: 0.8 }));
  twinkle(band, 1.6, 1.0, ['A5', 'E6', 'A6']);
  // Die Spieluhr zieht sich auf: gebrochener Akkord im Achtelraster
  [['A3', 2.0], ['E4', 2.4], ['A4', 2.8], ['C#5', 3.2]].forEach(([note, at]) => band.harp(note, at, 0.34, 1.6));
  // 3,6 s: An der ersten entzündet sich die zweite Wunderkerze
  twinkle(band, 3.6, 1.0, ['F#5', 'D6', 'F#6']);
  [['D3', 4.0], ['A3', 4.4]].forEach(([note, at]) => band.harp(note, at, 0.34, 1.6));
  // 4,8 / 5,2 / 5,6 s: Im Haus gehen drei Fenster an, drei warme Töne aufwärts
  [['A4', 4.8], ['C#5', 5.2], ['E5', 5.6]].forEach(([note, at], i) => {
    band.vibes(note, at, 0.5 + i * 0.05, 1.6, { reverb: 0.5 });
    band.harp(['D3', 'F#3', 'A3'][i], at, 0.3, 1.2);
  });
  // 6,0 bis 7,2 s: Die Lichterkette läuft über das Geländer, die Celesta läuft mit
  ['E5', 'F#5', 'G#5', 'A5', 'B5', 'C#6', 'D6', 'E6', 'F#6', 'G#6', 'A6', 'B6'].forEach((note, i) => {
    band.celesta(note, 6.0 + i * 0.1, 0.2 + i * 0.012, { reverb: 0.7 });
  });
  [['E3', 6.0], ['B3', 6.4], ['E4', 6.8], ['G#4', 7.2]].forEach(([note, at]) => band.harp(note, at, 0.32, 1.6));
  // 7,6 bis 8,6 s: Beide heben die Wunderkerzen, die Harfe steigt über der Dominante
  ['E3', 'G#3', 'B3', 'D4', 'E4', 'G#4', 'B4', 'D5'].forEach((note, i) => band.harp(note, 7.6 + i * 0.125, 0.28 + i * 0.02, 1.4, { reverb: 0.5 }));
  // 8,8 bis 9,6 s: Der Funke steigt, ein schneller leiser Lauf hinauf
  ['B5', 'D6', 'E6', 'G#6', 'B6', 'D7', 'E7'].forEach((note, i) => band.celesta(note, 8.8 + i * (0.8 / 7), 0.16 + i * 0.03, { reverb: 0.65 }));
  ['E6', 'F#6', 'G#6'].forEach((note, i) => band.flute(note, 9.3 + i * 0.09, 0.34 + i * 0.05, 0.09));

  // 9,6 s: das erste Feuerwerk, der Gruß und das Thema.
  burst(band, THEME_AT, 1.0, ['A7', 'E7', 'C#7', 'A6']);

  let at = THEME_AT;
  const play = (section, options) => {
    at = band.bars(at, section, CHORDS, { step: STEP, ring: 3, ...options });
  };
  play(THEME, { voice: 'celesta', lead: 0.72, harp: 0.74, strings: 0.85, bright: 0.4 });
  play(MIDDLE, { voice: 'flute', lead: 0.56, octave: 0.14, harp: 0.74, strings: 1.15, bright: 0.42 });
  play(THEME, { voice: 'piano', lead: 0.8, octave: 0.34, harp: 0.8, strings: 1.2, bright: 0.5 });
  // Im Film zündet das große Feuerwerk alle vier Sekunden wieder, immer auf einer Zählzeit: ein ferner Schlag mit Glitzern.
  for (let time = THEME_AT + LOOP; time < at - BAR; time += LOOP) {
    burst(band, time, 0.4, ['E7', 'A6']);
  }

  // Schluss: Die Spieluhr läuft aus. Der Akkord steigt noch einmal auf, ein letztes Glitzern, dann klingt er aus.
  const end = at - BAR;
  ['A4', 'C#5', 'E5', 'A5', 'C#6', 'E6', 'A6'].forEach((note, i) => band.celesta(note, end + 0.8 + i * 0.2, 0.3 - i * 0.012, { reverb: 0.75 }));
  band.strings(['A2', 'E3', 'A3', 'C#4', 'E4'], end + 2.2, 2.4, { attack: 0.3, release: 2.8, bright: 0.45, level: 1.1 });
  ['A2', 'E3', 'A3', 'C#4', 'E4', 'A4'].forEach((note, i) => band.harp(note, end + 2.4 + i * 0.04, 0.32, 4, { reverb: 0.5 }));
  twinkle(band, end + 2.4, 0.9, ['A6', 'E7', 'A7']);

  return band.track.master();
}
