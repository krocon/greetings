import { Band, RATE, hz } from './synth.mjs';

// „Schafspelz“, eigenes Stück für die Osterkarte mit dem Hasen im Schafspelz. F-Dur, Sechsachteltakt.
//
// Eine hüpfende Hirtenweise für Flöte über gezupften Saiten, hell und windig wie ein Frühlingstag am Meer.
// Ein Takt dauert 1,2 Sekunden, die Einleitung erzählt den Film mit: weiter Blick über die Weide
// (0 bis 2,4 s), auf Zehenspitzen der Eierspur nach (2,4 bis 6 s), bei 6,6 s lugt der Hase hinter der
// Maske hervor, dann schleicht die Spannung hoch. Bei 8,6 und 9,0 s schnellen die Ohren hoch (zwei
// „Boing“), bei 9,6 Sekunden fällt die Maske, der Gruß erscheint und das Thema beginnt.
// Die Zeiten stehen auch in tools/card-film/schafspelz.py, beide Seiten nur gemeinsam ändern.

const THEME_AT = 9.6;
const STEP = 0.2;
const PEEK_AT = 6.6;
const EARS_AT = [8.6, 9.0];

/** Begleitung im Wiegeschritt: Bass auf die Eins und die Vier, gezupfter Akkord dahinter. */
const sway = (bass, other, chord) => ({ harp: [bass, null, chord, other, null, chord], strings: [chord] });
const CHORDS = {
  F: sway('F2', 'C3', ['A3', 'C4', 'F4']),
  Bb: sway('Bb2', 'F3', ['Bb3', 'D4', 'F4']),
  C7: sway('C3', 'G2', ['Bb3', 'C4', 'E4']),
  Dm: sway('D3', 'A2', ['A3', 'D4', 'F4']),
  Gm: sway('G2', 'D3', ['Bb3', 'D4', 'G4']),
  'F/C': sway('C3', 'C3', ['A3', 'C4', 'F4']),
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln]. Das Motiv hüpft den Dreiklang hinauf.
const TUNE = {
  chords: ['F', 'F', 'Bb', 'F', 'Dm', 'Gm', 'C7', 'F'],
  melody: [
    [['C5', 1], ['F5', 1], ['A5', 1], ['C6', 2], ['A5', 1]],
    [['Bb5', 1], ['A5', 1], ['G5', 1], ['F5', 3]],
    [['D5', 1], ['F5', 1], ['Bb5', 1], ['D6', 2], ['Bb5', 1]],
    [['C6', 1], ['A5', 1], ['F5', 1], ['C5', 3]],
    [['D5', 1], ['F5', 1], ['A5', 1], ['D6', 2], ['C6', 1]],
    [['Bb5', 1], ['G5', 1], ['D5', 1], ['G5', 2], ['Bb5', 1]],
    [['A5', 1], ['G5', 1], ['E5', 1], ['G5', 1], ['Bb5', 1], ['C6', 1]],
    [['A5', 2], ['F5', 1], ['F5', 3]],
  ],
};
const MEADOW = {
  chords: ['Bb', 'F', 'C7', 'F', 'Bb', 'F/C', 'C7', 'F'],
  melody: [
    [['F5', 2], ['Bb5', 1], ['D6', 2], ['Bb5', 1]],
    [['C6', 2], ['A5', 1], ['F5', 3]],
    [['E5', 1], ['G5', 1], ['Bb5', 1], ['C6', 1], ['Bb5', 1], ['G5', 1]],
    [['A5', 3], ['C6', 3]],
    [['D6', 2], ['Bb5', 1], ['F5', 2], ['Bb5', 1]],
    [['A5', 2], ['F5', 1], ['C5', 2], ['F5', 1]],
    [['G5', 1], ['A5', 1], ['Bb5', 1], ['C6', 1], ['D6', 1], ['E6', 1]],
    [['F6', 2], ['C6', 1], ['F5', 3]],
  ],
};

/** „Boing“: ein Ton, der hochschnellt und nachfedert wie eine Sprungfeder. */
function boing(freq, velocity) {
  const sound = new Float32Array(Math.ceil(0.55 * RATE));
  let phase = 0;
  for (let i = 0; i < sound.length; i++) {
    const time = i / RATE;
    const pitch = freq * (0.55 + 0.45 * (1 - Math.exp(-time / 0.025))) * (1 + 0.3 * Math.sin(2 * Math.PI * 9.5 * time) * Math.exp(-time / 0.2));
    phase += (2 * Math.PI * pitch) / RATE;
    const tone = Math.sin(phase) + 0.45 * Math.sin(2 * phase) + 0.2 * Math.sin(3 * phase);
    sound[i] = tone * Math.exp(-time / 0.17) * velocity * 0.3 * Math.min(1, i / 60);
  }
  return sound;
}

export function schafspelz(only) {
  const band = new Band(76, 4117, only);
  const bar = (number, eighth = 0) => (number * 6 + eighth) * STEP;
  /** Ein gezupfter Ton, kurz und trocken */
  const pizz = (note, at, velocity = 0.42) => band.harp(note, at, velocity, 0.28, { reverb: 0.3 });

  // Takt 0 und 1: weiter Blick über Weide, Meer und Leuchtturm. Die Flöte ruft wie eine Möwe.
  band.strings(['F3', 'C4', 'G4', 'A4'], 0.05, 2.2, { attack: 1.2, release: 1.2, bright: 0.5, level: 1.0 });
  ['F2', 'C3', 'F3', 'A3', 'C4', 'F4'].forEach((note, i) => band.harp(note, 0.1 + i * 0.2, 0.3, 2.4));
  [['C6', 0.7, 0.5], ['A5', 1.25, 0.25], ['C6', 1.5, 0.2], ['F6', 1.72, 0.5]].forEach(([note, at, hold]) => band.flute(note, at, 0.42, hold, { reverb: 0.6 }));

  // Takt 2 bis 4: auf Zehenspitzen der Eierspur nach. Jedes Ei am Weg blinkt kurz auf.
  const TRAIL = [['F3', 'A3'], ['C4', 'A3'], ['Bb3', 'D4'], ['F4', 'D4'], ['C4', 'E4'], ['G4', 'Bb4']];
  TRAIL.forEach(([low, high], i) => {
    const at = bar(2, i * 3);
    pizz(low, at, 0.44);
    pizz(high, at + 2 * STEP, 0.34);
    band.block(at + STEP, 0.26 + (i % 2) * 0.08, i % 2 === 1);
  });
  ['C6', 'F6', 'D6', 'G6', 'F6', 'A6', 'G6', 'C7'].forEach((note, i) => band.celesta(note, bar(2, 2) + i * 0.42, 0.22 + i * 0.012, { reverb: 0.65 }));
  [['A5', bar(2, 4), 1], ['C6', bar(2, 5), 2], ['Bb5', bar(3, 4), 1], ['D6', bar(3, 5), 2], ['C6', bar(4, 3), 1], ['E6', bar(4, 4), 1], ['G6', bar(4, 5), 1]]
    .forEach(([note, at, length]) => band.flute(note, at, 0.4, length * STEP * 0.8));

  // Takt 5: Bei 6,6 s lugt der Hase kurz hervor. Alles hält inne, nur zwei Töne blinzeln.
  pizz('F3', bar(5), 0.4);
  band.celesta('E6', PEEK_AT, 0.3, { reverb: 0.6 });
  band.celesta('G6', PEEK_AT + 0.12, 0.34, { reverb: 0.6 });
  band.flute('G5', PEEK_AT + 0.3, 0.34, 0.12);
  band.flute('Bb5', PEEK_AT + 0.42, 0.38, 0.2);
  // Takt 6: War da was? Die Saiten schleichen halbtonweise hinauf.
  ['C4', 'C#4', 'D4', 'D#4', 'E4', 'F4'].forEach((note, i) => pizz(note, bar(6, i), 0.3 + i * 0.03));
  band.strings(['C3', 'G3', 'Bb3', 'E4'], bar(6) - 0.1, 2.0, { attack: 1.4, release: 0.4, bright: 0.6, level: 1.1 });
  // Takt 7: erst das eine Ohr, dann das andere, dann ein Lauf hinauf zum Thema.
  pizz('C3', bar(7), 0.46);
  if (!only || only === 'boing') {
    band.track.add(boing(hz('C5'), 0.9), EARS_AT[0], { pan: -0.25, reverb: 0.22 });
    band.track.add(boing(hz('G5'), 1.0), EARS_AT[1], { pan: 0.25, reverb: 0.22 });
  }
  band.block(EARS_AT[0] + STEP, 0.3, false);
  band.block(EARS_AT[1] + STEP, 0.34, true);
  ['C5', 'E5', 'G5', 'Bb5', 'C6', 'E6'].forEach((note, i) => band.harp(note, 9.22 + i * 0.06, 0.32 + i * 0.03, 0.8));
  ['G5', 'A5', 'Bb5', 'C6', 'D6', 'E6'].forEach((note, i) => band.flute(note, 9.22 + i * 0.06, 0.4 + i * 0.03, 0.055));

  // Ab 9,6 s das Thema: Die Flöte hüpft, die Celesta glitzert mit, der Holzblock zwinkert am Zeilenende.
  let at = THEME_AT;
  const cheer = (time) => {
    ['F2', 'C3', 'F3', 'A3', 'C4', 'F4'].forEach((note, i) => band.harp(note, time + i * 0.025, 0.36, 2));
    ['F6', 'A6', 'C7'].forEach((note, i) => band.celesta(note, time + i * 0.07, 0.3, { reverb: 0.7 }));
  };
  const verse = (section, options) => {
    const from = at;
    at = band.bars(at, section, CHORDS, { step: STEP, voice: 'flute', ring: 1.4, ...options });
    for (let line = from + 4 * 6 * STEP; line <= at + 0.01; line += 4 * 6 * STEP) {
      band.block(line - 2 * STEP, 0.32, false);
      band.block(line - STEP, 0.38, true);
    }
  };
  band.thud(at, 0.28);
  cheer(at);
  verse(TUNE, { harp: 1.0, strings: 0.8, lead: 0.66, octave: 0.22 });
  verse(TUNE, { harp: 1.05, strings: 1.0, bright: 0.5, lead: 0.68, octave: 0.34 });
  verse(MEADOW, { harp: 0.9, strings: 1.3, bright: 0.52, lead: 0.62 });
  cheer(at);
  verse(TUNE, { harp: 1.05, strings: 1.0, bright: 0.52, lead: 0.68, octave: 0.3 });
  verse(MEADOW, { harp: 0.95, strings: 1.3, bright: 0.55, lead: 0.64, octave: 0.2 });
  cheer(at);
  verse(TUNE, { harp: 1.1, strings: 1.2, bright: 0.56, lead: 0.7, octave: 0.38 });

  // Schluss: noch ein Hüpfer hinauf, ein letztes Boing und der Akkord verklingt über dem Meer.
  [['C6', 0], ['F6', 1], ['A6', 2]].forEach(([note, eighth]) => band.flute(note, at + eighth * STEP, 0.56, STEP * 0.8));
  ['C3', 'E3', 'Bb3'].forEach((note, i) => pizz(note, at + i * STEP, 0.4));
  at += 3 * STEP;
  cheer(at);
  band.flute('F6', at, 0.56, 1.4);
  band.strings(['F2', 'C3', 'F3', 'A3', 'C4'], at - 0.1, 2.2, { attack: 0.35, release: 2.8, bright: 0.48, level: 1.2 });
  if (!only || only === 'boing') band.track.add(boing(hz('F5'), 0.7), at + 6 * STEP, { pan: 0.2, reverb: 0.3 });

  return band.track.master();
}
