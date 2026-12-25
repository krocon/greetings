import { Band, RATE } from './synth.mjs';

// „Tastentanz“, eigenes kleines Swing-Stück für die Schreibmaschinen-Karte. Es-Dur, 120 Schläge
// pro Minute, die Achtel swingen im Verhältnis 2:1.
//
// Die Schreibmaschine ist das Schlagzeug. In der Einleitung fällt jeder Anschlag auf die Zeit,
// zu der im Film eine Taste schlägt, dann folgen Glocke (8,0 s), Zeilenschalter, Papiervorschub
// und Wagenrücklauf. Darunter gehen Kontrabass und Besen. Der Gruß erscheint bei 9,6 Sekunden:
// Das Vibrafon setzt mit einem Auftakt bei 9,5 ein, das Thema beginnt auf der Eins bei 10,0.
// Ein Takt dauert 2 Sekunden, zwei Takte passen in die Filmschleife.

const BEAT = 0.5;
const SWING = 2 / 3;
const THEME_AT = 10;

/** Anschläge der Einleitung in Sekunden, wie im Film. Die letzten beiden sind betont. */
const KEYS = [1, 1.5, 1.833, 2, 2.5, 3, 3.5, 3.833, 4, 4.5, 5, 5.333, 5.5, 5.833, 6, 6.333, 6.5, 7, 7.5];

// Akkorde: Klavier (kurz angeschlagen) und Bass. two sind zwei Basstöne je Takt, four ein laufender Bass.
const CHORDS = {
  Eb6: { piano: ['G3', 'Bb3', 'C4', 'Eb4'], two: ['Eb2', 'Bb1'], four: ['Eb2', 'G2', 'Bb2', 'G2'] },
  Cm7: { piano: ['G3', 'Bb3', 'C4', 'Eb4'], two: ['C2', 'G2'], four: ['C2', 'Eb2', 'G2', 'Eb2'] },
  Fm7: { piano: ['Ab3', 'C4', 'Eb4'], two: ['F2', 'C2'], four: ['F2', 'Ab2', 'C3', 'Ab2'] },
  Bb7: { piano: ['Ab3', 'D4', 'F4'], two: ['Bb1', 'F2'], four: ['Bb1', 'D2', 'F2', 'D2'] },
  'Fm7-Bb7': { piano: ['Ab3', 'C4', 'Eb4'], two: ['F2', 'Bb1'], four: ['F2', 'Ab2', 'Bb1', 'D2'] },
  Ab6: { piano: ['Ab3', 'C4', 'Eb4', 'F4'], four: ['Ab1', 'C2', 'Eb2', 'F2'] },
  'Ab6*': { piano: ['Ab3', 'C4', 'Eb4', 'F4'], four: ['Ab2', 'F2', 'Eb2', 'C2'] },
  'Eb6*': { piano: ['G3', 'Bb3', 'C4', 'Eb4'], four: ['Bb2', 'G2', 'F2', 'Eb2'] },
  F7: { piano: ['A3', 'Eb4', 'F4'], four: ['F2', 'A2', 'C3', 'Eb3'] },
  'F7*': { piano: ['A3', 'Eb4', 'F4'], four: ['C3', 'A2', 'G2', 'F2'] },
  'Bb7*': { piano: ['Ab3', 'D4', 'F4'], four: ['Bb2', 'Ab2', 'F2', 'D2'] },
};

// Melodie des Vibrafons: je Takt eine Liste aus [Ton, Schlag, Länge in Schlägen].
// Schlag 0 ist die Eins, x + SWING das geswingte zweite Achtel.
const RIFF = [
  [['Eb5', 0, 1], ['G5', 1, SWING], ['F5', 1 + SWING, 1 / 3], ['Eb5', 2, SWING], ['C5', 2 + SWING, 1.3]],
  [['C5', SWING, 1 / 3], ['Eb5', 1, SWING], ['F5', 1 + SWING, 1 / 3], ['G5', 2, 2]],
];
const PICKUP = [['Bb4', 3, SWING], ['C5', 3 + SWING, 1 / 3]];
const FIRST = {
  chords: ['Eb6', 'Cm7', 'Fm7', 'Bb7', 'Eb6', 'Cm7', 'Fm7-Bb7', 'Eb6'],
  melody: [
    ...RIFF,
    [['F5', 0, 1], ['Ab5', 1, SWING], ['G5', 1 + SWING, 1 / 3], ['F5', 2, SWING], ['C5', 2 + SWING, 1.3]],
    [['D5', SWING, 1 / 3], ['F5', 1, SWING], ['G5', 1 + SWING, 1 / 3], ['Ab5', 2, 1], ['F5', 3, 1]],
    ...RIFF,
    [['Ab5', 0, SWING], ['G5', SWING, 1 / 3], ['F5', 1, 1], ['D5', 2, SWING], ['F5', 2 + SWING, 1 / 3], ['D5', 3, SWING], ['Bb4', 3 + SWING, 1 / 3]],
    [['Eb5', 0, 2.5]],
  ],
};
const BRIDGE = {
  chords: ['Ab6', 'Ab6*', 'Eb6', 'Eb6*', 'F7', 'F7*', 'Bb7', 'Bb7*'],
  melody: [
    [['C6', 0, 1 + SWING], ['Ab5', 1 + SWING, 1 / 3], ['F5', 2, SWING], ['Ab5', 2 + SWING, 1.3]],
    [['F5', SWING, 1 / 3], ['Ab5', 1, SWING], ['Bb5', 1 + SWING, 1 / 3], ['C6', 2, 2]],
    [['Bb5', 0, 1 + SWING], ['G5', 1 + SWING, 1 / 3], ['Eb5', 2, SWING], ['G5', 2 + SWING, 1.3]],
    [['Eb5', SWING, 1 / 3], ['G5', 1, SWING], ['Bb5', 1 + SWING, 1 / 3], ['C6', 2, SWING], ['Bb5', 2 + SWING, 1.3]],
    [['A5', 0, 1 + SWING], ['F5', 1 + SWING, 1 / 3], ['Eb5', 2, SWING], ['C5', 2 + SWING, 1.3]],
    [['C5', SWING, 1 / 3], ['Eb5', 1, SWING], ['F5', 1 + SWING, 1 / 3], ['A5', 2, 2]],
    [['Ab5', 0, 1], ['F5', 1, 1], ['D5', 2, 1], ['Bb4', 3, 1]],
    [['C5', 0, SWING], ['D5', SWING, 1.3], ...PICKUP],
  ],
};

/** Mischt ein fertiges Geräusch der Schreibmaschine ein. Sie steht links und klingt nah. */
function machine(band, sound, at, gain = 1) {
  if (band.only && band.only !== 'machine') return;
  band.track.add(sound, at, { gain, pan: -0.3, reverb: 0.14 });
}

/** Ein Tastenanschlag: scharfes Klacken, etwas Metall und der dumpfe Schlag auf die Walze. */
function key(band, at, velocity) {
  const sound = new Float32Array(Math.ceil(0.12 * RATE));
  const metal = 1700 * band.vary(0.1);
  let low = 0;
  for (let i = 0; i < sound.length; i++) {
    const time = i / RATE;
    const noise = band.random() * 2 - 1;
    low += 0.4 * (noise - low);
    sound[i] =
      (noise - low) * 0.6 * Math.exp(-time / 0.004) +
      0.45 * Math.sin(2 * Math.PI * metal * time) * Math.exp(-time / 0.011) +
      0.3 * Math.sin(2 * Math.PI * metal * 1.52 * time) * Math.exp(-time / 0.007) +
      0.7 * Math.sin(2 * Math.PI * 185 * time) * Math.exp(-time / 0.028);
  }
  machine(band, sound, at, velocity * 0.34);
}

/** Die Messingglocke am Zeilenende. */
function bell(band, at, velocity) {
  const sound = new Float32Array(Math.ceil(1.6 * RATE));
  for (const [ratio, level, decay] of [[1, 1, 0.42], [2.76, 0.4, 0.2], [5.4, 0.15, 0.08]]) {
    const step = (2 * Math.PI * 1864.66 * ratio) / RATE;
    const fall = Math.exp(-1 / (decay * RATE));
    let envelope = level;
    for (let i = 0; i < sound.length; i++) {
      sound[i] += Math.sin(step * i) * envelope * Math.min(1, i / 30);
      envelope *= fall;
    }
  }
  if (band.only && band.only !== 'machine') return;
  band.track.add(sound, at, { gain: velocity * 0.3, pan: -0.2, reverb: 0.35 });
}

/** Zeilenschalter: ein tieferes, hölzernes Klacken. */
function lever(band, at) {
  const sound = new Float32Array(Math.ceil(0.15 * RATE));
  let low = 0;
  for (let i = 0; i < sound.length; i++) {
    const time = i / RATE;
    low += 0.15 * ((band.random() * 2 - 1) - low);
    sound[i] = low * 1.6 * Math.exp(-time / 0.012) + 0.8 * Math.sin(2 * Math.PI * 320 * time) * Math.exp(-time / 0.025);
  }
  machine(band, sound, at, 0.3);
}

/** Wagenrücklauf: ein Surren, das ansteigt, über feinem Rattern, am Ende ein weicher Anschlag. */
function carriage(band, from, to) {
  const sound = new Float32Array(Math.ceil((to - from + 0.25) * RATE));
  const length = (to - from) * RATE;
  let band1 = 0;
  let low = 0;
  for (let i = 0; i < length; i++) {
    const share = i / length;
    // Ein Bandpass, dessen Mitte mit der Fahrt des Wagens steigt
    const tune = 2 * Math.sin((Math.PI * (500 + 1100 * share ** 0.7)) / RATE);
    const noise = band.random() * 2 - 1;
    low += tune * band1;
    const high = noise - low - 0.35 * band1;
    band1 += tune * high;
    const rattle = 0.55 + 0.45 * Math.sign(Math.sin(2 * Math.PI * 46 * (i / RATE)));
    const envelope = Math.min(1, share / 0.1) * Math.min(1, (1 - share) / 0.06);
    sound[i] = band1 * 0.16 * rattle * envelope;
  }
  let thud = 0;
  for (let i = 0; i < 0.2 * RATE; i++) {
    const time = i / RATE;
    thud += 0.08 * ((band.random() * 2 - 1) - thud);
    sound[Math.floor(length) + i] += (thud * 1.5 + 0.6 * Math.sin(2 * Math.PI * 120 * time)) * Math.exp(-time / 0.045);
  }
  machine(band, sound, from, 0.5);
}

export function tastentanz(only) {
  const band = new Band(67, 1930, only);
  const beat = (bar, beats = 0) => bar * 4 * BEAT + beats * BEAT;

  /** Ein Takt Besen: Wischen auf jedem Schlag, leichte Schläge auf Zwei und Vier und vor der Eins. */
  const brushes = (bar, level) => {
    for (let b = 0; b < 4; b++) band.brush(beat(bar, b), BEAT * 0.95, 0.5 * level);
    band.brush(beat(bar, 1), 0, 0.5 * level, true);
    band.brush(beat(bar, 3), 0, 0.55 * level, true);
    band.brush(beat(bar, 3 + SWING), 0, 0.3 * level, true);
  };
  /** Ein Takt Begleitung: Bass und ein kurzer Klavierakkord auf dem geswingten Achtel. */
  const comp = (bar, name, { walk = false, level = 1 } = {}) => {
    const chord = CHORDS[name];
    const line = walk || !chord.two ? chord.four : chord.two;
    line.forEach((note, i) => band.bass(note, beat(bar, (i * 4) / line.length), 0.62, (4 / line.length) * BEAT * 0.85));
    for (const at of [1 + SWING, 3 + SWING]) {
      if (at > 3 && bar % 2 === 0) continue;
      chord.piano.forEach((note) => band.piano(note, beat(bar, at), 0.3 * level, { hold: 0.16, reverb: 0.3 }));
    }
  };

  // Einleitung: Die Schreibmaschine tippt zum Film, Besen und Bass geben den Swing.
  KEYS.forEach((at, i) => key(band, at, i >= KEYS.length - 2 ? 1 : 0.62 + (i % 3 === 0 ? 0.12 : 0)));
  for (let bar = 0; bar < 5; bar++) brushes(bar, bar === 0 ? 0.6 : 0.85);
  ['Eb6', 'Cm7', 'Fm7'].forEach((name, i) => comp(i + 1, name, { level: 0.8 }));
  // Zeilenende: Glocke, Zeilenschalter, Papiervorschub, Wagenrücklauf
  band.bass('Bb1', 8, 0.66, 1.6);
  bell(band, 8, 1);
  lever(band, 8.13);
  for (let i = 0; i < 7; i++) key(band, 8.23 + i * 0.027, 0.22);
  carriage(band, 8.37, 9.47);
  // Auftakt des Vibrafons zum Gruß
  PICKUP.forEach(([note, at, length]) => band.vibes(note, beat(4, at), 0.56, length * BEAT));

  // Thema, Mittelteil und Wiederkehr mit je acht Takten
  let bar = THEME_AT / (4 * BEAT);
  const play = ({ chords, melody }, { walk = false, lead = 0.62, pickup = true } = {}) => {
    chords.forEach((name, i) => {
      comp(bar, name, { walk });
      brushes(bar, 1);
      // Die Schreibmaschine tippt leise weiter: auf jedem Schlag ein Zeichen, Zwei und Vier etwas fester.
      for (let b = 0; b < 4; b++) key(band, beat(bar, b), b % 2 ? 0.42 : 0.26);
      key(band, beat(bar, 3 + SWING), 0.2);
      for (const [note, at, length] of melody[i]) band.vibes(note, beat(bar, at), lead * (at === 0 ? 1.05 : 0.95), length * BEAT + 0.1);
      if (pickup && i === chords.length - 1 && melody[i].length === 1) {
        PICKUP.forEach(([note, at, length]) => band.vibes(note, beat(bar, at), lead * 0.9, length * BEAT));
      }
      bar += 1;
    });
  };
  play(FIRST);
  play(BRIDGE, { walk: true, lead: 0.68 });
  play(FIRST, { walk: true, lead: 0.66, pickup: false });

  // Schluss: ein aufgefächerter Akkord, zwei Anschläge und zum Abschied die Glocke.
  band.bass('Eb2', beat(bar), 0.66, 2.5);
  ['Eb4', 'G4', 'Bb4', 'C5', 'Eb5'].forEach((note, i) => band.vibes(note, beat(bar) + i * 0.06, 0.5, 4));
  band.brush(beat(bar), 1.6, 0.5);
  key(band, beat(bar, 2), 0.6);
  key(band, beat(bar, 2 + SWING), 0.75);
  bell(band, beat(bar, 3), 0.8);

  return band.track.master();
}
