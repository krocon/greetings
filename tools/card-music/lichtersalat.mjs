import { Band, RATE } from './synth.mjs';

// „Lichtersalat“, eigenes verschmitztes Stück für die Karte mit dem Weihnachtsmann in der
// Lichterkette. C-Dur. Das Thema steht im Sechsachteltakt und wiegt wie eine Schlittenfahrt:
// Ein Takt dauert eine Sekunde, vier Takte passen in die Filmschleife.
//
// Die Einleitung folgt dem Film: Der gezupfte Bass schleicht mit viel Luft durch den dunklen Wald
// (0 bis 5,5 s), zu jedem Wackelkontakt blitzt ein kurzer Akzent (2,2 / 3,8 / 5,0 s), die Rentiere
// sehen sich an (5,6 s), bei 7,0 s macht es Klick, und zwei Sekunden lang windet sich ein Lauf
// nach oben. Bei 9,0 s leuchtet die Bommel (ein heller Schlag), bei 9,2 s zuckt er die Schultern,
// und mit dem Gruß bei 9,6 Sekunden beginnt das Thema.

const THEME_AT = 9.6;
const STEP = 1 / 6;
const SCALE = ['C', 'D', 'E', 'F', 'G', 'A', 'B'];

/** Begleitung: Bass auf die beiden schweren Zeiten, gezupfter Akkord jeweils davor. */
const sway = (bass, other, chord, pad) => ({ harp: [bass, null, chord, other, null, chord], strings: [pad] });
const CHORDS = {
  C: sway('C3', 'G2', ['E4', 'G4'], ['G3', 'C4', 'E4']),
  F: sway('F2', 'C3', ['F4', 'A4'], ['A3', 'C4', 'F4']),
  Am: sway('A2', 'E3', ['C4', 'E4'], ['A3', 'C4', 'E4']),
  D7: sway('D3', 'A2', ['F#4', 'C5'], ['F#3', 'A3', 'C4']),
  G7: sway('G2', 'D3', ['F4', 'B4'], ['F3', 'G3', 'B3']),
  'C/G-G7': {
    harp: ['G2', null, ['E4', 'G4'], 'G2', null, ['F4', 'B4']],
    strings: [['G3', 'C4', 'E4'], ['F3', 'G3', 'B3']],
    split: 3,
  },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln]. Lang-kurz, lang-kurz: Das wiegt.
const HEAD = [
  [['E5', 2], ['G5', 1], ['C6', 2], ['G5', 1]],
  [['A5', 2], ['G5', 1], ['E5', 3]],
  [['F5', 2], ['A5', 1], ['C6', 2], ['A5', 1]],
  [['G5', 2], ['E5', 1], ['C5', 3]],
];
const FIRST = {
  chords: ['C', 'C', 'F', 'C', 'C', 'Am', 'D7', 'G7'],
  melody: [
    ...HEAD,
    [['E5', 2], ['G5', 1], ['C6', 2], ['E6', 1]],
    [['E6', 2], ['C6', 1], ['A5', 3]],
    [['F#5', 2], ['A5', 1], ['D6', 2], ['C6', 1]],
    [['B5', 2], ['A5', 1], ['G5', 3]],
  ],
};
const SECOND = {
  chords: ['C', 'C', 'F', 'C', 'F', 'C/G-G7', 'C', 'C'],
  melody: [
    ...HEAD,
    [['A5', 2], ['C6', 1], ['A5', 2], ['F5', 1]],
    [['G5', 2], ['E5', 1], ['F5', 2], ['D5', 1]],
    [['E5', 2], ['G5', 1], ['C6', 3]],
    [['C6', 4]],
  ],
};
const MIDDLE = {
  chords: ['F', 'F', 'C', 'C', 'G7', 'G7', 'C', 'G7'],
  melody: [
    [['A5', 3], ['C6', 3]],
    [['A5', 2], ['G5', 1], ['F5', 3]],
    [['G5', 3], ['C6', 3]],
    [['G5', 2], ['F5', 1], ['E5', 3]],
    [['D5', 2], ['G5', 1], ['B5', 2], ['D6', 1]],
    [['D6', 2], ['B5', 1], ['G5', 3]],
    [['E5', 2], ['G5', 1], ['C6', 2], ['E6', 1]],
    [['D6', 3], ['B5', 2], ['G5', 1]],
  ],
};

/** Triangel: ein heller, lange nachklingender Schlag. */
function triangle(band, at, velocity) {
  if (band.only && band.only !== 'triangle') return;
  const sound = new Float32Array(Math.ceil(1.4 * RATE));
  for (const [pitch, level, decay] of [[4190, 1, 0.5], [5630, 0.7, 0.4], [7120, 0.5, 0.3], [9800, 0.3, 0.18]]) {
    const step = (2 * Math.PI * pitch) / RATE;
    const fall = Math.exp(-1 / (decay * RATE));
    let envelope = level;
    for (let i = 0; i < sound.length; i++) {
      sound[i] += Math.sin(step * i) * envelope * Math.min(1, i / 20);
      envelope *= fall;
    }
  }
  band.track.add(sound, at, { gain: velocity * 0.12, pan: 0.3, reverb: 0.5 });
}

export function lichtersalat(only) {
  const band = new Band(64, 707, only);

  // 0 bis 5,5 s: auf Zehenspitzen durch den Wald. Viel Luft zwischen den Tönen.
  band.strings(['G2', 'D3'], 0.1, 5.2, { attack: 2, release: 1.2, bright: 0.15, level: 0.7 });
  [
    ['G2', 0.5], ['Ab2', 1.0], ['G2', 1.5], ['F#2', 2.7], ['G2', 3.2], ['Ab2', 4.3], ['A2', 4.6], ['B2', 5.4],
  ].forEach(([note, at]) => band.bass(note, at, 0.6, 0.28));
  // 2,2 / 3,8 / 5,0 s: Wackelkontakt. Jedes Flackern ist ein kurzer, schiefer Blitz, jedes Mal höher.
  [[2.2, 'E6', 'F6'], [3.8, 'G6', 'Ab6'], [5.0, 'B6', 'C7']].forEach(([at, low, high], i) => {
    band.harp(low, at, 0.42 + i * 0.04, 0.1, { reverb: 0.3 });
    band.harp(high, at + 0.05, 0.42 + i * 0.04, 0.1, { reverb: 0.3 });
    band.block(at + 0.1, 0.3, true);
  });
  // 5,6 bis 6,6 s: Die Rentiere sehen sich an. Eine Frage und eine brummige Antwort.
  band.flute('D5', 5.65, 0.44, 0.12);
  band.flute('F5', 5.85, 0.48, 0.24);
  band.horn('B2', 6.2, 0.72, 0.12);
  band.horn('G2', 6.4, 0.76, 0.22);
  // 6,8 s: Ein Rentier beugt sich hinunter. 7,0 s: Klick.
  ['G4', 'E4', 'C4'].forEach((note, i) => band.harp(note, 6.8 + i * 0.06, 0.32, 0.25));
  band.block(7.0, 0.6, true);
  triangle(band, 7.0, 0.7);
  // 7,0 bis 9,0 s: Die Lichtwelle windet sich nach oben, drei Töne hinauf und einer zurück.
  band.strings(['F3', 'G3', 'B3', 'D4'], 7.0, 1.9, { attack: 1.6, release: 0.5, bright: 0.6, level: 1.1 });
  let rung = 7 * 4;
  for (let i = 0; i < 24; i++) {
    const at = 7.04 + i * (1.92 / 24);
    const note = SCALE[rung % 7] + Math.floor(rung / 7);
    band.celesta(note, at, 0.2 + i * 0.008, { reverb: 0.5 });
    if (i % 2 === 0) band.harp(SCALE[rung % 7] + (Math.floor(rung / 7) - 1), at, 0.26 + i * 0.01, 0.6);
    rung += i % 4 === 3 ? -1 : 1;
  }
  // 9,0 s: Die Bommel leuchtet auf.
  ['C6', 'E6', 'G6', 'C7'].forEach((note, i) => band.celesta(note, 9.0 + i * 0.012, 0.27, { reverb: 0.7 }));
  triangle(band, 9.0, 1);
  // 9,2 s: Er zuckt mit den Schultern, die Rentiere kichern.
  band.horn('G3', 9.2, 0.7, 0.1);
  band.horn('C3', 9.33, 0.74, 0.16);
  ['G6', 'F6', 'G6', 'E6'].forEach((note, i) => band.flute(note, 9.3 + i * 0.065, 0.36, 0.05));

  // Ab 9,6 s das Thema: wiegender Bass, Schlittenschellen auf den schweren Zeiten, Flöte mit Celesta.
  let at = THEME_AT;
  const ride = (section, options) => {
    const from = at;
    at = band.bars(at, section, CHORDS, { step: STEP, voice: 'flute', ring: 1.5, octave: 0.34, ...options });
    for (let time = from, i = 0; time < at - 0.01; time += 3 * STEP, i++) {
      band.bells(time, i % 2 ? 0.13 : 0.19, { pan: -0.3, reverb: 0.45 });
    }
  };
  ride(FIRST, { harp: 0.95, strings: 0.9, lead: 0.64 });
  ride(SECOND, { strings: 1.1, bright: 0.5, lead: 0.68 });
  ride(MIDDLE, { harp: 0.9, strings: 1.4, bright: 0.52, lead: 0.62, octave: 0.2 });
  ride(SECOND, { strings: 1.2, bright: 0.55, lead: 0.68 });
  ride(MIDDLE, { harp: 0.95, strings: 1.5, bright: 0.55, lead: 0.64, octave: 0.3 });
  ride(SECOND, { harp: 1.05, strings: 1.4, bright: 0.58, lead: 0.7, octave: 0.42 });

  // Schluss: der Akkord, ein Triangelschlag und ein letztes Kichern.
  const end = at - 6 * STEP;
  band.strings(['C3', 'G3', 'C4', 'E4', 'G4'], end, 2.2, { attack: 0.2, release: 2.4, bright: 0.5, level: 1.2 });
  ['C2', 'G2', 'C3', 'E3', 'G3', 'C4', 'E4'].forEach((note, i) => band.harp(note, end + 4 * STEP + i * 0.03, 0.32, 4, { reverb: 0.5 }));
  triangle(band, end + 4 * STEP, 0.8);
  band.bells(end + 4 * STEP, 0.3, { reverb: 0.6 });
  ['G6', 'E6', 'C7'].forEach((note, i) => band.flute(note, end + 1.6 + i * 0.07, 0.34, 0.05));

  return band.track.master();
}
