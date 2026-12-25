import { Band } from './synth.mjs';

// „Funkelstart“ (Midnight in Motion), eigener langsamer Walzer für die Silvesterkarte mit Laterne und Sektgläsern.
// Des-Dur, Dreivierteltakt, 90 Schläge je Minute: Ein Schlag dauert zwei Drittel Sekunden (20 Bilder), ein Takt
// zwei Sekunden, zwei Takte passen in die Filmschleife. Melodie und Satz sind eigens geschrieben: Klavier und
// Celesta führen, die Harfe perlt in Achteln darunter, im Mittelteil singt das Cello.
//
// Die Einleitung folgt dem Film (Zeiten in Bildern stehen in tools/card-film/funkelstart.py, beide Seiten nur
// gemeinsam ändern): stille Nacht, bei 0,5 s fängt die Kerze in der Laterne Feuer, bei 2,93 s steigt die erste
// Rakete und entfaltet sich bei 4,27 s. Danach platzen kleine Blüten auf Schlägen und Achteln
// (4,93 / 5,27 / 5,6 / 5,93 / 6,27 / 6,6 / 6,93 / 7,6 / 8,27 / 8,93 / 9,27 s), bei 9,6 s zündet die goldene Weide,
// der Gruß erscheint und das Thema setzt ein. Die Weide kehrt in der Schleife alle zwei Takte wieder.
//
// funkelstartStatus ist die kurze Fassung für den Film im Format 9:16, der ohne das Portal verschickt wird
// (15 Sekunden): dieselbe Einleitung, dann schreibt der Funke den Gruß (5,93 bis 7,6 s), die Schrift steht und
// das Thema klingt einen Takt lang an, sie zerfällt (8,93 s), der Goldstaub zeichnet den Rahmen (9,93 bis 11,6 s),
// der Schlussakkord steht mit dem Rahmen, und bei 12,93 s blüht hoch oben eine letzte kleine Blüte.

const THEME_AT = 9.6;
const STEP = 1 / 3; // eine Achtel
const BAR = 2;
const BEAT = 2 / 3;

/** Begleitung: je Achtel ein Harfenton, darunter die Streicher. */
const CHORDS = {
  Db: { harp: ['Db3', 'Ab3', 'Db4', 'F4', 'Ab4', 'F4'], strings: [['Db3', 'Ab3', 'F4']] },
  Bbm: { harp: ['Bb2', 'F3', 'Bb3', 'Db4', 'F4', 'Db4'], strings: [['Bb2', 'F3', 'Db4']] },
  Gb: { harp: ['Gb2', 'Db3', 'Gb3', 'Bb3', 'Db4', 'Bb3'], strings: [['Gb2', 'Db3', 'Bb3']] },
  Ab7: { harp: ['Ab2', 'Eb3', 'Gb3', 'C4', 'Eb4', 'C4'], strings: [['Ab2', 'Eb3', 'Gb3', 'C4']] },
  'Db/Ab-Ab7': { harp: ['Ab2', 'Db4', 'F4', 'Ab2', 'C4', 'Gb4'], strings: [['Ab2', 'Db4', 'F4'], ['Ab2', 'Gb3', 'C4']], split: 3 },
  'Gb-Ab7': { harp: ['Gb2', 'Db3', 'Bb3', 'Ab2', 'Eb3', 'C4'], strings: [['Gb2', 'Db3', 'Bb3'], ['Ab2', 'Gb3', 'C4']], split: 3 },
  Fm: { harp: ['F2', 'C3', 'F3', 'Ab3', 'C4', 'Ab3'], strings: [['F2', 'C3', 'Ab3']] },
  Ebm: { harp: ['Eb3', 'Bb3', 'Eb4', 'Gb4', 'Bb4', 'Gb4'], strings: [['Eb3', 'Bb3', 'Gb4']] },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln].
/** Thema: Der Dreiklang steigt auf wie ein Funke, schwingt zur Subdominante hinauf und sinkt in Ruhe zurück. */
const THEME = {
  chords: ['Db', 'Bbm', 'Gb', 'Ab7', 'Db', 'Gb', 'Db/Ab-Ab7', 'Db'],
  melody: [
    [['F4', 2], ['Ab4', 2], ['Db5', 2]],
    [['Db5', 3], ['C5', 1], ['Bb4', 2]],
    [['Bb4', 2], ['Db5', 2], ['Gb5', 2]],
    [['Eb5', 4], ['C5', 2]],
    [['F5', 2], ['Eb5', 2], ['Db5', 2]],
    [['Bb4', 3], ['Db5', 1], ['Gb5', 2]],
    [['F5', 2], ['Db5', 2], ['Eb5', 1], ['C5', 1]],
    [['Db5', 6]],
  ],
};
/** Schluss des Themas beim letzten Mal: Es steigt zum hohen Des und bleibt dort. */
const THEME_END = {
  chords: THEME.chords,
  melody: [...THEME.melody.slice(0, 6), [['F5', 2], ['Ab5', 2], ['Bb5', 1], ['C6', 1]], [['Db6', 6]]],
};
/** Mittelteil: in der Mollparallele beginnend, das Cello singt. Am Ende steht die Dominante und führt zurück. */
const MIDDLE = {
  chords: ['Bbm', 'Fm', 'Gb', 'Db', 'Ebm', 'Ab7', 'Db', 'Ab7'],
  melody: [
    [['Db4', 2], ['Bb3', 2], ['F3', 2]],
    [['Ab3', 4], ['C4', 2]],
    [['Bb3', 2], ['Db4', 2], ['Gb4', 2]],
    [['F4', 4], ['Ab3', 2]],
    [['Gb3', 2], ['Bb3', 2], ['Eb4', 2]],
    [['C4', 3], ['Bb3', 1], ['Ab3', 2]],
    [['Db4', 2], ['F4', 2], ['Ab4', 2]],
    [['Gb4', 2], ['Eb4', 2], ['C4', 2]],
  ],
};

/** Eine Blüte platzt: dumpfer Schlag in der Ferne, darüber fallende Glitzertöne und ein Knistern. */
function burst(band, at, level, notes) {
  band.thud(at, 0.6 * level);
  notes.forEach((note, i) => band.celesta(note, at + 0.02 + i * 0.05, (0.28 - i * 0.03) * (0.6 + 0.4 * level), { reverb: 0.75 }));
  band.bells(at + 0.06, 0.11 * level, { pan: 0.25, reverb: 0.7 });
}

/** Stille Nacht, die Kerze erwacht, die erste Rakete steigt und entfaltet sich, kleine Blüten folgen (0 bis 5,6 s). */
function opening(band) {
  band.strings(['Db2', 'Ab2', 'Db3'], 0.0, 3.6, { attack: 1.6, release: 1.4, bright: 0.18, level: 0.9 });
  band.strings(['Db3', 'Ab3', 'F4'], 1.4, 2.2, { attack: 1.2, release: 1.2, bright: 0.22, level: 0.65 });
  // Die Kerze fängt Feuer: ein warmer Ton, der stehen bleibt
  band.vibes('Ab4', 0.47, 0.34, 2.4, { reverb: 0.6 });
  band.harp('Db4', 0.5, 0.3, 2.4, { reverb: 0.5 });
  band.celesta('F5', 1.14, 0.18, { reverb: 0.7 });
  // Einzelne Flocken
  [['Ab6', 1.6, 0.12], ['F6', 2.27, 0.1], ['Eb6', 2.6, 0.09]].forEach(([note, at, level]) => band.celesta(note, at, level, { reverb: 0.8 }));
  band.harp('Db3', 1.6, 0.3, 2);
  // 2,93 s: die Rakete steigt, ein leiser Lauf nach oben, der bei 4,27 s ankommt
  ['Db5', 'F5', 'Ab5', 'Bb5', 'Db6', 'Eb6', 'F6', 'Ab6', 'Bb6', 'Db7', 'Eb7', 'F7'].forEach((note, i) => {
    band.celesta(note, 2.93 + i * 0.108, 0.07 + i * 0.012, { reverb: 0.6 });
  });
  band.strings(['Gb2', 'Db3', 'Bb3', 'Db4'], 3.5, 2.0, { attack: 0.8, release: 1.0, bright: 0.32, level: 1.0 });
  band.harp('Gb2', 3.6, 0.32, 2);
  // 4,27 s: sie entfaltet sich golden
  burst(band, 4.27, 0.85, ['Ab7', 'F7', 'Db7', 'Ab6']);
  ['Gb3', 'Bb3', 'Db4', 'Gb4', 'Bb4'].forEach((note, i) => band.harp(note, 4.27 + i * 0.04, 0.3, 2.4, { reverb: 0.5 }));
  burst(band, 4.93, 0.4, ['F7', 'Db7']);
  burst(band, 5.27, 0.35, ['Eb7', 'C7']);
}

export function funkelstart(only) {
  const band = new Band(66, 2027, only);
  opening(band);

  // 5,6 bis 9,6 s: Die Blüten folgen dichter, über der Dominante wächst die Erwartung.
  band.strings(['Ab2', 'Eb3', 'Gb3', 'Db4'], 5.5, 2.1, { attack: 0.9, release: 0.9, bright: 0.38, level: 1.05 });
  band.strings(['Ab2', 'Eb3', 'Gb3', 'C4', 'Eb4'], 7.5, 2.0, { attack: 1.5, release: 0.4, bright: 0.56, level: 1.3 });
  [['Ab2', 5.6], ['Ab2', 7.6]].forEach(([note, at]) => band.harp(note, at, 0.36, 2));
  // Der Walzerschritt kündigt sich an: Akkord auf Zwei und Drei
  [5.6, 7.6].forEach((bar, k) => [1, 2].forEach((beat) => {
    ['Gb3', 'C4', 'Eb4'].forEach((note) => band.harp(note, bar + beat * BEAT, 0.2 + 0.05 * k, 1.2));
  }));
  [[5.6, 0.4, ['Db7', 'Ab6']], [5.93, 0.35, ['Gb7', 'Eb7']], [6.27, 0.4, ['C7', 'Ab6']], [6.6, 0.4, ['Eb7', 'C7']], [6.93, 0.35, ['Gb7', 'Eb7']],
    [7.6, 0.45, ['Ab7', 'Eb7', 'C7']], [8.27, 0.45, ['Gb7', 'Eb7']], [8.93, 0.5, ['Ab7', 'Gb7', 'Eb7']], [9.27, 0.4, ['C7', 'Ab6']]].forEach(([at, level, notes]) => burst(band, at, level, notes));
  // Auftakt: ein Lauf der Harfe hinauf ins Thema
  ['Ab3', 'C4', 'Eb4', 'Gb4', 'Ab4', 'C5', 'Eb5', 'Gb5', 'Ab5', 'C6'].forEach((note, i) => {
    band.harp(note, 9.1 + i * 0.048, 0.24 + i * 0.02, 1.2, { reverb: 0.5 });
  });

  // 9,6 s: goldene Weide, Gruß, Thema.
  burst(band, THEME_AT, 1.0, ['Ab7', 'F7', 'Db7', 'Ab6']);
  let at = THEME_AT;
  let bars = 0;
  const play = (section, options) => {
    const from = at;
    at = band.bars(at, section, CHORDS, { step: STEP, ring: 3, ...options });
    for (let time = from; time < at - 0.01; time += BAR, bars++) {
      // Alle zwei Takte sinkt im Film wieder die goldene Weide herab
      if (bars % 2 === 0 && bars > 0) burst(band, time, 0.3, ['F7', 'Db7', 'Ab6']);
      // Ein leiser Schlag auf die Eins trägt den Walzer
      band.thud(time, 0.14);
    }
  };
  play(THEME, { voice: 'piano', lead: 0.6, octave: 0.42, shine: 1, harp: 0.72, strings: 1.05, bright: 0.4 });
  play(MIDDLE, { voice: 'cello', lead: 0.6, octave: 0.22, shine: 2, harp: 0.7, strings: 1.1, bright: 0.36 });
  play(THEME_END, { voice: 'piano', lead: 0.66, octave: 0.5, shine: 1, harp: 0.8, strings: 1.3, bright: 0.5 });

  // Schluss: Der Dreiklang perlt noch einmal hinauf, der Akkord klingt aus.
  const end = at;
  ['Db4', 'F4', 'Ab4', 'Db5', 'F5', 'Ab5', 'Db6'].forEach((note, i) => band.celesta(note, end - 0.9 + i * 0.12, 0.28, { reverb: 0.7 }));
  band.strings(['Db2', 'Ab2', 'Db3', 'F3', 'Ab3', 'Db4', 'F4'], end - 0.1, 2.4, { attack: 0.15, release: 2.6, bright: 0.46, level: 1.2 });
  ['Db2', 'Ab2', 'Db3', 'F3', 'Ab3', 'Db4', 'F4', 'Ab4'].forEach((note, i) => band.harp(note, end + i * 0.035, 0.32, 4, { reverb: 0.5 }));
  band.piano('Db5', end, 0.5, { reverb: 0.6 });
  burst(band, end, 0.6, ['Ab7', 'F7', 'Db7', 'Ab6']);

  return band.track.master();
}

export function funkelstartStatus(only) {
  const band = new Band(16.5, 2027, only);
  opening(band);

  // 5,6 s: Dominante. 5,93 bis 7,6 s: Der Funke schreibt, Harfe und Celesta ziehen die Schleifen der Schrift nach.
  band.strings(['Ab2', 'Eb3', 'Gb3', 'Db4'], 5.5, 2.0, { attack: 0.8, release: 0.7, bright: 0.36, level: 1.0 });
  band.harp('Ab2', 5.6, 0.34, 2);
  burst(band, 5.6, 0.35, ['Db7', 'Ab6']);
  ['Eb5', 'Gb5', 'Ab5', 'C6', 'Eb6', 'C6', 'Ab5', 'Gb5', 'Ab5', 'C6'].forEach((note, i) => {
    const at = 5.93 + i * (1 / 6);
    band.harp(note, at, 0.3 + 0.012 * i, 0.9, { reverb: 0.5 });
    if (i % 2 === 0) band.celesta(note.replace(/\d/, (d) => Number(d) + 1), at, 0.16 + 0.01 * i, { reverb: 0.7 });
  });
  [[6.27, ['C7']], [6.6, ['Eb7']], [6.93, ['Gb7']]].forEach(([at, notes]) => burst(band, at, 0.22, notes));

  // 7,6 s: Der Gruß steht. Das Thema klingt an: Tonika, dann Subdominante und Dominante.
  let at = band.bars(7.6, { chords: ['Db', 'Gb-Ab7'], melody: [[['F4', 2], ['Ab4', 2], ['Db5', 2]], [['Bb4', 2], ['Db5', 1], ['Eb5', 1], ['C5', 2]]] }, CHORDS,
    { step: STEP, ring: 3, voice: 'piano', lead: 0.62, octave: 0.45, shine: 1, harp: 0.72, strings: 1.1, bright: 0.42 });
  band.celesta('Ab6', 7.6, 0.3, { reverb: 0.7 });
  burst(band, 7.93, 0.3, ['F7', 'Db7']);
  // 8,93 s: Die Schrift zerfällt, der Goldstaub sinkt: fallende Glitzertöne bis zum Rahmen
  ['Db7', 'Ab6', 'F6', 'Db6', 'Bb6', 'Gb6', 'Db6', 'Bb5', 'Ab6', 'Eb6', 'C6', 'Ab5', 'Gb5', 'Eb5'].forEach((note, i) => {
    band.celesta(note, 8.93 + i * (1 / 6), 0.2 - 0.006 * i, { reverb: 0.75 });
  });

  // 11,6 s: Der Rahmen steht. Schlussakkord, er klingt bis zum Ende.
  band.strings(['Db2', 'Ab2', 'Db3', 'F3', 'Ab3', 'Db4', 'F4'], at - 0.12, 2.2, { attack: 0.2, release: 2.6, bright: 0.4, level: 1.15 });
  ['Db2', 'Ab2', 'Db3', 'F3', 'Ab3', 'Db4', 'F4', 'Ab4'].forEach((note, i) => band.harp(note, at + i * 0.04, 0.32, 4, { reverb: 0.5 }));
  band.piano('Db5', at, 0.5, { reverb: 0.6 });
  band.piano('F5', at + BEAT, 0.34, { reverb: 0.6 });
  band.vibes('Ab4', at, 0.3, 3, { reverb: 0.6 });
  // 12,93 s: die letzte kleine Blüte hoch oben
  burst(band, 12.93, 0.35, ['Ab7', 'F7', 'Db7']);
  band.celesta('Ab6', 13.6, 0.14, { reverb: 0.8 });
  band.celesta('Db7', 14.27, 0.1, { reverb: 0.8 });

  return band.track.master();
}
