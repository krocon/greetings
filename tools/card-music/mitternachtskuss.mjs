import { Band } from './synth.mjs';

// „Mitternachtskuss“: eigenes Wiegenlied in D-Dur im Sechsachteltakt, ein Takt dauert 2,4 Sekunden.
//
// Einleitung (0 bis 9,6 s) folgt dem Film: Die Celesta tickt wie eine Uhr, während sie wartet. Bei 1,87 s entdeckt
// sie ihn (Flöte), er eilt herbei (gezupfter Bass, der die Tonleiter hinaufläuft), ab 5 s nehmen sie sich in den Arm
// (Streicher). Beim Kuss bei 7,33 s schlägt die Turmuhr zum ersten Mal, und die erste Rakete zerplatzt. Der dritte
// Glockenschlag fällt bei 9,6 s auf den Gruß, dort setzt das Lied ein.
// Die Zeiten stehen als SEE, HE_WALK, HUG, KISS, STROKES und bombs (in Bildern, 30 je Sekunde) in
// tools/card-film/mitternachtskuss.py, beide Seiten nur gemeinsam ändern.

const THEME_AT = 9.6;
const STEP = 0.4; // eine Achtel
const SEE = 56 / 30;
const HUG = 150 / 30;
const KISS = 220 / 30;
const STROKES = [220, 254, 288].map((frame) => frame / 30);
/** Zündungen des Feuerwerks zwischen Kuss und Lied: [Bild, Stärke] */
const BURSTS = [[228, 0.24], [244, 0.3], [262, 0.34], [270, 0.26], [286, 0.3]].map(([frame, strength]) => [frame / 30, strength]);

const CHORDS = {
  D: { harp: ['D3', 'A3', 'D4', 'F#4', 'D4', 'A3'], strings: [['D3', 'F#3', 'A3']], bass: 'D2' },
  Bm: { harp: ['B2', 'F#3', 'B3', 'D4', 'B3', 'F#3'], strings: [['B2', 'D3', 'F#3']], bass: 'B1' },
  G: { harp: ['G2', 'D3', 'G3', 'B3', 'G3', 'D3'], strings: [['G3', 'B3', 'D4']], bass: 'G2' },
  A7: { harp: ['A2', 'E3', 'G3', 'C#4', 'G3', 'E3'], strings: [['E3', 'G3', 'A3', 'C#4']], bass: 'A1' },
  'D/F#': { harp: ['F#2', 'D3', 'A3', 'D4', 'A3', 'D3'], strings: [['F#3', 'A3', 'D4']], bass: 'F#2' },
  Em: { harp: ['E2', 'B2', 'E3', 'G3', 'E3', 'B2'], strings: [['E3', 'G3', 'B3']], bass: 'E2' },
  E7: { harp: ['E2', 'B2', 'E3', 'G#3', 'D4', 'G#3'], strings: [['E3', 'G#3', 'B3', 'D4']], bass: 'E2' },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln], sechs Achtel je Takt.
const A = {
  chords: ['D', 'Bm', 'G', 'A7', 'D/F#', 'Em', 'A7', 'D'],
  melody: [
    [['A5', 2], ['F#5', 1], ['D6', 3]],
    [['C#6', 2], ['B5', 1], ['F#5', 3]],
    [['G5', 2], ['A5', 1], ['B5', 2], ['D6', 1]],
    [['C#6', 3], ['A5', 3]],
    [['A5', 2], ['F#5', 1], ['D6', 3]],
    [['E6', 2], ['D6', 1], ['B5', 3]],
    [['A5', 2], ['B5', 1], ['C#6', 2], ['E6', 1]],
    [['D6', 6]],
  ],
  // zweite Stimme in Terzen und Sexten darunter, für die Wiederholung
  second: [
    [['F#5', 2], ['D5', 1], ['F#5', 3]],
    [['A5', 2], ['F#5', 1], ['D5', 3]],
    [['D5', 2], ['F#5', 1], ['G5', 2], ['B5', 1]],
    [['A5', 3], ['E5', 3]],
    [['F#5', 2], ['D5', 1], ['F#5', 3]],
    [['G5', 2], ['G5', 1], ['G5', 3]],
    [['E5', 2], ['G5', 1], ['A5', 2], ['C#6', 1]],
    [['F#5', 6]],
  ],
};
const B = {
  chords: ['G', 'D/F#', 'Em', 'A7', 'Bm', 'G', 'E7', 'A7'],
  melody: [
    [['B5', 2], ['D6', 1], ['G6', 3]],
    [['F#6', 2], ['E6', 1], ['D6', 3]],
    [['E6', 2], ['D6', 1], ['B5', 2], ['G5', 1]],
    [['A5', 3], ['C#6', 2], ['E6', 1]],
    [['D6', 2], ['C#6', 1], ['B5', 3]],
    [['B5', 2], ['A5', 1], ['G5', 3]],
    [['G#5', 2], ['B5', 1], ['E6', 3]],
    [['E6', 2], ['C#6', 1], ['A5', 2], ['G5', 1]],
  ],
};
/** Funkeln über der Wiederholung: je Akkord hohe Töne für die Celesta */
const GLITTER = { D: ['A6', 'F#7', 'D7'], Bm: ['F#7', 'D7', 'B6'], G: ['D7', 'B6', 'G7'], A7: ['E7', 'C#7', 'G6'], 'D/F#': ['D7', 'A6', 'F#7'], Em: ['B6', 'G7', 'E7'] };

const part = (song, from, to) => ({
  chords: song.chords.slice(from, to),
  melody: song.melody.slice(from, to),
  second: song.second?.slice(from, to),
});

export function mitternachtskuss(only) {
  const band = new Band(75, 1231, only);

  /** Eine Rakete zerplatzt: ein ferner Schlag, dann rieseln Funken herab. */
  const burst = (at, strength, sparks) => {
    band.thud(at, strength);
    sparks.forEach((note, i) => band.celesta(note, at + 0.06 + i * 0.1, 0.24 - i * 0.03, { reverb: 0.85 }));
  };

  // Sie wartet: Die Uhr tickt, die Streicher halten leise einen Klang.
  band.strings(['D3', 'A3', 'E4', 'F#4'], 0.05, 4.6, { attack: 2.2, release: 1.6, bright: 0.25, level: 0.8 });
  for (let i = 0; i < 14; i++) {
    band.celesta(i % 2 ? 'F#6' : 'A6', 0.25 + i * 0.5, 0.16 + i * 0.012, { reverb: 0.55 });
  }
  ['D3', 'A3', 'F#4'].forEach((note, i) => band.harp(note, 0.25 + i * 1.0, 0.3, 2.4));

  // Sie entdeckt ihn und winkt.
  band.flute('A5', SEE, 0.4, 0.22);
  band.flute('D6', SEE + 0.24, 0.5, 0.7);
  ['F#6', 'A6', 'D7', 'A6', 'D7'].forEach((note, i) => band.celesta(note, SEE + 0.3 + i * 0.17, 0.26, { reverb: 0.8 }));

  // Er eilt herbei: Der Bass läuft die Tonleiter hinauf, erst schnell, dann langsamer.
  const run = ['D3', 'E3', 'F#3', 'G3', 'A3', 'B3', 'C#4', 'D4', 'E4', 'F#4'];
  run.forEach((note, i) => {
    const share = i / (run.length - 1);
    band.bass(note, 2.5 + 2.35 * share ** 0.85, 0.42 + 0.16 * share, 0.3);
    if (i % 2 === 0) band.harp(note, 2.5 + 2.35 * share ** 0.85, 0.2 + 0.1 * share, 0.5);
  });

  // In den Arm genommen: Die Streicher öffnen sich, der Klang bleibt vor dem Kuss in der Schwebe.
  band.strings(['G2', 'D3', 'G3', 'B3', 'E4'], HUG - 0.5, 1.5, { attack: 0.8, release: 0.9, bright: 0.4, level: 1.0 });
  ['G2', 'D3', 'G3', 'B3', 'D4', 'G4'].forEach((note, i) => band.harp(note, HUG + i * 0.07, 0.34, 2.2));
  band.strings(['A2', 'E3', 'G3', 'B3', 'D4'], 6.25, 1.15, { attack: 0.6, release: 0.7, bright: 0.5, level: 1.05 });
  ['E5', 'G5', 'B5', 'D6', 'E6', 'G6'].forEach((note, i) => band.celesta(note, 6.45 + i * 0.13, 0.15 + i * 0.02, { reverb: 0.8 }));

  // Der Kuss: erster Glockenschlag, die erste Rakete, die Harfe rauscht auf.
  STROKES.forEach((at, i) => band.bell('D5', at, 0.2 + i * 0.02));
  burst(KISS, 0.5, ['F#7', 'D7', 'A6', 'F#6', 'D6']);
  band.strings(['D2', 'A2', 'D3', 'F#3', 'A3', 'D4'], KISS - 0.15, 2.5, { attack: 0.35, release: 1.4, bright: 0.55, level: 1.15 });
  ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'F#4', 'A4', 'D5', 'F#5'].forEach((note, i) => band.harp(note, KISS + i * 0.045, 0.4 + i * 0.012, 3, { reverb: 0.5 }));
  const sparks = [['A6', 'F#6', 'D6'], ['B6', 'G6', 'D6'], ['E7', 'C#7', 'A6'], ['D7', 'B6', 'G6'], ['G7', 'E7', 'C#7']];
  BURSTS.forEach(([at, strength], i) => burst(at, strength, sparks[i]));
  // Auftakt
  band.piano('A5', THEME_AT - STEP, 0.42);

  // Das Lied, erstes Mal: Das Klavier singt, die Celesta glänzt eine Oktave darüber.
  let at = THEME_AT;
  band.thud(at, 0.4);
  band.harp('D2', at, 0.5, 5);
  at = band.bars(at, { chords: A.chords, melody: A.melody }, CHORDS, { step: STEP, voice: 'piano', lead: 0.6, octave: 0.28, harp: 1, strings: 0.9 });

  // Mittelteil: Die Flöte übernimmt, das Cello singt darunter mit.
  const middle = at;
  at = band.bars(at, B, CHORDS, { step: STEP, voice: 'flute', lead: 0.52, harp: 1.05, strings: 1.1, bright: 0.5 });
  B.chords.forEach((name, bar) => band.cello(CHORDS[name].strings[0][0], middle + bar * 6 * STEP, 0.36, 5.5 * STEP));

  // Wiederholung: voller, mit zweiter Stimme, Bass und Funkeln. Die letzten zwei Takte werden langsamer.
  band.thud(at, 0.36);
  for (const [section, step] of [[part(A, 0, 6), STEP], [part(A, 6, 7), 0.46], [part(A, 7, 8), 0.54]]) {
    const start = at;
    at = band.bars(at, section, CHORDS, { step, voice: 'piano', lead: 0.66, octave: 0.4, harp: 1.1, strings: 1.25, bright: 0.58 });
    band.bars(start, { chords: section.chords, melody: section.melody }, CHORDS, { step, voice: 'flute', lead: 0.32, accompany: false });
    section.chords.forEach((name, bar) => {
      const from = start + bar * 6 * step;
      band.bass(CHORDS[name].bass, from, 0.5, 2.5 * step);
      band.bass(CHORDS[name].harp[1], from + 3 * step, 0.36, 2 * step);
      if (step === STEP) GLITTER[name].forEach((note, i) => band.celesta(note, from + (1 + i * 1.7) * step, 0.15, { reverb: 0.85 }));
    });
  }

  // Schluss: Der Akkord klingt aus, noch einmal die Glocke, ein letztes Funkeln.
  band.strings(['D2', 'A2', 'D3', 'F#3', 'A3'], at - 0.3, 3.2, { attack: 0.9, release: 3.2, bright: 0.4 });
  ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'F#4', 'A4', 'D5'].forEach((note, i) => band.harp(note, at + i * 0.05, 0.4 + i * 0.01, 6, { reverb: 0.5 }));
  band.piano('D5', at + 0.4, 0.38);
  band.bell('D5', at + 1, 0.13);
  [['F#5', 0.4], ['A5', 1], ['D6', 1.6], ['A6', 2.4], ['D7', 3.1]].forEach(([note, wait], i) =>
    band.celesta(note, at + wait, 0.32 - i * 0.04, { reverb: 0.85 }),
  );

  return band.track.master();
}
