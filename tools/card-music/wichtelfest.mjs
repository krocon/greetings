import { Band } from './synth.mjs';

// „Gartenfest“, eigenes Stück für die Geburtstagskarte mit den Wichteln. B-Dur, Viervierteltakt.
//
// Fröhlich, leicht und warm wie ein Sommerabend im Garten: gezupfte Saiten hüpfen, eine Flöte
// spielt die Melodie. Weihnachtliche Glöckchen gibt es keine. Die Einleitung folgt dem Film:
// weiter Flug im Abendlicht (0 bis 3 s), verspielt hinab zu den Wichteln (3 bis 7,4 s), dann gehen
// Lichterkette und Kerzen nacheinander an (ab 7,4 s). Bei 9,6 Sekunden jubeln die Wichtel,
// der Gruß erscheint und das Thema beginnt. Ein Takt dauert 2,4 Sekunden.

const THEME_AT = 9.6;
const STEP = 0.3;

// Die Harfe zupft Bass und Nachschlag, null ist eine Pause.
const CHORDS = {
  Bb: { harp: ['Bb2', null, 'D4', 'F4', 'F3', null, 'D4', 'Bb3'], strings: [['F3', 'Bb3', 'D4']] },
  Eb: { harp: ['Eb3', null, 'G4', 'Bb4', 'Bb3', null, 'G4', 'Eb4'], strings: [['G3', 'Bb3', 'Eb4']] },
  Gm: { harp: ['G2', null, 'D4', 'G4', 'D3', null, 'Bb3', 'D4'], strings: [['G3', 'Bb3', 'D4']] },
  Cm7: { harp: ['C3', null, 'Eb4', 'G4', 'G3', null, 'Bb3', 'Eb4'], strings: [['G3', 'Bb3', 'Eb4']] },
  F7: { harp: ['F2', null, 'Eb4', 'A4', 'C3', null, 'A3', 'Eb4'], strings: [['F3', 'A3', 'Eb4']] },
  'Bb/D': { harp: ['D3', null, 'F4', 'Bb4', 'Bb3', null, 'D4', 'F4'], strings: [['F3', 'Bb3', 'D4']] },
  C7: { harp: ['C3', null, 'E4', 'Bb4', 'G3', null, 'Bb3', 'E4'], strings: [['G3', 'Bb3', 'E4']] },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln]. Das Motiv springt hinauf und läuft herunter.
const FIRST = {
  chords: ['Bb', 'Bb', 'Eb', 'Bb', 'Gm', 'Cm7', 'F7', 'Bb'],
  melody: [
    [['D5', 1], ['F5', 1], ['Bb5', 2], ['A5', 1], ['G5', 1], ['F5', 2]],
    [['G5', 1], ['F5', 1], ['D5', 2], ['F5', 4]],
    [['G5', 1], ['Bb5', 1], ['Eb6', 2], ['D6', 1], ['C6', 1], ['Bb5', 2]],
    [['C6', 1], ['Bb5', 1], ['G5', 2], ['F5', 4]],
    [['D5', 1], ['G5', 1], ['Bb5', 2], ['A5', 1], ['G5', 1], ['D5', 2]],
    [['Eb5', 1], ['G5', 1], ['C6', 2], ['Bb5', 1], ['G5', 1], ['Eb5', 2]],
    [['F5', 2], ['A5', 2], ['C6', 2], ['Eb6', 2]],
    [['D6', 2], ['C6', 1], ['Bb5', 5]],
  ],
};
const MIDDLE = {
  chords: ['Eb', 'Bb/D', 'Cm7', 'F7', 'Eb', 'Bb/D', 'C7', 'F7'],
  melody: [
    [['Bb5', 3], ['G5', 1], ['Eb5', 2], ['G5', 2]],
    [['F5', 3], ['D5', 1], ['Bb4', 2], ['D5', 2]],
    [['Eb5', 2], ['G5', 2], ['Bb5', 2], ['G5', 2]],
    [['A5', 4], ['C6', 4]],
    [['Bb5', 3], ['G5', 1], ['Eb5', 2], ['G5', 2]],
    [['F5', 3], ['D5', 1], ['Bb4', 2], ['D5', 2]],
    [['E5', 2], ['G5', 2], ['Bb5', 2], ['C6', 2]],
    [['A5', 2], ['C6', 2], ['Eb6', 4]],
  ],
};

export function wichtelfest(only) {
  const band = new Band(74, 606, only);
  const intro = (bar, eighth = 0) => (bar * 8 + eighth) * STEP;

  // Weiter Flug im goldenen Abendlicht
  band.strings(['Bb2', 'F3', 'C4', 'D4'], 0.1, 2.6, { attack: 1.6, release: 1.4, bright: 0.45, level: 1.2 });
  ['Bb2', 'F3', 'C4', 'D4'].forEach((note, i) => band.harp(note, 0.3 + i * 0.55, 0.3, 2.5));
  // Hinab zwischen die Blüten zu den Wichteln: Es beginnt zu hüpfen.
  ['Eb', 'F7'].forEach((name, bar) => {
    CHORDS[name].harp.forEach((note, i) => {
      if (note) band.harp(note, intro(bar + 1, i), i % 4 === 0 ? 0.44 : 0.32, 1.5 * STEP);
    });
    band.strings(CHORDS[name].strings[0], intro(bar + 1) - 0.2, 2.2, { attack: 0.5, release: 0.8, bright: 0.45, level: 0.8 });
  });
  [
    ['G5', 1, 0, 1], ['Bb5', 1, 1, 1], ['G5', 1, 4, 1], ['Bb5', 1, 5, 1], ['Eb6', 1, 6, 2],
    ['A5', 2, 0, 1], ['C6', 2, 1, 1], ['F5', 2, 4, 1], ['A5', 2, 5, 1], ['C6', 2, 6, 1], ['Eb6', 2, 7, 1],
  ].forEach(([note, bar, eighth, length]) => band.flute(note, intro(bar, eighth), 0.5, length * STEP * 0.8));
  // Lichterkette und Kerzen gehen nacheinander an: Ton für Ton nach oben, immer heller.
  band.strings(['F3', 'A3', 'C4', 'Eb4'], intro(3) - 0.1, 2.2, { attack: 1.6, release: 0.7, bright: 0.65, level: 1.3 });
  ['F2', 'F3', 'F2', 'F3', 'F2', 'F3', 'F2', 'F3'].forEach((note, i) => band.harp(note, intro(3, i), 0.3 + i * 0.03, 0.5));
  ['F5', 'A5', 'C6', 'Eb6', 'F6', 'A6'].forEach((note, i) => band.celesta(note, 7.4 + i * 0.3, 0.3 + i * 0.03, { reverb: 0.6 }));
  ['C6', 'D6', 'Eb6', 'F6', 'G6', 'A6'].forEach((note, i) => band.flute(note, 9.15 + i * 0.075, 0.4 + i * 0.03, 0.07));

  // Die Wichtel jubeln: Thema, Mittelteil und Wiederkehr mit je acht Takten
  let at = THEME_AT;
  const cheer = (time) => {
    ['Bb2', 'F3', 'Bb3', 'D4', 'F4', 'Bb4'].forEach((note, i) => band.harp(note, time + i * 0.03, 0.36, 2));
    ['Bb6', 'D7', 'F7'].forEach((note, i) => band.celesta(note, time + i * 0.07, 0.3, { reverb: 0.7 }));
  };
  cheer(at);
  at = band.bars(at, FIRST, CHORDS, { step: STEP, voice: 'flute', ring: 1.5, harp: 1.05, strings: 0.8, lead: 0.66 });
  at = band.bars(at, MIDDLE, CHORDS, { step: STEP, voice: 'flute', ring: 1.5, strings: 1.1, bright: 0.55, lead: 0.6 });
  cheer(at);
  at = band.bars(at, FIRST, CHORDS, { step: STEP, voice: 'flute', ring: 1.5, harp: 1.1, bright: 0.55, lead: 0.7, octave: 0.3 });

  // Schluss: ein letzter Hüpfer und ein Akkord, der im Garten verklingt.
  [['F5', 0], ['Bb5', 1], ['D6', 2]].forEach(([note, eighth]) => band.flute(note, at + eighth * STEP, 0.6, STEP * 0.8));
  ['F3', 'A3', 'Eb4'].forEach((note, i) => band.harp(note, at + i * STEP, 0.42, 0.5));
  at += 4 * STEP;
  cheer(at);
  band.flute('Bb5', at, 0.62, 1.6);
  band.strings(['Bb2', 'F3', 'Bb3', 'D4', 'F4'], at - 0.1, 2.4, { attack: 0.4, release: 3, bright: 0.45, level: 1.2 });

  return band.track.master();
}
