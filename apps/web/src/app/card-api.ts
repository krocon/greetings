import { inject, Injectable, InjectionToken, makeStateKey, TransferState } from '@angular/core';
import { Card, CardText } from './card';
import { cardYear } from './card-year';

/** Leer im Browser (gleiche Adresse), auf dem Server die Adresse der NestJS-API. */
export const API_BASE_URL = new InjectionToken('API_BASE_URL', { factory: () => '' });

/**
 * Ob Karten gespeichert werden und einen Link bekommen. Die statische Fassung (static/) hat keinen
 * Speicher: Dort gibt es die Karte nur als Video, der Editor bietet weder Speichern noch Link an.
 */
export const SAVES_CARDS = new InjectionToken<boolean>('SAVES_CARDS', { factory: () => true });

export type CardResult = { status: 'ok'; card: Card } | { status: 'missing' } | { status: 'error' };

export class SaveError extends Error {}

/** Karten ohne Angabe stammen aus der Zeit, als es nur eine Vorlage gab. Ohne Jahr vom Server gilt das heutige Datum. */
const defaults = () => ({ template: 'winterwald', year: cardYear(new Date()) }) as const;
const CARD_STATE = makeStateKey<Card | null>('card');

@Injectable({ providedIn: 'root' })
export class CardApi {
  private readonly baseUrl = inject(API_BASE_URL);
  private readonly state = inject(TransferState);

  async save(text: CardText): Promise<Card> {
    let response: Response;
    try {
      response = await fetch(`${this.baseUrl}/api/cards`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(text),
      });
    } catch {
      throw new SaveError();
    }
    const body = await response.json().catch(() => null);
    if (response.ok && body) return { ...defaults(), ...body };
    throw new SaveError(`HTTP ${response.status}`);
  }

  /** Auf dem Server geladene Karten übernimmt der Browser, ohne sie erneut abzufragen. */
  async load(slug: string): Promise<CardResult> {
    const transferred = this.state.get(CARD_STATE, null);
    if (transferred?.slug === slug) return { status: 'ok', card: transferred };
    try {
      const response = await fetch(`${this.baseUrl}/api/cards/${encodeURIComponent(slug)}`, {
        signal: AbortSignal.timeout(8000),
      });
      if (response.status === 404) return { status: 'missing' };
      if (!response.ok) return { status: 'error' };
      const card: Card = { ...defaults(), ...(await response.json()) };
      this.state.set(CARD_STATE, card);
      return { status: 'ok', card };
    } catch {
      return { status: 'error' };
    }
  }
}
