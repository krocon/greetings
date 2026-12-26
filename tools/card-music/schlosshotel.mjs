import { Band } from './synth.mjs';

// „An der schönen blauen Donau“ (Op. 314, Walzer Nr. 1 in D-Dur) von Johann Strauss (Sohn, 1867, gemeinfrei),
// eigener kammermusikalischer und orchestraler Satz für die Silvesterkarte „Schlosshotel“.
// Melodie und Harmonien des ersten Walzers sowie das schwebende Dreiklangsmotiv der Einleitung stammen von
// Johann Strauss; Instrumentierung, Einleitung, Begleitung, Gegenstimmen und Schluss sind für diese Karte neu
// gesetzt. Es wird keine Aufnahme verwendet.
//
// Tempo: 180 Viertel je Minute (60 Takte je Minute, ein Dreivierteltakt dauert exakt 1,00 s). Vier Takte füllen
// exakt die 4,0-Sekunden-Filmschleife (120 Bilder), sodass jede viertaktige Phrase genau mit der wiederkehrenden
// goldenen Silvesterbombe zusammenfällt.
//
// Zeitplan (synchron zu tools/card-film/schlosshotel.py, beide Seiten nur gemeinsam ändern):
// - 0,00 – 3,60 s: langsamer, weiter Flug um das verschneite Schloss; schwebende Streicher, Harfe und fernes
//   Hornmotiv der Donau-Einleitung, leise ferne Bomben über dem Park (0,53 / 1,33 / 2,20 / 3,07 s).
// - 3,60 – 5,13 s: Portaltüren schwingen auf (Harfen-Aufschwung in D-Dur), Gleiten in die Vorhalle (5,13 s).
// - 6,07 – 7,47 s: Blick durch das große Bogenfenster auf das beginnende Feuerwerk (6,20 / 6,50 / 6,80 / 7,07 / 7,33 s).
// - 7,47 – 9,47 s: 90°-Schwenk zum Kamin, das Paar nimmt sich in den Arm; Streicher und tiefes Cello schwellen
//   auf der Dominante A7 an, bei 9,27 s setzt der berühmte Auftakt (D4) ein.
// - 9,60 s: Mitternacht, goldene Bombe, Gruß und Walzer Nr. 1 in D-Dur, begleitet von zwölf fernen Glockenschlägen.

const THEME_AT = 9.6;
const BAR = 1.0; // ein Dreivierteltakt = 1,00 s (4 Takte = 4,00 s Filmschleife)
const BEAT = BAR / 3; // eine Viertel = 1/3 s

/** Wiener Walzer-Schwung: Zählzeit 2 zieht um einen Hauch vor, Zählzeit 3 schwebt leicht aus. */
const beatAt = (barStart, beat) => {
  const lilt = beat === 1 ? -0.012 : beat === 2 ? 0.006 : 0;
  return barStart + beat * BEAT + lilt;
};

/** Harmonietafel des Walzers Nr. 1 in D-Dur: Bass auf 1, Walzerakkorde auf 2 und 3, warme Streicherlage. */
const CHORDS = {
  D: { bass: 'D2', alt: 'A1', chord: ['F#3', 'A3', 'D4'], high: ['A3', 'D4', 'F#4'], strings: ['D3', 'F#3', 'A3'] },
  'D/A': { bass: 'A1', alt: 'D2', chord: ['F#3', 'A3', 'D4'], high: ['A3', 'D4', 'F#4'], strings: ['A2', 'D3', 'F#3', 'A3'] },
  A7: { bass: 'A1', alt: 'E2', chord: ['G3', 'A3', 'C#4'], high: ['G3', 'C#4', 'E4'], strings: ['A2', 'E3', 'G3', 'C#4'] },
  D7: { bass: 'D2', alt: 'A1', chord: ['F#3', 'C4', 'D4'], high: ['A3', 'C4', 'F#4'], strings: ['D3', 'F#3', 'A3', 'C4'] },
  G: { bass: 'G1', alt: 'D2', chord: ['G3', 'B3', 'D4'], high: ['B3', 'D4', 'G4'], strings: ['G2', 'B2', 'D3', 'G3'] },
  Em: { bass: 'E2', alt: 'B1', chord: ['G3', 'B3', 'E4'], high: ['B3', 'E4', 'G4'], strings: ['E3', 'G3', 'B3'] },
};

/**
 * Walzer Nr. 1A (32 Takte, D-Dur).
 * Jeder Takt nennt Akkord, Melodienoten [Ton, Schlag, Dauer in Schlägen, Ausdruck], optionales hohes Echo
 * auf Zählzeit 2 und 3 (die berühmten Antwort-Terzen/Sexten) sowie eine optionale Gegenstimme im Mittelregister.
 */
const WALTZ_1A = [
  // Phrase 1 (Takte 1–4, D): D4-F#4-A4 | A4 [F#5,A5] [F#5,A5] | — [D5,F#5] [D5,F#5] | — — D4
  { ch: 'D', mel: [['D4', 0, 1, 0.92], ['F#4', 1, 1, 0.98], ['A4', 2, 1.05, 1.04]] },
  { ch: 'D', mel: [['A4', 0, 1.4, 1.02]], echo: ['F#5', 'A5'] },
  { ch: 'D', echo: ['D5', 'F#5'] },
  { ch: 'D', mel: [['D4', 2, 0.95, 0.86]] },

  // Phrase 2 (Takte 5–8, D -> A7): D4-F#4-A4 | A4 [G5,A5] [G5,A5] | — [C#5,G5] [C#5,G5] | — — C#4
  { ch: 'D', mel: [['D4', 0, 1, 0.94], ['F#4', 1, 1, 1.0], ['A4', 2, 1.05, 1.06]] },
  { ch: 'A7', mel: [['A4', 0, 1.4, 1.04]], echo: ['G5', 'A5'] },
  { ch: 'A7', echo: ['C#5', 'G5'] },
  { ch: 'A7', mel: [['C#4', 2, 0.95, 0.86]] },

  // Phrase 3 (Takte 9–12, A7): C#4-E4-B4 | B4 [G5,B5] [G5,B5] | — [E5,G5] [E5,G5] | — — C#4
  { ch: 'A7', mel: [['C#4', 0, 1, 0.92], ['E4', 1, 1, 0.98], ['B4', 2, 1.05, 1.05]] },
  { ch: 'A7', mel: [['B4', 0, 1.4, 1.04]], echo: ['G5', 'B5'] },
  { ch: 'A7', echo: ['E5', 'G5'] },
  { ch: 'A7', mel: [['C#4', 2, 0.95, 0.86]] },

  // Phrase 4 (Takte 13–16, A7 -> D): C#4-E4-B4 | A4 [F#5,A5] [F#5,A5] | — [D5,F#5] [D5,F#5] | — — D4
  { ch: 'A7', mel: [['C#4', 0, 1, 0.94], ['E4', 1, 1, 1.0], ['B4', 2, 1.05, 1.06]] },
  { ch: 'D', mel: [['A4', 0, 1.4, 1.02]], echo: ['F#5', 'A5'] },
  { ch: 'D', echo: ['D5', 'F#5'] },
  { ch: 'D', mel: [['D4', 2, 0.95, 0.9]] },

  // Phrase 5 (Takte 17–20, D -> D7): D4-F#4-A4 | D5 [A5,D6] [A5,D6] | — [F#5,A5] [F#5,A5] | — — D4
  { ch: 'D', mel: [['D4', 0, 1, 0.98], ['F#4', 1, 1, 1.04], ['A4', 2, 1.05, 1.1]] },
  { ch: 'D', mel: [['D5', 0, 1.5, 1.12]], echo: ['A5', 'D6'] },
  { ch: 'D', echo: ['F#5', 'A5'] },
  { ch: 'D7', mel: [['D4', 2, 0.95, 0.94]] },

  // Phrase 6 (Takte 21–24, D7 -> G): D4-F#4-A4 | D5 [B5,D6] [B5,D6] | — [G5,B5] [G5,B5] | — — E4
  { ch: 'D7', mel: [['D4', 0, 1, 1.0], ['F#4', 1, 1, 1.06], ['A4', 2, 1.05, 1.12]] },
  { ch: 'G', mel: [['D5', 0, 1.5, 1.14]], echo: ['B5', 'D6'] },
  { ch: 'G', echo: ['G5', 'B5'] },
  { ch: 'G', mel: [['E4', 2, 0.95, 0.96]] },

  // Phrase 7 & 8 (Takte 25–32, Em -> D/A -> A7 -> D): großer romantischer Bogen und elegante Auflösung
  { ch: 'Em', mel: [['E4', 0, 1, 1.02], ['G4', 1, 1, 1.08], ['B4', 2, 1.05, 1.14]] },
  { ch: 'Em', mel: [['B4', 0, 2.85, 1.12]] },
  { ch: 'D/A', mel: [['G#4', 0, 0.95, 0.96], ['A4', 1, 0.95, 1.06], ['F#5', 2, 1.1, 1.18]] },
  { ch: 'D/A', mel: [['F#5', 0, 1.9, 1.16], ['D5', 2, 1.0, 1.04]] },
  { ch: 'A7', mel: [['F#4', 0, 0.95, 0.96], ['E4', 1, 1.0, 0.92], ['G4', 2, 1.0, 0.96]] },
  { ch: 'A7', mel: [['B4', 0, 1.9, 1.04], ['A4', 2, 1.0, 0.98]] },
  { ch: 'D', mel: [['D4', 0, 2.9, 1.02]], echo: ['F#5', 'A5'] },
  { ch: 'D', mel: [['D4', 0, 1.1, 0.86]], pickup: ['D4', 2, 0.95, 0.92] },
];

/** Eine Silvesterbombe platzt: weicher tiefer Schlag, darüber feine funkelnde Glitzertöne. */
function burst(band, at, level, notes) {
  band.thud(at, 0.58 * level);
  notes.forEach((note, i) => band.celesta(note, at + 0.02 + i * 0.042, (0.26 - i * 0.028) * (0.55 + 0.45 * level), { reverb: 0.78 }));
  band.bells(at + 0.055, 0.1 * level, { pan: 0.22, reverb: 0.72 });
}

/** Oktaviert einen Notennamen um octaves Oktaven. */
const shiftOct = (note, octaves) => note.slice(0, -1) + (Number(note.at(-1)) + octaves);

export function schlosshotel(only) {
  const band = new Band(76, 1867, only);

  // ---------------------------------------------------------------- 0,0 bis 3,6 s: weiter, ruhiger Flug um das Schloss
  // Inspiriert von der berühmten schwebenden Donau-Einleitung: warme A-Dur/D-Dur-Streicher, Harfen-Arpeggien und
  // das getragene Hornmotiv über dem verschneiten Park.
  band.strings(['A2', 'E3', 'A3', 'C#4'], 0.0, 3.7, { attack: 1.4, release: 1.3, bright: 0.22, level: 0.85 });
  band.strings(['D3', 'F#3', 'A3'], 1.4, 2.5, { attack: 1.4, release: 1.1, bright: 0.28, level: 0.65 });
  ['A2', 'E3', 'A3', 'D4', 'F#4', 'A4', 'F#4', 'D4', 'A3'].forEach((note, i) =>
    band.harp(note, 0.15 + i * 0.36, 0.24 + 0.015 * (i % 3), 2.4, { reverb: 0.55 }),
  );
  [
    ['A3', 0.45, 0.45, 0.36],
    ['D4', 0.92, 0.48, 0.42],
    ['F#4', 1.42, 0.52, 0.46],
    ['A4', 1.96, 1.35, 0.5],
  ].forEach(([note, at, hold, vel]) => band.horn(note, at, vel, hold, { reverb: 0.72 }));
  // Ferne Bomben der Nachbarn über dem Taunus
  [
    [16, 'F#7'],
    [40, 'D7'],
    [66, 'A6'],
    [92, 'E7'],
  ].forEach(([frame, note], i) => {
    band.thud(frame / 30, 0.13 + 0.02 * i);
    band.celesta(note, frame / 30 + 0.03, 0.11, { reverb: 0.82 });
  });

  // ---------------------------------------------------------------- 3,6 bis 5,9 s: Portal öffnet sich, Flug in die Vorhalle
  band.strings(['D3', 'F#3', 'A3', 'D4'], 3.55, 2.35, { attack: 0.85, release: 0.9, bright: 0.34, level: 0.92 });
  ['D3', 'F#3', 'A3', 'D4', 'F#4', 'A4', 'D5', 'F#5', 'A5'].forEach((note, i) =>
    band.harp(note, 3.6 + i * 0.145, 0.26 + i * 0.018, 1.9, { reverb: 0.52 }),
  );
  // Warmes Klavier- und Flötenmotiv beim Eintritt in die Halle (5,13 s)
  [
    ['D4', 5.13, 0.34],
    ['F#4', 5.36, 0.38],
    ['A4', 5.6, 0.42],
  ].forEach(([note, at, vel]) => band.piano(note, at, vel, { reverb: 0.52 }));
  band.flute('A5', 5.55, 0.32, 0.65, { reverb: 0.55 });

  // ---------------------------------------------------------------- 6,0 bis 7,5 s: Blick durch das Bogenfenster auf das Feuerwerk
  band.strings(['G2', 'B2', 'D3', 'G3', 'B3'], 5.95, 1.65, { attack: 0.55, release: 0.8, bright: 0.36, level: 0.95 });
  ['G2', 'D3', 'G3', 'B3', 'D4', 'G4'].forEach((note, i) => band.harp(note, 6.05 + i * 0.18, 0.28, 1.8, { reverb: 0.48 }));
  band.piano('D5', 6.1, 0.38, { reverb: 0.5 });
  band.piano('B4', 6.85, 0.34, { reverb: 0.5 });
  [
    [186, ['D7', 'A6', 'F#6']],
    [195, ['G7', 'D7']],
    [204, ['E7', 'B6', 'G6']],
    [212, ['A7', 'E7']],
    [220, ['F#7', 'D7', 'A6']],
  ].forEach(([frame, notes], i) => burst(band, frame / 30, 0.32 + 0.04 * i, notes));

  // ---------------------------------------------------------------- 7,5 bis 9,5 s: 90°-Drehung zum Kamin, Umarmung
  // Warmer Dominantschwellklang (A7) mit tiefem, sonorem Cello im echten Baritonregister und Harfenglissando
  band.strings(['A2', 'E3', 'G3', 'C#4', 'E4'], 7.45, 2.05, { attack: 1.4, release: 0.45, bright: 0.46, level: 1.2 });
  [
    ['E3', 7.55, 0.48, 0.46],
    ['F#3', 8.0, 0.48, 0.5],
    ['G3', 8.45, 0.48, 0.54],
    ['A3', 8.9, 0.52, 0.58],
  ].forEach(([note, at, hold, vel]) => band.cello(note, at, vel, hold, { reverb: 0.46 }));
  [7.65, 8.2, 8.75].forEach((at, i) => burst(band, at, 0.22 + 0.03 * i, i % 2 ? ['A6', 'F#6'] : ['G6', 'E6']));
  ['A3', 'C#4', 'E4', 'G4', 'A4', 'C#5', 'E5', 'G5', 'A5'].forEach((note, i) =>
    band.harp(note, 8.88 + i * 0.045, 0.24 + i * 0.018, 1.3, { reverb: 0.5 }),
  );

  // Berühmter Auftakt (Zählzeit 3 vor Takt 1) bei 9,27 s -> leitet direkt in Mitternacht bei 9,60 s
  band.horn('D4', THEME_AT - BEAT, 0.5, BEAT * 0.92, { reverb: 0.5 });
  band.piano('D4', THEME_AT - BEAT, 0.46, { hold: BEAT * 1.1, reverb: 0.48 });

  // ---------------------------------------------------------------- 9,60 s: Mitternacht, goldene Bombe, Donauwalzer Nr. 1
  burst(band, THEME_AT, 0.85, ['D7', 'A6', 'F#6', 'D6']);

  let barStart = THEME_AT;
  let globalBar = 0;

  /**
   * Spielt einen vollständigen 32-taktigen Durchgang von Walzer Nr. 1A.
   * grand = false: kammermusikalischer erster Durchgang (Klavier + Horn + Harfe + warme Streicher + Celesta-Echos).
   * grand = true: festlicher zweiter Durchgang mit Flöten-Oktavierung, tiefer Cello-Wärme und reicherem Orchester.
   */
  const playWaltz = (grand, withPickupAtEnd) => {
    WALTZ_1A.forEach((bar, idx) => {
      const harmony = CHORDS[bar.ch];
      const phrasePos = idx % 4;
      const swell = 0.92 + 0.14 * Math.sin((Math.PI * (idx % 16)) / 15);

      // 1. Mitternachtsglocke: zwölf ferne, harmonische Schläge (D4), je alle zwei Takte im ersten Durchgang
      if (globalBar % 2 === 0 && globalBar / 2 < 12) {
        const stroke = globalBar / 2;
        band.bell('D4', barStart, 0.2 - stroke * 0.006, { pan: -0.35, reverb: 0.88 });
      }
      // 2. Alle 4 Takte (4,0 s) platzt im Film wieder die goldene Silvesterbombe hinter dem Fenster
      if (globalBar > 0 && globalBar % 4 === 0) {
        burst(band, barStart, 0.2, ['D7', 'A6', 'F#6']);
      }

      // 3. Walzer-Fundament: Bass auf 1 (wechselnd Grundton/Quinte in geraden Takten), federnde Akkorde auf 2 & 3
      const bassNote = phrasePos % 2 === 0 ? harmony.bass : harmony.alt;
      band.bass(bassNote, beatAt(barStart, 0), (grand ? 0.54 : 0.46) * swell, BEAT * 1.65);
      band.piano(bassNote, beatAt(barStart, 0), (grand ? 0.42 : 0.36) * swell, { hold: BEAT * 1.4, reverb: 0.42 });
      band.harp(bassNote, beatAt(barStart, 0), (grand ? 0.44 : 0.38) * swell, BEAT * 2.2, { reverb: 0.42 });

      // Zählzeit 2 und 3: leichter, schwebender Wiener Walzer-Pulsschlag in Harfe und Klavier
      for (const b of [1, 2]) {
        const chordNotes = b === 1 ? harmony.chord : harmony.high;
        const vel = (b === 1 ? 0.28 : 0.23) * (grand ? 1.12 : 1.0) * swell;
        chordNotes.forEach((n, j) => {
          band.harp(n, beatAt(barStart, b) + j * 0.008, vel * 0.95, BEAT * 0.85, { reverb: 0.4 });
          band.piano(n, beatAt(barStart, b) + j * 0.004, vel * 0.72, { hold: BEAT * 0.45, reverb: 0.44 });
        });
      }

      // 4. Warme Streicherfläche je Takt (oder zwei Takte bei gleichem Akkord)
      const prevSame = idx > 0 && WALTZ_1A[idx - 1].ch === bar.ch;
      if (!prevSame || phrasePos === 0) {
        let span = 1;
        while (idx + span < WALTZ_1A.length && WALTZ_1A[idx + span].ch === bar.ch && (idx + span) % 4 !== 0) span++;
        band.strings(harmony.strings, barStart - 0.06, span * BAR * 0.94, {
          attack: 0.32,
          release: 0.65,
          bright: grand ? 0.42 : 0.32,
          level: (grand ? 1.05 : 0.82) * swell,
        });
      }

      // 5. Singende Hauptmelodie
      if (bar.mel) {
        for (const [note, beat, dur, expr] of bar.mel) {
          const t = beatAt(barStart, beat);
          const sec = dur * BEAT;
          const v = (grand ? 0.56 : 0.5) * expr * swell;
          // Konzertflügel trägt die klare, edle Artikulation; warmes Horn singt den Grundton mit
          band.piano(note, t, v * 0.95, { hold: sec * 1.15, reverb: 0.46 });
          band.horn(note, t, v * (grand ? 0.72 : 0.76), sec * 0.92, { reverb: 0.48 });
          // Im zweiten Durchgang schwebt die Flöte eine Oktave höher über den tragenden Tönen, warmes Cello im Bass
          if (grand) {
            band.flute(shiftOct(note, 1), t, v * 0.62, sec * 0.9, { reverb: 0.48 });
            if (beat === 0 && dur >= 1.2) {
              band.cello(shiftOct(note, -1), t, v * 0.55, sec * 0.95, { reverb: 0.44 });
            }
          } else if (idx >= 24) {
            // Bereits im romantischen Schlussbogen des ersten Durchgangs leuchtet die Flöte sanft mit
            band.flute(shiftOct(note, 1), t, v * 0.44, sec * 0.9, { reverb: 0.5 });
          }
        }
      }

      // 6. Die berühmten glitzernden Wiener Antwort-Echos auf Zählzeit 2 & 3 (Klavier + Celesta + Flöte)
      if (bar.echo) {
        for (const b of [1, 2]) {
          const t = beatAt(barStart, b);
          const v = (b === 1 ? 0.46 : 0.38) * (grand ? 1.1 : 1.0) * swell;
          bar.echo.forEach((n, j) => {
            band.piano(n, t + j * 0.006, v * 0.88, { hold: BEAT * 0.62, reverb: 0.5 });
            band.celesta(n, t + j * 0.008, v * (grand ? 0.65 : 0.56), { reverb: 0.65 });
          });
          if (grand) {
            band.flute(bar.echo[1], t, v * 0.48, BEAT * 0.58, { reverb: 0.5 });
          }
        }
      }

      // 7. Übergangs-Auftakt am Ende von Takt 32 zum zweiten Durchgang
      if (withPickupAtEnd && bar.pickup) {
        const [note, beat, dur, expr] = bar.pickup;
        const t = beatAt(barStart, beat);
        band.horn(note, t, 0.52 * expr, dur * BEAT * 0.92, { reverb: 0.5 });
        band.piano(note, t, 0.5 * expr, { hold: dur * BEAT * 1.1, reverb: 0.48 });
        band.flute(shiftOct(note, 1), t, 0.38 * expr, dur * BEAT * 0.9, { reverb: 0.5 });
      }

      barStart += BAR;
      globalBar += 1;
    });
  };

  playWaltz(false, true);
  playWaltz(true, false);

  // ---------------------------------------------------------------- Festlicher, warmer Ausklang in D-Dur
  const end = barStart;
  band.strings(['D2', 'A2', 'D3', 'F#3', 'A3', 'D4'], end - 0.1, 1.6, { attack: 0.2, release: 0.85, bright: 0.46, level: 1.18 });
  band.horn('D4', end, 0.46, 1.6, { reverb: 0.55 });
  band.flute('F#5', end, 0.36, 1.7, { reverb: 0.55 });
  band.cello('D3', end, 0.48, 1.6, { reverb: 0.5 });
  ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'F#4', 'A4', 'D5', 'F#5'].forEach((note, i) =>
    band.harp(note, end + i * 0.036, 0.32, 2.0, { reverb: 0.5 }),
  );
  ['D6', 'F#6', 'A6', 'D7'].forEach((note, i) =>
    band.celesta(note, end + 0.32 + i * 0.12, 0.28 - i * 0.03, { reverb: 0.72 }),
  );
  burst(band, end, 0.45, ['D7', 'A6', 'F#6', 'D6']);

  return band.track.master();
}
