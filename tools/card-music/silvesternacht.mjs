import { Band } from './synth.mjs';

// „Auld Lang Syne“ für die Silvesternacht-Karte, eigener Satz in F-Dur im Viervierteltakt.
// Die Melodie ist ein schottisches Volkslied, den Text dazu schrieb Robert Burns 1788. Sie ist gemeinfrei
// und wird in vielen Ländern zum Jahreswechsel gesungen.
//
// Einleitung (0 bis 9,6 s): Im Dorf läutet die Kirchenglocke, Streicher und Harfe warten. Zwei frühe Raketen
// zerplatzen bei 2,07 und 4,67 s, ab 7,0 s beginnt das große Feuerwerk. Die Zeiten stehen als EARLY, SHOW und
// BOMBS (in Bildern, 30 je Sekunde) in tools/card-film/silvesternacht.py, beide Seiten nur gemeinsam ändern.
// Mit der goldenen Weide und dem Gruß setzt bei 9,6 Sekunden das Lied ein.

const THEME_AT = 9.6;
const STEP = 0.3; // eine Achtel, ein Takt dauert 2,4 Sekunden
const EARLY = [62 / 30, 140 / 30];
const SHOW = 7;
/** Zündungen des großen Feuerwerks vor dem Thema, in Sekunden */
const BURSTS = [0, 14, 26, 40, 52, 64].map((frames) => SHOW + frames / 30);

const CHORDS = {
  F: { harp: ['F2', 'C3', 'F3', 'A3', 'C4', 'A3', 'F3', 'C3'], strings: [['F3', 'A3', 'C4']], bass: ['F2', 'C2'] },
  C7: { harp: ['C2', 'G2', 'E3', 'Bb3', 'C4', 'Bb3', 'E3', 'G2'], strings: [['E3', 'G3', 'Bb3', 'C4']], bass: ['C2', 'G2'] },
  'F-F7': {
    harp: ['F2', 'C3', 'F3', 'A3', 'F2', 'C3', 'Eb3', 'A3'],
    strings: [['F3', 'A3', 'C4'], ['F3', 'A3', 'C4', 'Eb4']],
    split: 4,
    bass: ['F2', 'Eb2'],
  },
  Bb: { harp: ['Bb2', 'F3', 'Bb3', 'D4', 'F4', 'D4', 'Bb3', 'F3'], strings: [['F3', 'Bb3', 'D4']], bass: ['Bb1', 'F2'] },
  'Gm-C7': {
    harp: ['G2', 'D3', 'G3', 'Bb3', 'D4', 'Bb3', 'C3', 'Bb3'],
    strings: [['F3', 'G3', 'Bb3', 'D4'], ['E3', 'G3', 'Bb3', 'C4']],
    split: 6,
    bass: ['G2', 'C2'],
  },
};

const HARMONY = ['F', 'C7', 'F-F7', 'Bb', 'F', 'C7', 'Gm-C7', 'F'];
// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln]. Der Auftakt (ein Viertel) hängt am Takt davor.
const VERSE = {
  chords: HARMONY,
  melody: [
    [['F5', 3], ['F5', 1], ['F5', 2], ['A5', 2]],
    [['G5', 3], ['F5', 1], ['G5', 2], ['A5', 2]],
    [['F5', 3], ['F5', 1], ['A5', 2], ['C6', 2]],
    [['D6', 6], ['D6', 2]],
    [['C6', 3], ['A5', 1], ['A5', 2], ['F5', 2]],
    [['G5', 3], ['F5', 1], ['G5', 2], ['A5', 2]],
    [['F5', 3], ['D5', 1], ['D5', 2], ['C5', 2]],
    [['F5', 6], ['D6', 2]],
  ],
};
const CHORUS = {
  chords: HARMONY,
  melody: [
    [['C6', 3], ['A5', 1], ['A5', 2], ['F5', 2]],
    [['G5', 3], ['F5', 1], ['G5', 2], ['D6', 2]],
    [['C6', 3], ['A5', 1], ['A5', 2], ['C6', 2]],
    [['D6', 6], ['F6', 2]],
    [['C6', 3], ['A5', 1], ['A5', 2], ['F5', 2]],
    [['G5', 3], ['F5', 1], ['G5', 2], ['A5', 2]],
    [['F5', 3], ['D5', 1], ['D5', 2], ['C5', 2]],
    [['F5', 8]],
  ],
  // zweite Stimme in Terzen und Sexten darunter
  second: [
    [['A5', 3], ['F5', 1], ['F5', 2], ['C5', 2]],
    [['E5', 3], ['D5', 1], ['E5', 2], ['Bb5', 2]],
    [['A5', 3], ['F5', 1], ['F5', 2], ['A5', 2]],
    [['Bb5', 6], ['D6', 2]],
    [['A5', 3], ['F5', 1], ['F5', 2], ['C5', 2]],
    [['E5', 3], ['D5', 1], ['E5', 2], ['E5', 2]],
    [['D5', 3], ['Bb4', 1], ['Bb4', 2], ['Bb4', 2]],
    [['A4', 8]],
  ],
};
/** Funkeln über dem Kehrreim: je Akkord hohe Töne für die Celesta */
const GLITTER = { F: ['C7', 'A6', 'F7'], C7: ['E7', 'G6', 'Bb6'], 'F-F7': ['A6', 'C7', 'Eb7'], Bb: ['D7', 'F7', 'Bb6'], 'Gm-C7': ['D7', 'Bb6', 'E7'] };

const part = (song, from, to) => ({
  chords: song.chords.slice(from, to),
  melody: song.melody.slice(from, to),
  second: song.second?.slice(from, to),
});

export function silvesternacht(only) {
  const band = new Band(58, 1788, only);
  const intro = (bar, eighth = 0) => (bar * 8 + eighth) * STEP;

  /** Eine Rakete zerplatzt: Die Harfe steigt mit ihr auf, ein ferner Schlag, dann rieseln Funken herab. */
  const burst = (at, strength, rise, sparks) => {
    rise.forEach((note, i) => band.harp(note, at - (rise.length - i) * 0.11, 0.15 + 0.03 * i, 0.5, { reverb: 0.5 }));
    band.thud(at, strength);
    sparks.forEach((note, i) => band.celesta(note, at + 0.06 + i * 0.1, 0.25 - i * 0.03, { reverb: 0.85 }));
  };

  // Einleitung: stille Nacht über dem Tal, im Dorf schlägt die Glocke.
  band.strings(['F2', 'C3', 'F3', 'A3'], 0.1, 6.7, { attack: 2.6, release: 2, bright: 0.25, level: 0.9 });
  [0.6, 3, 5.4, 7.8].forEach((at, i) => band.bell('C5', at, 0.12 + i * 0.012));
  ['F', 'Bb', 'F'].forEach((name, bar) =>
    CHORDS[name].harp.forEach((note, i) => {
      if (i % 2 === 0) band.harp(note, intro(bar, i), (i === 0 ? 0.4 : 0.28) + bar * 0.02, 4 * STEP);
    }),
  );
  burst(EARLY[0], 0.3, ['C5', 'F5', 'A5', 'C6'], ['F7', 'C7', 'A6', 'F6']);
  burst(EARLY[1], 0.34, ['D5', 'F5', 'Bb5', 'D6'], ['F7', 'D7', 'Bb6', 'F6']);

  // Das Feuerwerk beginnt: Schlag auf Schlag, die Harfe rauscht nach oben, die Streicher schwellen an.
  band.strings(['E3', 'G3', 'Bb3', 'C4'], intro(3) - 0.3, 2.3, { attack: 1.2, release: 1, bright: 0.5, level: 1.05 });
  const sparks = [['A6', 'F6', 'C6'], ['G6', 'E6', 'C6'], ['Bb6', 'G6', 'E6'], ['C7', 'G6', 'E6'], ['E7', 'C7', 'Bb6'], ['G7', 'E7', 'C7']];
  BURSTS.forEach((at, i) => burst(at, 0.3 + i * 0.04, [], sparks[i]));
  ['C2', 'G2', 'E3'].forEach((note, i) => band.harp(note, intro(3, i * 2), 0.42, 4 * STEP));
  const run = ['G3', 'A3', 'Bb3', 'C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'Bb4', 'C5', 'D5', 'E5', 'G5', 'Bb5'];
  run.forEach((note, i) => {
    const share = i / run.length;
    band.harp(note, intro(3, 4) + 1.12 * share ** 0.85, 0.2 + 0.26 * share, 1.6, { reverb: 0.5 });
  });
  // Auftakt
  band.piano('C5', THEME_AT - 2 * STEP, 0.5);
  band.celesta('C6', THEME_AT - 2 * STEP, 0.16, { reverb: 0.7 });

  // Strophe: Das Klavier singt, die Celesta glänzt eine Oktave darüber.
  let at = THEME_AT;
  band.thud(at, 0.5);
  band.harp('F1', at, 0.5, 5);
  at = band.bars(at, VERSE, CHORDS, { step: STEP, voice: 'piano', lead: 0.62, octave: 0.3, harp: 1, strings: 0.9 });

  // Kehrreim: voller, mit zweiter Stimme, Flöte, Bass und Funkeln. Die letzten zwei Takte werden langsamer.
  band.thud(at, 0.42);
  const sections = [[part(CHORUS, 0, 6), STEP], [part(CHORUS, 6, 7), 0.34], [part(CHORUS, 7, 8), 0.4]];
  for (const [section, step] of sections) {
    const start = at;
    at = band.bars(at, section, CHORDS, { step, voice: 'piano', lead: 0.68, octave: 0.42, harp: 1.1, strings: 1.25, bright: 0.58 });
    band.bars(start, { chords: section.chords, melody: section.melody }, CHORDS, { step, voice: 'flute', lead: 0.36, accompany: false });
    section.chords.forEach((name, bar) => {
      const from = start + bar * 8 * step;
      CHORDS[name].bass.forEach((note, i) => band.bass(note, from + i * 4 * step, 0.5, 3 * step));
      if (step === STEP) GLITTER[name].forEach((note, i) => band.celesta(note, from + (1 + i * 2.5) * step, 0.15, { reverb: 0.85 }));
    });
  }

  // Schluss: Der Akkord klingt aus, noch einmal die Glocke, ein letztes Funkeln.
  band.strings(['F2', 'C3', 'F3', 'A3', 'C4'], at - 0.3, 3.4, { attack: 0.9, release: 3.2, bright: 0.4 });
  ['F2', 'C3', 'F3', 'A3', 'C4', 'F4', 'A4', 'C5', 'F5'].forEach((note, i) =>
    band.harp(note, at + i * 0.05, 0.4 + i * 0.01, 6, { reverb: 0.5 }),
  );
  band.piano('F5', at + 0.4, 0.4);
  band.bell('C5', at + 1, 0.13);
  [['A5', 0.4], ['C6', 1], ['F6', 1.6], ['C7', 2.4], ['F7', 3.1]].forEach(([note, wait], i) =>
    band.celesta(note, at + wait, 0.32 - i * 0.04, { reverb: 0.85 }),
  );

  return band.track.master();
}
