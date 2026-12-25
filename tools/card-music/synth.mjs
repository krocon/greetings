// Kleiner Klangbaukasten für die Kartenmusik: Instrumente, Hall, ein Ensemble und WAV-Ausgabe.
// Alles wird berechnet, es gibt keine Aufnahmen und keine fremden Klangbibliotheken.

export const RATE = 48000;

const SEMITONES = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };

/** Tonname wie "F#5" oder "Bb3" als Frequenz in Hertz. A4 sind 440 Hz. */
export function hz(name) {
  const match = /^([A-G])([#b]?)(\d)$/.exec(name);
  if (!match) throw new Error(`Unbekannter Ton: ${name}`);
  const shift = match[2] === '#' ? 1 : match[2] === 'b' ? -1 : 0;
  const midi = SEMITONES[match[1]] + shift + (Number(match[3]) + 1) * 12;
  return 440 * 2 ** ((midi - 69) / 12);
}

/** Fester Zufall, damit jeder Lauf dieselbe Datei ergibt. */
export function createRandom(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

/**
 * Celesta: Klangplättchen mit weichem Grundton und kurzem, hellem Anschlag.
 * Der Ton klingt frei aus, hohe Töne kürzer als tiefe.
 */
export function celesta(freq, velocity, random) {
  const ring = clamp(1.25 * (523.25 / freq) ** 0.55, 0.3, 2.6);
  const sound = new Float32Array(Math.ceil(Math.min(ring * 7, 9) * RATE));
  const partials = [
    [1, 1, ring],
    [2, 0.2 * velocity, ring * 0.55],
    [3, 0.05 * velocity, ring * 0.35],
    [4.08, 0.12 * velocity, 0.14],
    [6.27, 0.07 * velocity, 0.06],
    [9.3, 0.035 * velocity, 0.035],
  ];
  for (const [ratio, level, decay] of partials) {
    const step = (2 * Math.PI * freq * ratio) / RATE;
    if (step > 2.2) continue;
    const fall = Math.exp(-1 / (decay * RATE));
    const end = Math.min(sound.length, Math.ceil(decay * 9 * RATE));
    let envelope = level;
    for (let i = 0; i < end; i++) {
      sound[i] += Math.sin(step * i) * envelope;
      envelope *= fall;
    }
  }
  // Filzhammer: ein sehr kurzes, dumpfes Geräusch beim Anschlag
  let thump = 0;
  for (let i = 0; i < 0.008 * RATE; i++) {
    thump += 0.12 * ((random() * 2 - 1) - thump);
    sound[i] += thump * 0.5 * velocity * (1 - i / (0.008 * RATE));
  }
  const rise = 0.0015 * RATE;
  for (let i = 0; i < rise; i++) sound[i] *= i / rise;
  const gain = velocity ** 1.3;
  for (let i = 0; i < sound.length; i++) sound[i] *= gain;
  return sound;
}

/**
 * Harfe: gezupfte Saite nach Karplus-Strong. Ein Rauschimpuls läuft durch eine Verzögerung von
 * einer Schwingungsdauer und wird bei jedem Umlauf etwas dumpfer und leiser.
 * hold ist die Zeit bis zum Abdämpfen in Sekunden. guitar zupft näher am Steg: heller, drahtiger, kürzer.
 */
export function harp(freq, velocity, hold, random, guitar = false) {
  const period = RATE / freq;
  const whole = Math.floor(period - 0.5);
  const part = period - 0.5 - whole;
  // Nachklingzeit: Basssaiten schwingen lange, hohe Saiten kurz.
  const ringTime = clamp(5.5 * (130.8 / freq) ** 0.4, 1.2, 7) * (guitar ? 0.7 : 1);
  const keep = 10 ** (-3 / (freq * ringTime));
  const sound = new Float32Array(Math.ceil((hold + 0.7) * RATE));

  // Anzupfen: gefiltertes Rauschen, je kräftiger desto heller. Gezupft wird nahe der Saitenmitte.
  const pluck = new Float32Array(Math.ceil(period));
  const tone = guitar ? 1.9 : 1;
  const open = 1 - Math.exp((-2 * Math.PI * Math.min(11000, freq * tone * (2.5 + 7 * velocity))) / RATE);
  let low = 0;
  let low2 = 0;
  let mean = 0;
  for (let i = 0; i < pluck.length; i++) {
    low += open * ((random() * 2 - 1) - low);
    low2 += open * (low - low2);
    pluck[i] = low2;
    mean += low2;
  }
  mean /= pluck.length;
  const position = Math.round(period * (guitar ? 0.17 : 0.37));
  const shaped = new Float32Array(pluck.length + position);
  for (let i = 0; i < pluck.length; i++) {
    shaped[i] += pluck[i] - mean;
    shaped[i + position] -= pluck[i] - mean;
  }

  const size = whole + 3;
  const line = new Float32Array(size);
  let write = 0;
  for (let i = 0; i < sound.length; i++) {
    const a = line[(write - whole + size * 2) % size];
    const b = line[(write - whole - 1 + size * 2) % size];
    const c = line[(write - whole - 2 + size * 2) % size];
    const near = a + (b - a) * part;
    const far = b + (c - b) * part;
    const value = (i < shaped.length ? shaped[i] : 0) + keep * 0.5 * (near + far);
    line[write] = value;
    write = (write + 1) % size;
    sound[i] = value;
  }

  let peak = 0;
  for (let i = 0; i < sound.length; i++) peak = Math.max(peak, Math.abs(sound[i]));
  const gain = velocity ** 1.2 / (peak || 1);
  const damp = Math.round(hold * RATE);
  const fall = Math.exp(-1 / (0.13 * RATE));
  let envelope = 1;
  for (let i = 0; i < sound.length; i++) {
    if (i > damp) envelope *= fall;
    sound[i] *= gain * envelope;
  }
  return sound;
}

/**
 * Schlittenschellen: ein Schütteln von einem Riemen mit acht kleinen Schellen. Jede Schelle hat
 * feste, unharmonische hohe Teiltöne, und ihre Kugel schlägt bei jedem Schütteln mehrmals an.
 */
export function sleighBells(velocity, random) {
  const sound = new Float32Array(Math.ceil(0.5 * RATE));
  for (const pitch of [2480, 2790, 3130, 3420, 3760, 4090, 4450, 4870]) {
    if (random() > 0.75) continue;
    const strikes = 1 + Math.floor(random() * 3);
    for (let strike = 0; strike < strikes; strike++) {
      const start = Math.floor((strike * 0.022 + random() * 0.028) * RATE);
      const level = (0.5 + random() * 0.5) / (1 + strike);
      for (const [ratio, share, decay] of [[1, 1, 0.075], [1.52, 0.5, 0.05], [2.13, 0.35, 0.035], [2.74, 0.2, 0.025]]) {
        const step = (2 * Math.PI * pitch * ratio) / RATE;
        const fall = Math.exp(-1 / (decay * RATE));
        const end = Math.min(sound.length - start, Math.ceil(decay * 8 * RATE));
        let envelope = level * share;
        for (let i = 0; i < end; i++) {
          // Weicher Einsatz über eine halbe Millisekunde, sonst knackt es.
          sound[start + i] += Math.sin(step * i) * envelope * Math.min(1, i / 24);
          envelope *= fall;
        }
      }
    }
  }
  for (let i = 0; i < sound.length; i++) sound[i] *= velocity * 0.22;
  return sound;
}

/**
 * Flöte: wenige Obertöne über einem weichen Grundton, dazu Vibrato und ein Hauch Luft.
 * hold ist die Tonlänge in Sekunden, danach klingt der Ton kurz aus.
 */
export function flute(freq, velocity, hold, random) {
  const release = 0.16;
  const sound = new Float32Array(Math.ceil((hold + release) * RATE));
  const levels = [1, 0.3 + 0.2 * velocity, 0.1 * velocity, 0.05 * velocity, 0.02 * velocity];
  const vibratoRate = (2 * Math.PI * (4.7 + random() * 0.5)) / RATE;
  const base = (2 * Math.PI * freq) / RATE;
  const holdEnd = hold * RATE;
  let phase = 0;
  let air = 0;
  for (let i = 0; i < sound.length; i++) {
    const time = i / RATE;
    // Das Vibrato setzt erst ein, wenn der Ton steht.
    const depth = 0.004 * Math.min(1, Math.max(0, (time - 0.18) / 0.35));
    phase += base * (1 + depth * Math.sin(vibratoRate * i));
    let value = 0;
    for (let k = 0; k < levels.length; k++) {
      if (freq * (k + 1) < 12000) value += levels[k] * Math.sin((k + 1) * phase);
    }
    air += 0.25 * ((random() * 2 - 1) - air);
    // Beim Anblasen ist kurz mehr Luft zu hören.
    value += air * (0.05 + 0.25 * Math.exp(-time / 0.035));
    let envelope = 1 - Math.exp(-time / 0.045);
    if (i > holdEnd) envelope *= 0.5 + 0.5 * Math.cos((Math.PI * (i - holdEnd)) / (release * RATE));
    sound[i] = value * envelope * (0.94 + 0.06 * Math.sin(vibratoRate * i + 1));
  }
  const gain = velocity ** 1.2 * 0.6;
  for (let i = 0; i < sound.length; i++) sound[i] *= gain;
  return sound;
}

/**
 * Horn: runder Ton mit rasch abfallenden Obertönen. Kräftiger geblasen wird er heller.
 * hold ist die Tonlänge in Sekunden.
 */
export function horn(freq, velocity, hold, random) {
  const release = 0.14;
  const sound = new Float32Array(Math.ceil((hold + release) * RATE));
  const count = Math.max(1, Math.min(10, Math.floor(7000 / freq)));
  const slope = 2.1 - 0.8 * velocity;
  const levels = Array.from({ length: count }, (_, k) => (k + 1) ** -slope);
  const step = (2 * Math.PI * freq) / RATE;
  const start = random() * 0.3;
  const holdEnd = hold * RATE;
  for (let i = 0; i < sound.length; i++) {
    const time = i / RATE;
    // Beim Ansetzen liegt der Ton einen Hauch zu tief und findet sich sofort.
    const phase = step * i * (1 - 0.004 * Math.exp(-time / 0.03)) + start;
    let value = 0;
    for (let k = 0; k < count; k++) value += levels[k] * Math.sin((k + 1) * phase);
    let envelope = 1 - Math.exp(-time / 0.04);
    if (i > holdEnd) envelope *= 0.5 + 0.5 * Math.cos((Math.PI * (i - holdEnd)) / (release * RATE));
    sound[i] = value * envelope;
  }
  const gain = velocity ** 1.2 * 0.5;
  for (let i = 0; i < sound.length; i++) sound[i] *= gain;
  return sound;
}

/**
 * Cello: zwei eng verstimmte Sägezahnstimmen, weich gefiltert, mit Bogenansatz, Vibrato
 * und einem leichten An- und Abschwellen über den Ton. hold ist die Tonlänge in Sekunden.
 */
export function cello(freq, velocity, hold, random) {
  const release = 0.24;
  const sound = new Float32Array(Math.ceil((hold + release) * RATE));
  const vibratoRate = (2 * Math.PI * (5.1 + random() * 0.5)) / RATE;
  for (const cents of [-2.5, 2.5]) {
    const base = (freq * 2 ** (cents / 1200)) / RATE;
    let phase = random();
    for (let i = 0; i < sound.length; i++) {
      const depth = 0.006 * Math.min(1, Math.max(0, (i / RATE - 0.22) / 0.4));
      const step = base * (1 + depth * Math.sin(vibratoRate * i));
      phase += step;
      if (phase >= 1) phase -= 1;
      let saw = 2 * phase - 1;
      if (phase < step) {
        const x = phase / step;
        saw -= x + x - x * x - 1;
      } else if (phase > 1 - step) {
        const x = (phase - 1) / step;
        saw -= x * x + x + x + 1;
      }
      sound[i] += saw;
    }
  }
  const cutoff = clamp(freq * (3.5 + 2 * velocity), 800, 3400);
  lowpass(sound, cutoff, 0.6);
  lowpass(sound, cutoff * 1.3, 0.8);
  const holdEnd = hold * RATE;
  const gain = velocity ** 1.2 * 0.46;
  for (let i = 0; i < sound.length; i++) {
    const time = i / RATE;
    let envelope = (1 - Math.exp(-time / 0.07)) * (0.82 + 0.18 * Math.sin((Math.PI * Math.min(time, hold)) / hold));
    if (i > holdEnd) envelope *= 0.5 + 0.5 * Math.cos((Math.PI * (i - holdEnd)) / (release * RATE));
    sound[i] *= envelope * gain;
  }
  return sound;
}

/**
 * Klavier: Teiltöne, die wie bei steifen Saiten leicht nach oben gespreizt sind. Jeder klingt
 * erst schnell und dann langsam ab, je zwei Saiten schweben gegeneinander. Ohne hold klingt der Ton
 * frei aus, mit hold (Sekunden) wird er danach abgedämpft.
 */
export function piano(freq, velocity, random, hold = Infinity) {
  const ring = clamp(1.7 * (261.6 / freq) ** 0.5, 0.5, 4);
  const sound = new Float32Array(Math.ceil(Math.min(ring * 5, 9) * RATE));
  const stiffness = 0.0004 * (freq / 261.6) ** 0.6;
  const count = Math.max(1, Math.min(16, Math.floor(10000 / freq)));
  for (let k = 1; k <= count; k++) {
    const partial = k * freq * Math.sqrt(1 + stiffness * k * k);
    const level = (1 / k) * Math.exp(-(k - 1) / (2.5 + 7 * velocity));
    const slow = ring / (1 + 0.35 * (k - 1));
    const fastFall = Math.exp(-1 / (slow * 0.22 * RATE));
    const slowFall = Math.exp(-1 / (slow * RATE));
    const end = Math.min(sound.length, Math.ceil(slow * 8 * RATE));
    for (const cents of [-0.7, 0.7]) {
      const step = (2 * Math.PI * partial * 2 ** (cents / 1200)) / RATE;
      const start = random() * 2 * Math.PI;
      let fast = 0.65 * level * 0.5;
      let late = 0.35 * level * 0.5;
      for (let i = 0; i < end; i++) {
        sound[i] += Math.sin(step * i + start) * (fast + late);
        fast *= fastFall;
        late *= slowFall;
      }
    }
  }
  // Der Filzhammer
  let thump = 0;
  for (let i = 0; i < 0.006 * RATE; i++) {
    thump += 0.2 * ((random() * 2 - 1) - thump);
    sound[i] += thump * 0.4 * velocity * (1 - i / (0.006 * RATE));
  }
  const rise = 0.002 * RATE;
  const gain = velocity ** 1.4 * 0.9;
  const damp = hold * RATE;
  const fall = Math.exp(-1 / (0.06 * RATE));
  let envelope = 1;
  for (let i = 0; i < sound.length; i++) {
    if (i > damp) envelope *= fall;
    sound[i] *= gain * envelope * Math.min(1, i / rise);
  }
  return sound;
}

/**
 * Vibrafon: weicher Schlägel auf Metallplatte, fast reiner Grundton mit zwei hohen Teiltönen,
 * dazu das langsame Schweben des Motors. hold ist die Zeit bis zum Abdämpfen in Sekunden.
 */
export function vibes(freq, velocity, hold, random) {
  const ring = clamp(2.4 * (349.2 / freq) ** 0.4, 0.8, 4);
  const sound = new Float32Array(Math.ceil((Math.min(hold, ring * 4) + 0.5) * RATE));
  for (const [ratio, level, decay] of [[1, 1, ring], [4, 0.22 * velocity, 0.45], [10, 0.07 * velocity, 0.09]]) {
    const step = (2 * Math.PI * freq * ratio) / RATE;
    if (step > 2.2) continue;
    const fall = Math.exp(-1 / (decay * RATE));
    let envelope = level;
    for (let i = 0; i < sound.length; i++) {
      sound[i] += Math.sin(step * i) * envelope;
      envelope *= fall;
    }
  }
  const motor = (2 * Math.PI * 4.6) / RATE;
  const phase = random() * 2 * Math.PI;
  const rise = 0.004 * RATE;
  const damp = hold * RATE;
  const fall = Math.exp(-1 / (0.1 * RATE));
  const gain = velocity ** 1.3;
  let envelope = 1;
  for (let i = 0; i < sound.length; i++) {
    if (i > damp) envelope *= fall;
    sound[i] *= gain * envelope * Math.min(1, i / rise) * (0.86 + 0.14 * Math.sin(motor * i + phase));
  }
  return sound;
}

/**
 * Besen auf der kleinen Trommel: Rauschen im oberen Bereich. tap ist ein kurzer Schlag,
 * sonst ein Wischen über die Dauer seconds.
 */
export function brush(seconds, velocity, tap, random) {
  const sound = new Float32Array(Math.ceil((tap ? 0.18 : seconds) * RATE));
  let low = 0;
  let high = 0;
  for (let i = 0; i < sound.length; i++) {
    const noise = random() * 2 - 1;
    low += 0.55 * (noise - low);
    high += 0.12 * (low - high);
    const time = i / RATE;
    const envelope = tap
      ? Math.exp(-time / 0.035) * Math.min(1, i / 40)
      : Math.sin((Math.PI * time) / seconds) ** 1.5;
    sound[i] = (low - high) * envelope * velocity * (tap ? 0.6 : 0.28);
  }
  return sound;
}

/** Holzblock: ein kurzes, trockenes "Tock". pitch in Hertz, höher klingt kleiner. */
export function woodblock(pitch, velocity, random) {
  const sound = new Float32Array(Math.ceil(0.14 * RATE));
  let low = 0;
  for (let i = 0; i < sound.length; i++) {
    const time = i / RATE;
    low += 0.3 * ((random() * 2 - 1) - low);
    sound[i] =
      (Math.sin(2 * Math.PI * pitch * time) * Math.exp(-time / 0.022) +
        0.5 * Math.sin(2 * Math.PI * pitch * 1.63 * time) * Math.exp(-time / 0.012) +
        low * 0.5 * Math.exp(-time / 0.003)) *
      velocity * 0.42 * Math.min(1, i / 20);
  }
  return sound;
}

/** Dumpfer Schlag wie auf eine große Trommel: ein tiefer Ton, der rasch absinkt und verklingt. */
export function thud(velocity, random) {
  const sound = new Float32Array(Math.ceil(0.5 * RATE));
  let phase = 0;
  let low = 0;
  for (let i = 0; i < sound.length; i++) {
    const time = i / RATE;
    phase += (2 * Math.PI * (52 + 70 * Math.exp(-time / 0.03))) / RATE;
    low += 0.06 * ((random() * 2 - 1) - low);
    sound[i] = (Math.sin(phase) * Math.exp(-time / 0.11) + low * 2 * Math.exp(-time / 0.02)) * velocity * 0.4 * Math.min(1, i / 40);
  }
  return sound;
}

/**
 * Kleine Kapellenglocke. freq ist der Schlagton. Wie bei gegossenen Glocken liegen Unterton,
 * Mollterz und Quinte darunter und dazwischen, jeder Teilton schwebt leicht und klingt
 * verschieden lang aus.
 */
export function chapelBell(freq, velocity, random) {
  const sound = new Float32Array(Math.ceil(7 * RATE));
  const partials = [
    [0.5, 0.4, 5],
    [1, 1, 2.8],
    [1.19, 0.55, 2.2],
    [1.5, 0.3, 1.6],
    [2, 0.6, 1.3],
    [2.51, 0.22, 0.8],
    [3.01, 0.16, 0.55],
    [4.1, 0.08, 0.3],
  ];
  for (const [ratio, level, decay] of partials) {
    const fall = Math.exp(-1 / (decay * RATE));
    for (const drift of [-0.35, 0.35]) {
      const step = (2 * Math.PI * (freq * ratio + drift * (0.5 + random()))) / RATE;
      let envelope = level * 0.5;
      for (let i = 0; i < sound.length; i++) {
        sound[i] += Math.sin(step * i) * envelope;
        envelope *= fall;
      }
    }
  }
  const rise = 0.003 * RATE;
  for (let i = 0; i < sound.length; i++) sound[i] *= velocity * 0.4 * Math.min(1, i / rise);
  return sound;
}

/** Tiefpass zweiter Ordnung (Koeffizienten nach Robert Bristow-Johnson). */
function lowpass(samples, cutoff, q) {
  const w = (2 * Math.PI * cutoff) / RATE;
  const alpha = Math.sin(w) / (2 * q);
  const cos = Math.cos(w);
  const a0 = 1 + alpha;
  const b0 = (1 - cos) / 2 / a0;
  const b1 = (1 - cos) / a0;
  const a1 = (-2 * cos) / a0;
  const a2 = (1 - alpha) / a0;
  let x1 = 0;
  let x2 = 0;
  let y1 = 0;
  let y2 = 0;
  for (let i = 0; i < samples.length; i++) {
    const x = samples[i];
    const y = b0 * x + b1 * x1 + b0 * x2 - a1 * y1 - a2 * y2;
    x2 = x1;
    x1 = x;
    y2 = y1;
    y1 = y;
    samples[i] = y;
  }
}

/**
 * Streicherfläche: vier leicht gegeneinander verstimmte Sägezahnstimmen mit Vibrato,
 * weich gefiltert, langsam ein- und ausgeblendet. Ergibt links und rechts verschiedene Signale.
 */
export function strings(freq, hold, { attack = 0.8, release = 1.5, bright = 0.5 }, random) {
  const length = Math.ceil((hold + release) * RATE);
  const left = new Float32Array(length);
  const right = new Float32Array(length);
  const voices = [
    { cents: -8, pan: -0.8 },
    { cents: -3, pan: 0.45 },
    { cents: 3, pan: -0.45 },
    { cents: 8, pan: 0.8 },
  ];
  for (const voice of voices) {
    const base = (freq * 2 ** (voice.cents / 1200)) / RATE;
    const vibratoRate = (2 * Math.PI * (4.6 + random() * 1.2)) / RATE;
    const vibratoPhase = random() * 2 * Math.PI;
    const swellRate = (2 * Math.PI * (0.11 + random() * 0.2)) / RATE;
    const swellPhase = random() * 2 * Math.PI;
    const angle = ((voice.pan + 1) * Math.PI) / 4;
    const toLeft = Math.cos(angle);
    const toRight = Math.sin(angle);
    let phase = random();
    for (let i = 0; i < length; i++) {
      // Das Vibrato setzt wie bei Streichern erst nach dem Tonbeginn ein.
      const depth = 0.0028 * Math.min(1, i / (0.9 * RATE));
      const step = base * (1 + depth * Math.sin(vibratoRate * i + vibratoPhase));
      phase += step;
      if (phase >= 1) phase -= 1;
      let saw = 2 * phase - 1;
      // Kanten glätten (PolyBLEP), sonst entstehen unharmonische Spiegeltöne.
      if (phase < step) {
        const x = phase / step;
        saw -= x + x - x * x - 1;
      } else if (phase > 1 - step) {
        const x = (phase - 1) / step;
        saw -= x * x + x + x + 1;
      }
      const value = saw * (0.88 + 0.12 * Math.sin(swellRate * i + swellPhase));
      left[i] += value * toLeft;
      right[i] += value * toRight;
    }
  }
  const cutoff = Math.max(freq * 2.2, 650 + 2300 * bright);
  for (const channel of [left, right]) {
    lowpass(channel, cutoff, 0.6);
    lowpass(channel, cutoff * 1.4, 0.7);
  }
  const rise = attack * RATE;
  const fallStart = hold * RATE;
  const fall = release * RATE;
  for (let i = 0; i < length; i++) {
    let envelope = i < rise ? 0.5 - 0.5 * Math.cos((Math.PI * i) / rise) : 1;
    if (i > fallStart) envelope *= 0.5 + 0.5 * Math.cos((Math.PI * (i - fallStart)) / fall);
    left[i] *= envelope * 0.25;
    right[i] *= envelope * 0.25;
  }
  return [left, right];
}

/** Die Tonspur: trockene Summe und der Anteil, der in den Hall geht. */
export class Track {
  constructor(seconds) {
    this.length = Math.ceil(seconds * RATE);
    this.dry = [new Float32Array(this.length), new Float32Array(this.length)];
    this.send = [new Float32Array(this.length), new Float32Array(this.length)];
  }

  /** Mischt einen Klang ein. at in Sekunden, pan von -1 (links) bis 1 (rechts), reverb als Hallanteil. */
  add(sound, at, { gain = 1, pan = 0, reverb = 0.3 } = {}) {
    const start = Math.max(0, Math.round(at * RATE));
    const stereo = Array.isArray(sound);
    const source = stereo ? sound : [sound, sound];
    const angle = ((pan + 1) * Math.PI) / 4;
    // Stereoklänge behalten ihre Breite, Monoklänge werden im Panorama platziert.
    const levels = stereo ? [gain, gain] : [Math.cos(angle) * gain * 1.414, Math.sin(angle) * gain * 1.414];
    for (let channel = 0; channel < 2; channel++) {
      const samples = source[channel];
      const end = Math.min(samples.length, this.length - start);
      const dry = this.dry[channel];
      const send = this.send[channel];
      const level = levels[channel];
      for (let i = 0; i < end; i++) {
        const value = samples[i] * level;
        dry[start + i] += value;
        send[start + i] += value * reverb;
      }
    }
  }

  /** Fügt den Hall hinzu und pegelt auf den Zielpegel ein. Liefert [links, rechts]. */
  master({ peakDb = -2 } = {}) {
    const wet = hall(this.send);
    const out = [new Float32Array(this.length), new Float32Array(this.length)];
    let peak = 0;
    for (let channel = 0; channel < 2; channel++) {
      // Gleichanteil und Rumpeln unter 30 Hz entfernen
      const block = Math.exp((-2 * Math.PI * 30) / RATE);
      let previousIn = 0;
      let previousOut = 0;
      for (let i = 0; i < this.length; i++) {
        const value = this.dry[channel][i] + wet[channel][i];
        previousOut = value - previousIn + block * previousOut;
        previousIn = value;
        out[channel][i] = previousOut;
        peak = Math.max(peak, Math.abs(previousOut));
      }
    }
    const gain = 10 ** (peakDb / 20) / (peak || 1);
    // Die letzte halbe Sekunde blendet aus, damit die Datei in Stille endet.
    const tail = Math.min(this.length, RATE / 2);
    for (const channel of out) {
      for (let i = 0; i < channel.length; i++) {
        channel[i] *= gain * Math.min(1, (channel.length - 1 - i) / tail);
      }
    }
    return out;
  }
}

/**
 * Konzertsaal-Hall nach dem Freeverb-Aufbau (Jezar, gemeinfrei): acht parallele Kammfilter mit
 * Höhendämpfung, danach vier Allpässe. Der rechte Kanal hat leicht verschobene Längen.
 */
function hall(send, { room = 0.84, damp = 0.42, preDelay = 0.028 } = {}) {
  const length = send[0].length;
  const scale = (RATE / 44100) * 1.12;
  const combs = [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617];
  const allpasses = [556, 441, 341, 225];
  const feedback = room * 0.28 + 0.7;
  const delay = Math.round(preDelay * RATE);

  // Eingang: Summe beider Kanäle, ohne Bässe und ohne scharfe Höhen
  const input = new Float32Array(length);
  const highCut = 1 - Math.exp((-2 * Math.PI * 6500) / RATE);
  const lowCut = Math.exp((-2 * Math.PI * 160) / RATE);
  let smooth = 0;
  let previousIn = 0;
  let previousOut = 0;
  for (let i = delay; i < length; i++) {
    const value = (send[0][i - delay] + send[1][i - delay]) * 0.015;
    smooth += highCut * (value - smooth);
    previousOut = smooth - previousIn + lowCut * previousOut;
    previousIn = smooth;
    input[i] = previousOut;
  }

  return [0, 23].map((spread) => {
    const out = new Float32Array(length);
    for (const tuning of combs) {
      const buffer = new Float32Array(Math.round((tuning + spread) * scale));
      let index = 0;
      let store = 0;
      for (let i = 0; i < length; i++) {
        const value = buffer[index];
        store = value * (1 - damp) + store * damp;
        buffer[index] = input[i] + store * feedback;
        if (++index === buffer.length) index = 0;
        out[i] += value;
      }
    }
    for (const tuning of allpasses) {
      const buffer = new Float32Array(Math.round((tuning + spread) * scale));
      let index = 0;
      for (let i = 0; i < length; i++) {
        const delayed = buffer[index];
        buffer[index] = out[i] + delayed * 0.5;
        if (++index === buffer.length) index = 0;
        out[i] = delayed - out[i];
      }
    }
    for (let i = 0; i < length; i++) out[i] *= 0.7;
    return out;
  });
}

/** Stereo als WAV mit 32-Bit-Gleitkommawerten. */
export function wav([left, right]) {
  const data = Buffer.alloc(left.length * 8);
  for (let i = 0; i < left.length; i++) {
    data.writeFloatLE(left[i], i * 8);
    data.writeFloatLE(right[i], i * 8 + 4);
  }
  const header = Buffer.alloc(44);
  header.write('RIFF', 0);
  header.writeUInt32LE(36 + data.length, 4);
  header.write('WAVEfmt ', 8);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(3, 20);
  header.writeUInt16LE(2, 22);
  header.writeUInt32LE(RATE, 24);
  header.writeUInt32LE(RATE * 8, 28);
  header.writeUInt16LE(8, 32);
  header.writeUInt16LE(32, 34);
  header.write('data', 36);
  header.writeUInt32LE(data.length, 40);
  return Buffer.concat([header, data]);
}

const MIDI_C4 = 60;
const octaveUp = (note, octaves = 1) => note.slice(0, -1) + (Number(note.at(-1)) + octaves);

/** Dieselbe Melodie um ganze Oktaven versetzt. */
export function shift(melody, octaves) {
  return melody.map((bar) => bar.map(([note, length]) => [octaveUp(note, octaves), length]));
}
const midi = (freq) => 69 + 12 * Math.log2(freq / 440);

/**
 * Das kleine Ensemble: setzt Töne in die Tonspur, verteilt sie im Raum und spielt sie
 * nie ganz gleich laut und nie ganz gleichzeitig, damit es nicht mechanisch klingt.
 */
export class Band {
  /** only: nur dieses Instrument spielen (zum Beispiel "celesta" oder "harp"), zum Prüfen der Pegel. */
  constructor(seconds, seed, only) {
    this.track = new Track(seconds);
    this.random = createRandom(seed);
    this.only = only;
  }

  celesta(note, at, velocity = 0.6, { reverb = 0.5 } = {}) {
    if (this.only && this.only !== 'celesta') return;
    const freq = hz(note);
    const sound = celesta(freq, velocity * this.vary(0.07), this.random);
    const pan = clamp(0.15 + (midi(freq) - MIDI_C4 - 24) / 60, -0.2, 0.55);
    this.track.add(sound, at + this.late(0.005), { gain: 0.42, pan, reverb });
  }

  harp(note, at, velocity = 0.45, hold = 1.6, { reverb = 0.38 } = {}) {
    if (this.only && this.only !== 'harp') return;
    const freq = hz(note);
    const sound = harp(freq, velocity * this.vary(0.1), hold, this.random);
    const pan = clamp(-0.25 + (midi(freq) - MIDI_C4) / 50, -0.6, 0.35);
    this.track.add(sound, at + this.late(0.007), { gain: 0.5, pan, reverb });
  }

  guitar(note, at, velocity = 0.45, hold = 1.6, { reverb = 0.3 } = {}) {
    if (this.only && this.only !== 'guitar') return;
    const freq = hz(note);
    const sound = harp(freq, velocity * this.vary(0.1), hold, this.random, true);
    const pan = clamp(-0.3 + (midi(freq) - MIDI_C4) / 70, -0.5, 0.1);
    this.track.add(sound, at + this.late(0.008), { gain: 0.5, pan, reverb });
  }

  horn(note, at, velocity = 0.6, hold = 1, { reverb = 0.5 } = {}) {
    if (this.only && this.only !== 'horn') return;
    const sound = horn(hz(note), velocity * this.vary(0.05), hold, this.random);
    this.track.add(sound, at + this.late(0.008), { gain: 0.5, pan: -0.18, reverb });
  }

  cello(note, at, velocity = 0.6, hold = 1, { reverb = 0.4 } = {}) {
    if (this.only && this.only !== 'cello') return;
    const sound = cello(hz(note), velocity * this.vary(0.05), hold, this.random);
    this.track.add(sound, at + this.late(0.01), { gain: 0.5, pan: 0.2, reverb });
  }

  piano(note, at, velocity = 0.5, { reverb = 0.45, hold } = {}) {
    if (this.only && this.only !== 'piano') return;
    const freq = hz(note);
    const sound = piano(freq, velocity * this.vary(0.07), this.random, hold);
    const pan = clamp(0.1 + (midi(freq) - MIDI_C4 - 12) / 60, -0.1, 0.45);
    this.track.add(sound, at + this.late(0.006), { gain: 0.5, pan, reverb });
  }

  vibes(note, at, velocity = 0.6, hold = 1, { reverb = 0.35 } = {}) {
    if (this.only && this.only !== 'vibes') return;
    const freq = hz(note);
    const sound = vibes(freq, velocity * this.vary(0.06), hold, this.random);
    const pan = clamp(0.1 + (midi(freq) - MIDI_C4 - 12) / 60, -0.1, 0.4);
    this.track.add(sound, at + this.late(0.006), { gain: 0.42, pan, reverb });
  }

  /** Gezupfter Kontrabass. */
  bass(note, at, velocity = 0.6, hold = 0.45) {
    if (this.only && this.only !== 'bass') return;
    const sound = harp(hz(note), velocity * this.vary(0.08), hold, this.random);
    this.track.add(sound, at + this.late(0.008), { gain: 0.5, pan: 0.05, reverb: 0.12 });
  }

  /** Besen: ein Wischen über seconds oder mit tap ein kurzer Schlag. */
  brush(at, seconds, velocity = 0.5, tap = false) {
    if (this.only && this.only !== 'brush') return;
    this.track.add(brush(seconds, velocity * this.vary(0.12), tap, this.random), at + this.late(0.006), { pan: 0.3, reverb: 0.25 });
  }

  /** Ein Akkord der Streicher. level regelt die Lautstärke, bright die Helligkeit (0 bis 1). */
  strings(notes, at, hold, { level = 1, attack = 0.8, release = 1.5, bright = 0.45, reverb = 0.45 } = {}) {
    if (this.only && this.only !== 'strings') return;
    for (const note of notes) {
      const sound = strings(hz(note), hold, { attack, release, bright }, this.random);
      this.track.add(sound, Math.max(0, at), { gain: 0.2 * level, reverb });
    }
  }

  flute(note, at, velocity = 0.6, hold = 1, { reverb = 0.42 } = {}) {
    if (this.only && this.only !== 'flute') return;
    const sound = flute(hz(note), velocity * this.vary(0.06), hold, this.random);
    this.track.add(sound, at + this.late(0.006), { gain: 0.5, pan: 0.12, reverb });
  }

  /** Ein Schlag der Kapellenglocke, gedacht für die Ferne: leise und mit viel Hall. */
  bell(note, at, velocity = 0.3, { pan = -0.3, reverb = 0.9 } = {}) {
    if (this.only && this.only !== 'bell') return;
    this.track.add(chapelBell(hz(note), velocity, this.random), at, { pan, reverb });
  }

  /** Ein Schlag auf den Holzblock, high ist der kleinere, hellere. */
  block(at, velocity = 0.5, high = false) {
    if (this.only && this.only !== 'block') return;
    const sound = woodblock((high ? 1480 : 1050) * this.vary(0.02), velocity * this.vary(0.1), this.random);
    this.track.add(sound, at + this.late(0.004), { pan: 0.35, reverb: 0.3 });
  }

  /** Ein dumpfer Schlag. */
  thud(at, velocity = 0.6) {
    if (this.only && this.only !== 'thud') return;
    this.track.add(thud(velocity, this.random), at, { pan: 0, reverb: 0.25 });
  }

  /** Ein Schütteln der Schlittenschellen. */
  bells(at, velocity = 0.4, { pan = 0, reverb = 0.5 } = {}) {
    if (this.only && this.only !== 'bells') return;
    this.track.add(sleighBells(velocity * this.vary(0.15), this.random), at + this.late(0.01), { pan, reverb });
  }

  /**
   * Spielt Takte ab dem Zeitpunkt at und liefert das Ende zurück.
   * chords nennt je Takt einen Eintrag aus table: { harp: ein Ton je Achtel (sechs im Dreiviertel-
   * und Sechsachteltakt, acht im Viervierteltakt), strings: ein oder zwei Akkorde, split: Achtel,
   * nach dem der zweite Akkord beginnt }. melody und second enthalten je Takt eine Liste aus
   * [Ton, Länge in Achteln]; second ist eine leise zweite Stimme. In harp steht null für eine Pause
   * und eine Liste für mehrere Töne zugleich.
   * step ist die Dauer einer Achtel in Sekunden. voice ist das Melodie-Instrument (celesta, flute,
   * horn, cello oder piano), pluck das Zupfinstrument der Begleitung (harp oder guitar).
   * octave verdoppelt die Melodie leise mit der Celesta, shine Oktaven höher. ring ist die Klingdauer
   * der gezupften Töne in Achteln (kurz ergibt ein Pizzicato). accompany: false spielt nur die Melodie.
   */
  bars(at, { chords, melody, second }, table, options = {}) {
    const { step, harp = 1, strings = 1, bright = 0.45, lead = 0.62, octave = 0, shine = 1 } = options;
    const { voice = 'celesta', pluck = 'harp', ring = 4, accompany = true } = options;
    const play = {
      celesta: (note, time, velocity) => this.celesta(note, time, velocity),
      piano: (note, time, velocity) => this.piano(note, time, velocity),
      flute: (note, time, velocity, seconds) => this.flute(note, time, velocity, seconds * 0.92),
      horn: (note, time, velocity, seconds) => this.horn(note, time, velocity, seconds * 0.95),
      cello: (note, time, velocity, seconds) => this.cello(note, time, velocity, seconds),
    }[voice];
    chords.forEach((name, bar) => {
      const chord = table[name];
      if (!chord) throw new Error(`Unbekannter Akkord: ${name}`);
      const size = chord.harp.length;
      chord.harp.forEach((entry, i) => {
        if (!entry || !accompany) return;
        for (const note of [entry].flat()) {
          this[pluck](note, at + i * step, (i === 0 ? 0.5 : 0.36) * harp, (i === 0 ? size : ring) * step);
        }
      });
      const split = chord.split ?? size;
      chord.strings.forEach((notes, i) => {
        if (!accompany) return;
        const start = i === 0 ? 0 : split;
        const length = (i === 0 ? split : size - split) * step;
        this.strings(notes, at + start * step - 0.2, length, { attack: 0.7, release: 1.3, bright, level: strings });
      });
      const sing = (line, level, extra) => {
        let eighths = 0;
        for (const [note, length] of line) {
          // Die Eins bekommt etwas mehr Gewicht.
          const velocity = level * (eighths === 0 ? 1.06 : 0.95);
          play(note, at + eighths * step, velocity, length * step);
          if (extra) this.celesta(octaveUp(note, shine), at + eighths * step, velocity * extra, { reverb: 0.7 });
          eighths += length;
        }
      };
      sing(melody[bar], lead, octave);
      if (second) sing(second[bar], lead * 0.5, 0);
      at += size * step;
    });
    return at;
  }

  vary(amount) {
    return 1 + (this.random() * 2 - 1) * amount;
  }

  late(amount) {
    return this.random() * amount;
  }
}
