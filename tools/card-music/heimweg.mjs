import { Band } from './synth.mjs';

// „Heimweg“, eigenes Stück für die Herbstkarte. E-Dur, Dreivierteltakt, 75 Viertel pro Minute.
//
// Warm, ländlich und geborgen: Eine Gitarre zupft, ein Cello singt, das Klavier setzt nur wenige
// Töne dazu. Nichts daran ist weihnachtlich. Die Einleitung folgt dem Film: weit und luftig über
// den Herbsthügeln (0 bis 3 s), fließender an der Allee entlang (ab 3 s), ein kleiner Aufschwung,
// wenn das Gartentor aufgeht und die Lichter angehen (ab 7,4 s), und bei 9,6 Sekunden löst sich
// alles auf: Der Gruß erscheint, das Thema beginnt.

const THEME_AT = 9.6;
const STEP = 0.4;

const CHORDS = {
  E: { harp: ['E2', 'B2', 'E3', 'G#3', 'B3', 'G#3'], strings: [['G#3', 'B3', 'E4']] },
  'E/G#': { harp: ['G#2', 'B2', 'E3', 'G#3', 'B3', 'E3'], strings: [['G#3', 'B3', 'E4']] },
  A: { harp: ['A2', 'E3', 'A3', 'C#4', 'E4', 'C#4'], strings: [['A3', 'C#4', 'E4']] },
  B: { harp: ['B2', 'F#3', 'B3', 'D#4', 'F#4', 'D#4'], strings: [['F#3', 'B3', 'D#4']] },
  'C#m': { harp: ['C#3', 'G#3', 'C#4', 'E4', 'G#4', 'E4'], strings: [['G#3', 'C#4', 'E4']] },
  'F#m7-B7': {
    harp: ['F#2', 'C#3', 'A3', 'B2', 'A3', 'D#4'],
    strings: [['A3', 'C#4', 'E4'], ['A3', 'B3', 'D#4']],
    split: 3,
  },
  'F#m': { harp: ['F#2', 'C#3', 'F#3', 'A3', 'C#4', 'A3'], strings: [['F#3', 'A3', 'C#4']] },
  'F#m7': { harp: ['F#2', 'C#3', 'E3', 'A3', 'C#4', 'A3'], strings: [['A3', 'C#4', 'E4']] },
  'Bsus-B': {
    harp: ['B2', 'F#3', 'B3', 'E4', 'B3', 'D#4'],
    strings: [['F#3', 'B3', 'E4'], ['F#3', 'B3', 'D#4']],
    split: 4,
  },
  'A/E': { harp: ['E2', 'A2', 'C#3', 'E3', 'A3', 'E3'], strings: [['A3', 'C#4', 'E4']] },
};

// Melodie des Cellos: je Takt eine Liste aus [Ton, Länge in Achteln].
const FIRST = {
  chords: ['E', 'E/G#', 'A', 'B', 'C#m', 'A', 'F#m7-B7', 'E'],
  melody: [
    [['B3', 2], ['E4', 2], ['G#4', 2]],
    [['G#4', 4], ['F#4', 1], ['E4', 1]],
    [['E4', 2], ['A4', 4]],
    [['F#4', 4], ['D#4', 2]],
    [['G#4', 2], ['E4', 2], ['C#4', 2]],
    [['C#4', 2], ['E4', 4]],
    [['F#4', 3], ['D#4', 3]],
    [['E4', 6]],
  ],
};
const MIDDLE = {
  chords: ['A', 'E/G#', 'F#m', 'B', 'A', 'E/G#', 'F#m7', 'Bsus-B'],
  melody: [
    [['E4', 2], ['A4', 2], ['C#5', 2]],
    [['B4', 4], ['G#4', 2]],
    [['A4', 2], ['F#4', 2], ['C#4', 2]],
    [['D#4', 4], ['F#4', 2]],
    [['E4', 2], ['A4', 2], ['C#5', 2]],
    [['B4', 4], ['E5', 2]],
    [['C#5', 4], ['A4', 2]],
    [['B4', 6]],
  ],
};

export function heimweg(only) {
  const band = new Band(76, 1001, only);
  const intro = (bar, eighth = 0) => (bar * 6 + eighth) * STEP;

  // Weit und luftig über den Hügeln: ein langer Celloton, darüber einzelne Gitarrentöne.
  band.cello('E3', 0.2, 0.42, 2.3);
  band.cello('B3', 2.5, 0.42, 2.2);
  band.strings(['E3', 'B3', 'F#4'], 0.1, 2.4, { attack: 1.6, release: 1.6, bright: 0.3, level: 0.6 });
  [['B4', 0.5], ['E5', 1.2], ['F#5', 1.9]].forEach(([note, at]) => band.guitar(note, at, 0.3, 2.5, { reverb: 0.5 }));
  // Ab 3 s fließender: Die Gitarre beginnt zu zupfen, das Cello steigt mit.
  ['A', 'E/G#'].forEach((name, i) => {
    CHORDS[name].harp.forEach((note, k) => band.guitar(note, intro(i + 1, k) + 0.6, k === 0 ? 0.42 : 0.3, 4 * STEP));
  });
  band.cello('C#4', 4.9, 0.46, 2.2);
  // Gartentor und Lichter: ein kleiner Aufschwung, der sich bei 9,6 s auflöst.
  ['B2', 'F#3', 'B3', 'E4', 'F#4', 'B4'].forEach((note, k) => band.guitar(note, 7.4 + k * 0.3, 0.36 + k * 0.03, 2));
  band.cello('F#4', 7.3, 0.5, 1.1);
  band.cello('A4', 8.45, 0.56, 1.05);
  band.strings(['F#3', 'A3', 'B3', 'D#4'], 7.3, 2.1, { attack: 1.2, release: 0.6, bright: 0.5, level: 0.9 });
  [['D#5', 8.6], ['F#5', 8.9], ['B5', 9.2]].forEach(([note, at], i) => band.piano(note, at, 0.3 + i * 0.04));

  // Thema, Mittelteil und Wiederkehr mit je acht Takten
  const play = { step: STEP, voice: 'cello', pluck: 'guitar' };
  let at = THEME_AT;
  band.piano('E5', at + 0.02, 0.4);
  band.piano('B5', at + 0.22, 0.34);
  at = band.bars(at, FIRST, CHORDS, { ...play, harp: 1, strings: 0.45, lead: 0.62 });
  // Das Klavier antwortet im Mittelteil mit wenigen Tönen.
  [[0, 'C#6'], [2, 'A5'], [4, 'C#6'], [5, 'E6'], [7, 'F#5']].forEach(([bar, note]) =>
    band.piano(note, at + (bar * 6 + 4) * STEP, 0.44),
  );
  at = band.bars(at, MIDDLE, CHORDS, { ...play, harp: 1.05, strings: 0.6, bright: 0.5, lead: 0.7 });
  [[1, 'B5'], [3, 'F#5'], [5, 'E5']].forEach(([bar, note]) => band.piano(note, at + (bar * 6 + 4) * STEP, 0.42));
  at = band.bars(at, FIRST, CHORDS, { ...play, harp: 1, strings: 0.6, bright: 0.5, lead: 0.64 });

  // Ausklang: angekommen. Langsamer werden, die Gitarre fächert den letzten Akkord auf.
  at = band.bars(at, { chords: ['A/E'], melody: [[['C#4', 2], ['E4', 4]]] }, CHORDS, { ...play, step: 0.46, harp: 0.8, strings: 0.5, lead: 0.52 });
  ['E2', 'B2', 'E3', 'G#3', 'B3', 'E4'].forEach((note, i) => band.guitar(note, at + i * 0.07, 0.4, 6, { reverb: 0.45 }));
  band.cello('E3', at + 0.1, 0.5, 3.4);
  band.cello('B3', at + 0.2, 0.4, 3.2);
  band.strings(['G#3', 'B3', 'E4'], at, 3, { attack: 0.8, release: 3, bright: 0.4, level: 0.6 });
  band.piano('B5', at + 1.4, 0.3);
  band.piano('E6', at + 2.1, 0.26);

  return band.track.master();
}
