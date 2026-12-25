import { Band } from './synth.mjs';

// „Königstein“, eigene kleine Feuerwerksmusik für die Silvesterkarte mit der Villa über der Stadt. C-Dur,
// Viervierteltakt, 120 Schläge je Minute: Ein Schlag dauert eine halbe Sekunde (15 Bilder), ein Takt zwei Sekunden,
// zwei Takte passen in die Filmschleife. Melodie und Satz sind eigens geschrieben, im Ton einer festlichen
// barocken Freiluftmusik: punktierter Schritt im Horn, gezupfte Begleitung, Streicher darunter.
//
// Die Einleitung folgt dem Film (Zeiten in Bildern stehen in tools/card-film/koenigstein.py, beide Seiten nur
// gemeinsam ändern): Nacht über der Burg, ein Hornruf, fern die Glocke der Stadtkirche. Über der Altstadt platzen
// kleine Bomben (0,6 / 2,1 / 2,6 s), drei frühe Raketen über dem Gaisberg zerplatzen auf die Taktanfänge bei
// 1,6 / 3,6 / 5,6 s. Ab 7,1 s beginnt das große Feuerwerk, und von 7,6 s an
// steigt im Turm das Licht: vier Schritte aufwärts, je ein Schlag (7,6 / 8,1 / 8,6 / 9,1 s). Bei 9,6 s ist es in
// der Turmstube, die goldene Bombe zündet, der Gruß erscheint, und das Thema setzt ein. Dazu schlägt die Glocke
// Mitternacht: zwölf Schläge, einer je Takt.

const THEME_AT = 9.6;
const STEP = 0.25; // eine Achtel
const BAR = 2;

/** Begleitung: je Achtel ein gezupfter Ton, darunter ein oder zwei Akkorde der Streicher. */
const CHORDS = {
  C: { harp: ['C3', 'G3', 'C4', 'E4', 'G3', 'C4', 'E4', 'G4'], strings: [['C3', 'G3', 'E4']] },
  'F-C': { harp: ['F2', 'C3', 'F3', 'A3', 'C3', 'G3', 'C4', 'E4'], strings: [['F2', 'C3', 'A3'], ['C3', 'G3', 'E4']], split: 4 },
  'Dm-G7': { harp: ['D3', 'A3', 'D4', 'F4', 'G2', 'D3', 'F3', 'B3'], strings: [['D3', 'A3', 'F4'], ['G2', 'D3', 'B3', 'F4']], split: 4 },
  'C-G': { harp: ['C3', 'G3', 'C4', 'E4', 'G2', 'D3', 'G3', 'B3'], strings: [['C3', 'G3', 'E4'], ['G2', 'D3', 'B3']], split: 4 },
  F: { harp: ['F2', 'C3', 'F3', 'A3', 'C3', 'F3', 'A3', 'C4'], strings: [['F2', 'C3', 'A3']] },
  'C/G-G7': { harp: ['G2', 'E3', 'G3', 'C4', 'G2', 'D3', 'F3', 'B3'], strings: [['G2', 'E3', 'C4'], ['G2', 'D3', 'F3', 'B3']], split: 4 },
  G: { harp: ['G2', 'D3', 'G3', 'B3', 'D3', 'G3', 'B3', 'D4'], strings: [['G2', 'D3', 'B3']] },
  'Am-D7': { harp: ['A2', 'E3', 'A3', 'C4', 'D3', 'A3', 'C4', 'F#4'], strings: [['A2', 'E3', 'C4'], ['D3', 'A3', 'C4', 'F#4']], split: 4 },
  Am: { harp: ['A2', 'E3', 'A3', 'C4', 'E3', 'A3', 'C4', 'E4'], strings: [['A2', 'E3', 'C4']] },
  G7: { harp: ['G2', 'D3', 'F3', 'B3', 'D3', 'F3', 'B3', 'D4'], strings: [['G2', 'D3', 'F3', 'B3']] },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln].
/** Thema: punktiert aufwärts wie ein festlicher Aufzug, im zweiten Viertakter hinauf zum hohen C. */
const THEME = {
  chords: ['C', 'F-C', 'Dm-G7', 'C-G', 'C', 'F', 'C/G-G7', 'C'],
  melody: [
    [['C5', 3], ['D5', 1], ['E5', 2], ['G5', 2]],
    [['A5', 2], ['G5', 1], ['F5', 1], ['E5', 4]],
    [['F5', 3], ['E5', 1], ['D5', 2], ['B4', 2]],
    [['C5', 2], ['E5', 2], ['D5', 4]],
    [['E5', 3], ['F5', 1], ['G5', 2], ['C6', 2]],
    [['C6', 2], ['B5', 1], ['A5', 1], ['A5', 2], ['F5', 2]],
    [['G5', 2], ['E5', 1], ['C5', 1], ['D5', 3], ['B4', 1]],
    [['C5', 6], ['G4', 2]],
  ],
  second: [
    [['E4', 3], ['F4', 1], ['G4', 2], ['E5', 2]],
    [['F5', 2], ['E5', 1], ['D5', 1], ['C5', 4]],
    [['D5', 3], ['C5', 1], ['B4', 2], ['G4', 2]],
    [['G4', 2], ['C5', 2], ['B4', 4]],
    [['C5', 3], ['D5', 1], ['E5', 2], ['G5', 2]],
    [['A5', 2], ['G5', 1], ['F5', 1], ['F5', 2], ['C5', 2]],
    [['E5', 2], ['C5', 1], ['G4', 1], ['B4', 3], ['G4', 1]],
    [['E4', 6], ['E4', 2]],
  ],
};
/** Schluss des Themas beim letzten Mal: statt abzusinken steigt es zum hohen C und bleibt dort. */
const THEME_END = {
  chords: THEME.chords,
  melody: [...THEME.melody.slice(0, 6), [['G5', 2], ['C6', 2], ['D6', 3], ['B5', 1]], [['C6', 8]]],
  second: [...THEME.second.slice(0, 6), [['E5', 2], ['G5', 2], ['B5', 3], ['G5', 1]], [['E5', 8]]],
};
/** Mittelteil: leichter, in G-Dur beginnend, die Flöte führt. Am Ende steht die Dominante und führt zurück. */
const MIDDLE = {
  chords: ['G', 'C', 'Am-D7', 'G', 'Am', 'F', 'Dm-G7', 'G7'],
  melody: [
    [['D5', 2], ['B4', 1], ['D5', 1], ['G5', 4]],
    [['E5', 2], ['C5', 1], ['E5', 1], ['G5', 4]],
    [['A5', 3], ['G5', 1], ['F#5', 2], ['D5', 2]],
    [['G5', 2], ['D5', 2], ['B4', 4]],
    [['C5', 2], ['E5', 2], ['A5', 2], ['G5', 1], ['F5', 1]],
    [['F5', 2], ['A5', 2], ['C6', 4]],
    [['D6', 3], ['C6', 1], ['B5', 2], ['G5', 2]],
    [['F5', 2], ['D5', 2], ['G5', 4]],
  ],
};

/** Eine Bombe platzt: dumpfer Schlag in der Ferne, darüber fallende Glitzertöne und ein Knistern. */
function burst(band, at, level, notes) {
  band.thud(at, 0.7 * level);
  notes.forEach((note, i) => band.celesta(note, at + 0.02 + i * 0.045, (0.3 - i * 0.03) * (0.6 + 0.4 * level), { reverb: 0.75 }));
  band.bells(at + 0.06, 0.14 * level, { pan: 0.25, reverb: 0.7 });
}

/** Eine Rakete steigt: ein leiser, schneller Lauf nach oben, der im Zündmoment ankommt. */
function rise(band, at, level, notes) {
  notes.forEach((note, i) => band.celesta(note, at - (notes.length - i) * 0.075, (0.12 + i * 0.02) * level, { reverb: 0.6 }));
}

export function koenigstein(only) {
  const band = new Band(64, 1891, only);

  // 0 bis 7,6 s: Nacht über Burg und Stadt. Tiefe Streicher, ein Hornruf von der Burg, fern die Kirchenglocke.
  band.strings(['C2', 'G2', 'C3'], 0.0, 3.8, { attack: 1.6, release: 1.4, bright: 0.2, level: 0.9 });
  band.strings(['C3', 'G3', 'E4'], 1.4, 2.4, { attack: 1.2, release: 1.2, bright: 0.25, level: 0.7 });
  band.strings(['F2', 'C3', 'A3', 'F4'], 3.6, 2.2, { attack: 0.9, release: 1.0, bright: 0.3, level: 0.95 });
  band.strings(['G2', 'D3', 'B3', 'G4'], 5.6, 2.2, { attack: 1.0, release: 0.8, bright: 0.42, level: 1.15 });
  [['G3', 0.35, 0.3], ['C4', 0.6, 0.35], ['E4', 0.85, 0.3], ['G4', 1.1, 0.9]].forEach(([note, at, hold]) => band.horn(note, at, 0.42, hold, { reverb: 0.8 }));
  [['A3', 4.35, 0.3], ['C4', 4.6, 0.35], ['F4', 4.85, 0.3], ['A4', 5.1, 0.8]].forEach(([note, at, hold]) => band.horn(note, at, 0.46, hold, { reverb: 0.75 }));
  [['G4', 2.6, 0.4], ['E4', 3.1, 0.8]].forEach(([note, at, hold]) => band.flute(note, at, 0.36, hold, { reverb: 0.7 }));
  ['G3', 'G3', 'G3'].forEach((note, i) => band.bell(note, 1.6 + i * 2, 0.16 + i * 0.02, { pan: 0.3 }));
  // Schritte im Bass halten den Takt schon bereit
  [['C3', 1.6], ['G2', 2.6], ['F2', 3.6], ['C3', 4.6], ['G2', 5.6], ['D3', 6.6]].forEach(([note, at]) => band.harp(note, at, 0.34, 1.6));

  // Über der Altstadt platzen schon kleine Bomben (0,6 / 2,1 / 2,6 s): nur ein ferner Schlag und ein Glitzern
  [[0.6, 'D7'], [2.1, 'C7'], [2.6, 'E7']].forEach(([at, note]) => {
    band.thud(at, 0.2);
    band.celesta(note, at + 0.03, 0.14, { reverb: 0.8 });
  });
  // Die drei frühen Raketen, weit weg über dem Gaisberg
  rise(band, 1.6, 0.8, ['G5', 'C6', 'E6', 'G6']);
  burst(band, 1.6, 0.4, ['E7', 'C7', 'G6']);
  rise(band, 3.6, 0.9, ['A5', 'C6', 'F6', 'A6']);
  burst(band, 3.6, 0.45, ['F7', 'C7', 'A6']);
  rise(band, 5.6, 1.0, ['G5', 'B5', 'D6', 'G6']);
  burst(band, 5.6, 0.5, ['D7', 'B6', 'G6']);

  // 7,1 s: das große Feuerwerk beginnt. 7,6 bis 9,1 s: Das Licht steigt im Turm, vier Schritte über der Dominante.
  burst(band, 7.1, 0.5, ['B6', 'G6', 'D6']);
  band.strings(['G2', 'D3', 'F3', 'B3', 'D4'], 7.5, 2.0, { attack: 1.6, release: 0.4, bright: 0.6, level: 1.35 });
  [['G4', 'B4'], ['A4', 'C5'], ['B4', 'D5'], ['D5', 'F5']].forEach(([low, high], i) => {
    const at = 7.6 + i * 0.5;
    band.horn(low, at, 0.5 + i * 0.07, 0.42, { reverb: 0.55 });
    band.celesta(high, at, 0.4 + i * 0.06, { reverb: 0.6 });
    band.harp('G2', at, 0.36 + i * 0.04, 0.8);
    band.thud(at, 0.2 + i * 0.08);
    burst(band, at, 0.3 + i * 0.05, i % 2 ? ['A6', 'F6'] : ['G6', 'D6']);
  });
  // Auftakt: ein Lauf der Harfe hinauf ins Thema
  ['G3', 'B3', 'D4', 'F4', 'G4', 'B4', 'D5', 'F5', 'G5', 'B5'].forEach((note, i) => {
    band.harp(note, 9.1 + i * 0.048, 0.26 + i * 0.02, 1.2, { reverb: 0.5 });
  });

  // 9,6 s: Turmstube, goldene Bombe, Gruß, Thema.
  burst(band, THEME_AT, 1.0, ['G7', 'E7', 'C7', 'G6']);

  let at = THEME_AT;
  let bars = 0;
  const play = (section, options) => {
    const from = at;
    at = band.bars(at, section, CHORDS, { step: STEP, pluck: 'guitar', ring: 2.2, ...options });
    for (let time = from; time < at - 0.01; time += BAR, bars++) {
      // Mitternacht: zwölf Glockenschläge, einer je Takt
      if (bars < 12) band.bell('C4', time, 0.3 - bars * 0.008, { pan: -0.3 });
      // Alle zwei Takte platzt im Film wieder die goldene Bombe
      if (bars % 2 === 0 && bars > 0) burst(band, time, 0.36, ['E7', 'C7', 'G6']);
      // Ein leiser Paukenschlag auf die Eins und die Drei trägt den Schritt
      band.thud(time, 0.2);
      band.thud(time + 1, 0.13);
    }
  };
  play(THEME, { voice: 'horn', lead: 0.74, octave: 0.3, shine: 1, harp: 0.8, strings: 1.1, bright: 0.48 });
  play(MIDDLE, { voice: 'flute', lead: 0.62, octave: 0.2, shine: 1, harp: 0.78, strings: 1.2, bright: 0.42 });
  play(THEME_END, { voice: 'horn', lead: 0.8, octave: 0.36, shine: 1, harp: 0.88, strings: 1.4, bright: 0.56 });

  // Schluss: Der Dreiklang steigt noch einmal auf, ein letzter Schlag, der Akkord klingt aus.
  const end = at;
  ['C4', 'E4', 'G4', 'C5', 'E5', 'G5', 'C6'].forEach((note, i) => band.celesta(note, end - 0.9 + i * 0.12, 0.3, { reverb: 0.7 }));
  band.strings(['C2', 'G2', 'C3', 'E3', 'G3', 'C4', 'E4'], end - 0.1, 2.4, { attack: 0.15, release: 2.6, bright: 0.52, level: 1.25 });
  ['C2', 'G2', 'C3', 'E3', 'G3', 'C4', 'E4', 'G4'].forEach((note, i) => band.harp(note, end + i * 0.03, 0.34, 4, { reverb: 0.5 }));
  band.horn('C4', end, 0.6, 1.8, { reverb: 0.6 });
  band.horn('G4', end, 0.5, 1.8, { reverb: 0.6 });
  burst(band, end, 0.75, ['G7', 'E7', 'C7', 'G6']);
  band.bell('C4', end, 0.26, { pan: -0.3 });

  return band.track.master();
}
