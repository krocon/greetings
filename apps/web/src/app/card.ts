import { CardTemplate } from './card-template';

export interface CardText {
  template: CardTemplate;
  recipient: string;
  message: string;
  sender: string;
  /** Jahr auf dem Motiv (card-year.ts). Gespeicherte Karten bekommen es vom Server, davor gilt das heutige Datum. */
  year?: number;
}

export interface Card extends CardText {
  slug: string;
  year: number;
}

/** Muss zu apps/api/src/cards/card-input.ts passen. */
export const CARD_LIMITS = { recipient: 80, message: 400, sender: 80 } as const;

/** Ab dieser Länge steht der Empfänger kleiner auf der Karte. */
export const LONG_NAME = 32;
