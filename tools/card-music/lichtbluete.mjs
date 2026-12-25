import { Band } from './synth.mjs';

// „Lichtblüte“, eigenes Stück für die abstrakte Silvesterkarte. D-Dur, Viervierteltakt, ruhig.
//
// Der Anfang folgt dem Film (tools/card-film/lichtbluete.py):
// 0,2 bis 2,7 s  Der goldene Faden zieht seinen Bogen: Harfe und Celesta steigen mit ihm, erst zögernd, in der Mitte
//                rasch, am Ende wieder langsam (dieselbe Bewegungskurve wie der Kopf des Fadens).
// 2,7 bis 3,0 s  Der Lichtpunkt hält inne: Stille.
// 3,0 s          Die Blüte geht auf: ein einzelner, ferner Glockenschlag, Harfe und Streicher öffnen sich.
// 4,1 bis 6,0 s  Die Schirmchen lösen sich: vereinzelte hohe Töne der Celesta, immer leiser.
// ab 6,0 s       Die Bildmitte ist frei, der Klang ruht. Bei 9,6 Sekunden beginnt mit dem Gruß das Thema.
//
// short = true ergibt die Fassung für das 10-Sekunden-Video ohne Text: Sie endet statt mit dem Thema in einem ruhigen Schlussklang.

const THEME_AT = 9.6;
const STEP = 0.44; // eine Achtel
const DRAW = [5 / 30, 82 / 30]; // der Faden, wie DRAW im Film
const BLOOM = 91 / 30; // IGNITE im Film
const LIFT = 122 / 30;

const CHORDS = {
  D: { harp: ['D2', null, 'A2', null, 'D3', null, 'F#3', 'A3'], strings: [['F#3', 'A3', 'D4', 'E4']] },
  Bm7: { harp: ['B2', null, 'F#3', null, 'A3', null, 'D4', null], strings: [['F#3', 'A3', 'B3', 'D4']] },
  Gmaj7: { harp: ['G2', null, 'D3', null, 'G3', null, 'B3', 'D4'], strings: [['G3', 'B3', 'D4', 'F#4']] },
  'Asus-A': {
    harp: ['A2', null, 'E3', null, 'A3', null, 'C#4', null],
    strings: [['E3', 'A3', 'D4', 'E4'], ['E3', 'A3', 'C#4', 'E4']],
    split: 4,
  },
  'D/F#': { harp: ['F#2', null, 'D3', null, 'A3', null, 'D4', null], strings: [['F#3', 'A3', 'D4']] },
  G: { harp: ['G2', null, 'D3', null, 'G3', null, 'B3', null], strings: [['G3', 'B3', 'D4']] },
  Em7: { harp: ['E2', null, 'B2', null, 'E3', null, 'G3', null], strings: [['E3', 'G3', 'B3', 'D4']] },
  'Em7-A7': {
    harp: ['E2', null, 'B2', null, 'A2', null, 'G3', null],
    strings: [['E3', 'G3', 'B3', 'D4'], ['E3', 'G3', 'A3', 'C#4']],
    split: 4,
  },
  A: { harp: ['A2', null, 'E3', null, 'A3', null, 'C#4', null], strings: [['E3', 'A3', 'C#4', 'E4']] },
};

// Melodie: je Takt eine Liste aus [Ton, Länge in Achteln].
const THEME = {
  chords: ['D', 'Bm7', 'Gmaj7', 'Asus-A', 'D/F#', 'G', 'Em7-A7', 'D'],
  melody: [
    [['F#5', 3], ['E5', 1], ['A5', 4]],
    [['F#5', 2], ['D5', 2], ['B4', 4]],
    [['B4', 3], ['D5', 1], ['F#5', 4]],
    [['E5', 6], ['C#5', 2]],
    [['D5', 3], ['F#5', 1], ['A5', 4]],
    [['B5', 2], ['A5', 2], ['G5', 4]],
    [['G5', 2], ['F#5', 2], ['E5', 4]],
    [['D5', 8]],
  ],
};
const MIDDLE = {
  chords: ['G', 'D/F#', 'Em7', 'A'],
  melody: [
    [['D6', 4], ['B5', 4]],
    [['A5', 3], ['F#5', 1], ['D6', 4]],
    [['B5', 2], ['G5', 2], ['E6', 4]],
    [['C#6', 4], ['A5', 2], ['E5', 2]],
  ],
};
const RETURN = { chords: THEME.chords.slice(4), melody: THEME.melody.slice(4) };

/** Zeitpunkt, an dem der Kopf des Fadens den Anteil share seines Bogens geschafft hat (Umkehrung der Bewegungskurve). */
function threadTime(share) {
  let low = 0;
  let high = 1;
  for (let i = 0; i < 40; i++) {
    const u = (low + high) / 2;
    if (u * u * u * (u * (u * 6 - 15) + 10) < share) low = u;
    else high = u;
  }
  return DRAW[0] + (DRAW[1] - DRAW[0]) * low;
}

export function lichtbluete(only, short = false) {
  const band = new Band(short ? 10 : 78, 2027, only);

  // Stille Nacht vor Mitternacht: tiefe, leise Streicher. Sie verklingen, wenn der Lichtpunkt innehält.
  band.strings(['D2', 'A2', 'E3'], 0, 2.2, { attack: 1.4, release: 0.6, bright: 0.2, level: 0.9 });
  // Der Faden steigt: D-Dur ohne Halbtöne, vom eingestrichenen D bis hoch in die Celesta
  const rise = ['D4', 'E4', 'F#4', 'A4', 'B4', 'D5', 'E5', 'F#5', 'A5', 'B5', 'D6', 'E6', 'F#6', 'A6'];
  rise.forEach((note, i) => {
    const at = threadTime((i + 0.5) / rise.length);
    const velocity = 0.16 + 0.016 * i;
    if (i < 8) band.harp(note, at, velocity + 0.08, 1.4, { reverb: 0.55 });
    if (i > 4) band.celesta(note, at, velocity, { reverb: 0.8 });
  });

  // Mitternacht: ein ferner Glockenschlag, die Blüte öffnet sich
  band.bell('D5', BLOOM, 0.16);
  ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'E4', 'F#4', 'A4', 'D5'].forEach((note, i) =>
    band.harp(note, BLOOM + i * 0.04, 0.3 + 0.012 * i, 3, { reverb: 0.55 }),
  );
  band.piano('D2', BLOOM, 0.3, { reverb: 0.6 });
  band.strings(['D3', 'A3', 'D4', 'F#4', 'A4', 'E5'], BLOOM - 0.1, 2.3, { attack: 0.45, release: 2.2, bright: 0.62, level: 1.2 });
  ['A5', 'D6', 'F#6', 'A6', 'E7', 'D7'].forEach((note, i) => band.celesta(note, BLOOM + 0.12 + i * 0.13, 0.3 - 0.02 * i, { reverb: 0.8 }));

  // Die Schirmchen lösen sich und treiben davon: einzelne hohe Töne, immer leiser
  ['F#6', 'D6', 'A6', 'E6', 'B5', 'F#6', 'A5', 'D6', 'E5'].forEach((note, i) =>
    band.celesta(note, LIFT + i * 0.21, 0.26 - 0.016 * i, { reverb: 0.88 }),
  );

  if (short) {
    // Schlussklang für das Video ohne Text: Der Rahmen steht, der Klang ruht auf D
    band.strings(['G2', 'D3', 'B3', 'D4', 'F#4'], 5.5, 1.5, { attack: 1.1, release: 1.4, bright: 0.36, level: 1 });
    band.harp('G2', 6.0, 0.3, 3, { reverb: 0.5 });
    band.strings(['D2', 'A2', 'D3', 'F#3', 'A3', 'E4'], 7.2, 1.6, { attack: 0.9, release: 1.6, bright: 0.34, level: 1.1 });
    [['D3', 7.5], ['A3', 7.82], ['F#4', 8.14], ['D5', 8.5]].forEach(([note, at], i) => band.harp(note, at, 0.3 - 0.03 * i, 2.5, { reverb: 0.6 }));
    band.celesta('A6', 8.9, 0.16, { reverb: 0.9 });
    return band.track.master();
  }

  // Die Mitte ist frei: Der Klang ruht und öffnet sich über der Dominante zum Thema
  band.strings(['G2', 'D3', 'B3', 'D4', 'F#4'], 5.5, 1.9, { attack: 1.1, release: 1.4, bright: 0.36, level: 1 });
  band.strings(['A2', 'E3', 'A3', 'D4', 'E4'], 7.5, 1.9, { attack: 0.9, release: 1.2, bright: 0.42, level: 1.05 });
  [['G2', 6.0, 0.3], ['B3', 6.9, 0.22], ['A2', 7.6, 0.3], ['E4', 8.5, 0.22], ['C#4', 9.05, 0.24]].forEach(([note, at, velocity]) =>
    band.harp(note, at, velocity, 2.2, { reverb: 0.5 }),
  );

  // Thema, Mittelteil und Wiederkehr der zweiten Hälfte: Das Klavier singt, die Celesta legt einen Schimmer darüber
  let at = THEME_AT;
  band.harp('D2', at, 0.42, 5);
  band.bell('D5', at, 0.07);
  at = band.bars(at, THEME, CHORDS, { step: STEP, voice: 'piano', harp: 0.85, strings: 1.4, bright: 0.4, lead: 0.56, octave: 0.22 });
  at = band.bars(at, MIDDLE, CHORDS, { step: STEP, voice: 'piano', strings: 1.7, bright: 0.55, lead: 0.6, octave: 0.3 });
  at = band.bars(at, RETURN, CHORDS, { step: STEP, voice: 'piano', strings: 1.6, bright: 0.48, lead: 0.58, octave: 0.36 });

  // Ausklang: Der Faden steigt noch einmal auf, ganz leise, und der Schlussklang atmet aus
  band.strings(['D2', 'A2', 'D3', 'F#3', 'A3', 'E4'], at - 0.2, 4.5, { attack: 1, release: 3.6, bright: 0.38, level: 1.4 });
  ['D3', 'A3', 'D4', 'F#4', 'A4', 'D5'].forEach((note, i) => band.harp(note, at + i * 0.09, 0.34, 6, { reverb: 0.5 }));
  ['F#5', 'A5', 'D6', 'E6', 'A6'].forEach((note, i) => band.celesta(note, at + 1.0 + i * 0.34, 0.22 - 0.02 * i, { reverb: 0.88 }));
  band.bell('D5', at + 3.2, 0.08);

  return band.track.master();
}
