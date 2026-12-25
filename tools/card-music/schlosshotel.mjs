import { Band } from './synth.mjs';

// „Schlosshotel“, eigenes ruhiges Kaminlied für die Silvesterkarte mit dem Schloss im Park. F-Dur, Viervierteltakt,
// 60 Schläge je Minute: Eine Achtel dauert eine halbe Sekunde (15 Bilder), ein Takt vier Sekunden und füllt genau
// die Filmschleife. Melodie und Satz sind eigens geschrieben: Das Cello singt, die Harfe wiegt in Achteln, Streicher
// liegen darunter, die Celesta legt einen Schimmer darüber.
//
// Die Einleitung folgt dem Film (Zeiten in Bildern stehen in tools/card-film/schlosshotel.py, beide Seiten nur
// gemeinsam ändern): Flug über die Dächer mit einem Hornruf, fern platzen die Bomben der Nachbarn (0,27 / 0,87 /
// 1,47 / 2,0 / 2,53 / 3,13 s). Von 3,27 bis 4,47 s schwingen die Flügel des Portals auf (Harfe aufwärts), bei 5,0 s
// ist die Kamera im Haus. Ab 5,87 s fällt der Blick auf das Bogenfenster, draußen zünden sechs Bomben (6,1 / 6,33 /
// 6,6 / 6,87 / 7,1 / 7,33 s), ab 7,1 s platzt im großen Feuerwerk jede halbe Sekunde eine. Von 7,73 bis 9,47 s nehmen
// sich die beiden in den Arm (Cello steigt), bei 9,6 s zündet die goldene Bombe, der Gruß erscheint, und das Lied
// setzt ein. Dazu schlägt die Turmuhr Mitternacht: zwölf Schläge, alle zwei Sekunden einer.

const THEME_AT = 9.6;
const STEP = 0.5; // eine Achtel
const BAR = 4;

/** Begleitung: je Achtel ein Ton der Harfe, darunter ein oder zwei Akkorde der Streicher. A# ist das B der Tonart. */
const CHORDS = {
  F: { harp: ['F2', 'C3', 'F3', 'A3', 'C4', 'A3', 'F3', 'C3'], strings: [['F3', 'A3', 'C4']] },
  Dm: { harp: ['D2', 'A2', 'D3', 'F3', 'A3', 'F3', 'D3', 'A2'], strings: [['D3', 'F3', 'A3']] },
  Bb: { harp: ['A#1', 'F2', 'A#2', 'D3', 'F3', 'D3', 'A#2', 'F2'], strings: [['A#2', 'D3', 'F3']] },
  C7: { harp: ['C2', 'G2', 'A#2', 'E3', 'G3', 'E3', 'A#2', 'G2'], strings: [['C3', 'E3', 'G3', 'A#3']] },
  'F/A': { harp: ['A1', 'F2', 'C3', 'F3', 'A3', 'F3', 'C3', 'F2'], strings: [['A2', 'C3', 'F3']] },
  Gm: { harp: ['G1', 'D2', 'G2', 'A#2', 'D3', 'A#2', 'G2', 'D2'], strings: [['G2', 'A#2', 'D3']] },
  'Gm-C7': { harp: ['G1', 'D2', 'G2', 'A#2', 'C2', 'G2', 'A#2', 'E3'], strings: [['G2', 'A#2', 'D3'], ['C3', 'E3', 'G3', 'A#3']], split: 4 },
  'Csus-C7': { harp: ['C2', 'G2', 'C3', 'F3', 'C2', 'G2', 'A#2', 'E3'], strings: [['C3', 'F3', 'G3'], ['C3', 'E3', 'G3', 'A#3']], split: 4 },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln], acht Achtel je Takt.
/** Thema: ein ruhiger Bogen, der zweimal zur Quinte aufsteigt und beim zweiten Mal darüber hinausgeht. */
const THEME = {
  chords: ['F', 'Dm', 'Bb', 'C7', 'F/A', 'Bb', 'Gm-C7', 'F'],
  melody: [
    [['A4', 3], ['C5', 1], ['F5', 4]],
    [['E5', 2], ['D5', 2], ['A4', 4]],
    [['D5', 3], ['F5', 1], ['D5', 2], ['A#4', 2]],
    [['C5', 5], ['A#4', 1], ['A4', 1], ['G4', 1]],
    [['A4', 3], ['C5', 1], ['F5', 4]],
    [['G5', 2], ['F5', 2], ['D5', 4]],
    [['A#4', 2], ['D5', 2], ['C5', 2], ['E5', 2]],
    [['F5', 8]],
  ],
  second: [
    [['F4', 3], ['A4', 1], ['C5', 4]],
    [['C5', 2], ['A4', 2], ['F4', 4]],
    [['A#4', 3], ['D5', 1], ['A#4', 2], ['F4', 2]],
    [['G4', 5], ['G4', 1], ['F4', 1], ['E4', 1]],
    [['F4', 3], ['A4', 1], ['C5', 4]],
    [['D5', 2], ['D5', 2], ['A#4', 4]],
    [['G4', 2], ['A#4', 2], ['G4', 2], ['A#4', 2]],
    [['A4', 8]],
  ],
};
/** Mittelteil: vier Takte in Moll, die Flöte führt, am Ende steht die Dominante und führt zurück. */
const MIDDLE = {
  chords: ['Dm', 'Bb', 'Gm', 'Csus-C7'],
  melody: [
    [['F5', 2], ['E5', 1], ['D5', 1], ['A4', 4]],
    [['D5', 2], ['C5', 1], ['A#4', 1], ['F4', 4]],
    [['A#4', 2], ['C5', 1], ['D5', 1], ['G5', 3], ['F5', 1]],
    [['F5', 4], ['E5', 4]],
  ],
};
/** Schluss des Themas beim letzten Mal: Es steigt zum hohen F und bleibt dort. */
const THEME_END = {
  chords: THEME.chords,
  melody: [...THEME.melody.slice(0, 6), [['A#4', 2], ['D5', 2], ['G5', 2], ['E5', 2]], [['F5', 8]]],
  second: [...THEME.second.slice(0, 6), [['G4', 2], ['A#4', 2], ['C5', 2], ['A#4', 2]], [['A4', 8]]],
};

/** Eine Bombe platzt: dumpfer Schlag in der Ferne, darüber fallende Glitzertöne und ein Knistern. */
function burst(band, at, level, notes) {
  band.thud(at, 0.7 * level);
  notes.forEach((note, i) => band.celesta(note, at + 0.02 + i * 0.045, (0.3 - i * 0.03) * (0.6 + 0.4 * level), { reverb: 0.75 }));
  band.bells(at + 0.06, 0.14 * level, { pan: 0.25, reverb: 0.7 });
}

export function schlosshotel(only) {
  const band = new Band(98, 1893, only);

  // 0 bis 3,3 s: Flug über die Dächer. Tiefe Streicher, ein Hornruf vom Turm, fern feiern die Nachbarn.
  band.strings(['F2', 'C3', 'F3'], 0.0, 3.4, { attack: 1.4, release: 1.2, bright: 0.2, level: 0.95 });
  band.strings(['A3', 'C4', 'F4'], 1.2, 2.2, { attack: 1.2, release: 1.0, bright: 0.28, level: 0.7 });
  [['C4', 0.4, 0.3], ['F4', 0.65, 0.35], ['A4', 0.9, 0.3], ['C5', 1.15, 1.0]].forEach(([note, at, hold]) => band.horn(note, at, 0.4, hold, { reverb: 0.8 }));
  [['F2', 0.0], ['C3', 1.0], ['F2', 2.0], ['A2', 3.0]].forEach(([note, at]) => band.harp(note, at, 0.32, 1.8));
  [[8, 'E7'], [26, 'C7'], [44, 'F7'], [60, 'D7'], [76, 'A6'], [94, 'C7']].forEach(([frame, note], i) => {
    band.thud(frame / 30, 0.16 + 0.02 * i);
    band.celesta(note, frame / 30 + 0.03, 0.13, { reverb: 0.8 });
  });

  // 3,27 bis 4,47 s: Die Flügel des Portals schwingen auf, die Harfe steigt über der Dominante.
  band.strings(['C3', 'G3', 'A#3', 'E4'], 3.1, 1.9, { attack: 1.0, release: 0.6, bright: 0.36, level: 1.0 });
  ['C3', 'E3', 'G3', 'A#3', 'C4', 'E4', 'G4', 'A#4', 'C5', 'E5'].forEach((note, i) => band.harp(note, 98 / 30 + i * 0.12, 0.26 + i * 0.016, 1.4, { reverb: 0.5 }));

  // 5,0 s: im Haus. Ein warmer Akkord, zwei Schritte durch die Vorhalle.
  band.strings(['F3', 'A3', 'C4', 'F4'], 4.85, 1.2, { attack: 0.5, release: 0.9, bright: 0.3, level: 0.9 });
  ['F2', 'C3', 'F3', 'A3', 'C4'].forEach((note, i) => band.harp(note, 5.0 + i * 0.035, 0.36, 2.2));
  [['A4', 5.25], ['C5', 5.5]].forEach(([note, at]) => band.piano(note, at, 0.3));

  // 5,87 bis 7,6 s: Blick auf das Bogenfenster. Draußen zünden die ersten Bomben, dann beginnt das große Feuerwerk.
  band.strings(['A#2', 'F3', 'A#3', 'D4'], 5.75, 1.9, { attack: 0.7, release: 0.8, bright: 0.34, level: 1.0 });
  band.piano('F5', 5.87, 0.34);
  [[183, ['D7', 'A#6', 'F6']], [190, ['F7', 'D7']], [198, ['C7', 'A6', 'F6']], [206, ['G7', 'D7']], [213, ['A#6', 'F6', 'D6']], [220, ['E7', 'C7']]].forEach(([frame, notes], i) => {
    burst(band, frame / 30, 0.34 + 0.04 * i, notes);
  });

  // 7,73 bis 9,47 s: Die beiden nehmen sich in den Arm. Das Cello steigt über der Dominante, die Streicher schwellen an.
  band.strings(['C3', 'G3', 'A#3', 'E4'], 7.5, 2.1, { attack: 1.6, release: 0.4, bright: 0.55, level: 1.3 });
  [['G3', 7.73, 0.44], ['A3', 8.2, 0.44], ['A#3', 8.67, 0.42], ['C4', 9.1, 0.46]].forEach(([note, at, hold], i) => band.cello(note, at, 0.5 + i * 0.06, hold, { reverb: 0.5 }));
  [7.6, 8.1, 8.6, 9.1].forEach((at, i) => burst(band, at, 0.26 + 0.03 * i, i % 2 ? ['A6', 'F6'] : ['G6', 'E6']));
  ['C4', 'E4', 'G4', 'A#4', 'C5', 'E5', 'G5', 'A#5', 'C6', 'E6'].forEach((note, i) => band.harp(note, 9.1 + i * 0.048, 0.24 + i * 0.02, 1.2, { reverb: 0.5 }));

  // 9,6 s: goldene Bombe, Gruß, Lied.
  burst(band, THEME_AT, 1.0, ['F7', 'C7', 'A6', 'F6']);

  let at = THEME_AT;
  let bars = 0;
  const play = (section, options) => {
    const from = at;
    at = band.bars(at, section, CHORDS, { step: STEP, pluck: 'harp', ring: 3, ...options });
    for (let time = from; time < at - 0.01; time += BAR, bars++) {
      // Mitternacht: zwölf Glockenschläge, alle zwei Sekunden einer
      [0, 2].forEach((shift, i) => {
        if (bars * 2 + i < 12) band.bell('F3', time + shift, 0.26 - (bars * 2 + i) * 0.007, { pan: -0.3 });
      });
      // Zu jedem Taktanfang platzt im Film wieder die goldene Bombe, weit weg hinter dem Fenster
      if (bars > 0) burst(band, time, 0.24, ['F7', 'C7', 'A6']);
      band.thud(time + 2, 0.1);
    }
  };
  play(THEME, { voice: 'cello', lead: 0.7, octave: 0.22, shine: 1, harp: 0.8, strings: 1.05, bright: 0.4 });
  play(MIDDLE, { voice: 'flute', lead: 0.56, octave: 0.16, shine: 1, harp: 0.76, strings: 1.15, bright: 0.36 });
  play(THEME_END, { voice: 'cello', lead: 0.76, octave: 0.3, shine: 1, harp: 0.86, strings: 1.3, bright: 0.5 });

  // Schluss: Der Dreiklang steigt noch einmal auf, der Akkord klingt aus wie die Glut.
  const end = at;
  ['F4', 'A4', 'C5', 'F5', 'A5', 'C6', 'F6'].forEach((note, i) => band.celesta(note, end - 1.4 + i * 0.18, 0.28, { reverb: 0.7 }));
  band.strings(['F2', 'C3', 'F3', 'A3', 'C4', 'F4'], end - 0.1, 2.6, { attack: 0.2, release: 2.8, bright: 0.42, level: 1.15 });
  ['F2', 'C3', 'F3', 'A3', 'C4', 'F4', 'A4'].forEach((note, i) => band.harp(note, end + i * 0.04, 0.34, 4, { reverb: 0.5 }));
  band.cello('F3', end, 0.55, 2.2, { reverb: 0.6 });
  burst(band, end, 0.5, ['F7', 'C7', 'A6', 'F6']);

  return band.track.master();
}
