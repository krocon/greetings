import { CardTemplate } from './card-template';

/** Wie der Gruß auf dem Bild steht: helle Schrift auf nachtblauem Schleier oder dunkle Schrift auf hellem. */
export type CardTone = 'night' | 'day';

/**
 * Karten, die bei Tageslicht spielen, tragen hier 'day'. Das gilt für die Karte (card-view)
 * und für das MP4 (video-export/render-card.ts). Wer hier nicht steht, bekommt den nachtblauen Schleier.
 */
const TONES: Partial<Record<CardTemplate, CardTone>> = {
  schafspelz: 'day',
  kullerei: 'day',
};

export function cardTone(template: CardTemplate): CardTone {
  return TONES[template] ?? 'night';
}

interface ToneColors {
  /** Farbe des Schleiers hinter dem Gruß als "r, g, b" */
  veil: string;
  text: string;
  sender: string;
  /** Deckkraft des Schleiers an den vier Stützstellen des Verlaufs, im Hoch- und im Querformat */
  shade: { hoch: readonly number[]; quer: readonly number[]; full: number };
}

/** Die Farben für das MP4. Die Karte selbst nimmt dieselben Werte aus card-view.css (Klasse "day"). */
export const TONE_COLORS: Record<CardTone, ToneColors> = {
  night: {
    veil: '16, 24, 47',
    text: '#fff4dc',
    sender: '#ffc766',
    shade: { hoch: [0.88, 0.72, 0.35, 0], quer: [0, 0.45, 0.75, 0.7], full: 0.72 },
  },
  day: {
    veil: '255, 247, 230',
    text: '#2f2416',
    sender: '#a3360f',
    shade: { hoch: [0.9, 0.78, 0.4, 0], quer: [0, 0.5, 0.8, 0.76], full: 0.8 },
  },
};
