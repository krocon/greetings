import { assetUrl } from './asset-url';
import { CardTemplate } from './card-template';

/**
 * Das Jahr, das eine Karte auf ihrem Motiv zeigt. Eine im Januar angelegte Karte gehört zum gerade
 * begonnenen Jahr, jede spätere zum kommenden. Gespeicherte Karten bekommen ihr Jahr vom Server
 * (apps/api/src/cards/card-year.ts, dieselbe Regel), hier gilt sie für die Vorschau im Editor.
 */
export function cardYear(created: Date): number {
  const year = created.getUTCFullYear();
  return created.getUTCMonth() === 0 ? year : year + 1;
}

/**
 * Vorlagen, in deren Bild eine Jahreszahl leuchtet. Ihr Film zeigt die Tafel dunkel, die Ziffern liegen
 * als durchsichtige Bilder genau darüber, je Stelle eines (tools/card-film/grandhotel-jahr.sh).
 * at: Sekunde im Film, in der die Zahl aufleuchtet. Vorher bewegt sich die Kamera noch.
 * previews: erstes und letztes Jahr, für das ein Vorschaubild für Links bereitliegt
 * (public/vorschau-<vorlage>-<jahr>.jpg, tools/card-film/grandhotel-vorschau.sh).
 */
export const YEAR_SIGNS: Partial<Record<CardTemplate, { at: number; previews: [number, number] }>> = {
  grandhotel: { at: 9.6, previews: [2027, 2040] },
};

/** Die Ziffern des Jahres von links nach rechts, oder null bei Vorlagen ohne Jahreszahl. */
export function yearDigits(template: CardTemplate, year: number): string[] | null {
  return YEAR_SIGNS[template] ? [...String(year).padStart(4, '0').slice(-4)] : null;
}

/** Bild der Ziffer digit an der Stelle slot (0 ist ganz links), passend zum Film im Hoch- oder Querformat. */
export function yearPicture(template: CardTemplate, format: 'hoch' | 'quer', slot: number, digit: string): string {
  return assetUrl(`${template}/jahr/${format}-${slot}${digit}.webp`);
}

/**
 * Vorschaubild für Links. Vorlagen mit Jahreszahl haben je Jahr ein eigenes Bild. Fehlt das Jahr oder liegt
 * dafür keines bereit, gilt das Bild der Vorlage ohne Zahl.
 */
export function previewPicture(template: CardTemplate, year?: number): string {
  const [first, last] = YEAR_SIGNS[template]?.previews ?? [1, 0];
  const own = year !== undefined && year >= first && year <= last;
  return assetUrl(own ? `vorschau-${template}-${year}.jpg` : `vorschau-${template}.jpg`);
}

/** Die Stellen zünden kurz nacheinander (Sekunden). */
export const YEAR_STAGGER = 0.07;
/** Dauer des Aufflackerns einer Stelle. Dieselbe Kurve steht als "year-on" in card-view.css. */
export const YEAR_FLICKER = 0.3;

/** Helligkeit der Stelle slot, seconds nach dem Aufleuchten der Zahl: Sie flackert kurz und brennt dann ruhig. */
export function yearGlow(seconds: number, slot: number): number {
  const u = (seconds - slot * YEAR_STAGGER) / YEAR_FLICKER;
  if (u <= 0) return 0;
  if (u < 0.18) return u / 0.18;
  if (u < 0.4) return 1 - (0.7 * (u - 0.18)) / 0.22;
  if (u < 0.75) return 0.3 + (0.7 * (u - 0.4)) / 0.35;
  return 1;
}
