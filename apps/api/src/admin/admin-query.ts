import { BadRequestException, NotFoundException } from '@nestjs/common';

const MAX_SEARCH_LENGTH = 100;
/** Größter Wert der Spalte id (PostgreSQL integer). */
const MAX_ID = 2_147_483_647;

export interface ListQuery {
  search: string;
  /** Nur Karten mit kleinerer Nummer, also die nächste Seite nach dieser Karte. */
  before: number | undefined;
}

export function parseListQuery(query: Record<string, unknown>): ListQuery {
  const search = typeof query['q'] === 'string' ? query['q'].trim().slice(0, MAX_SEARCH_LENGTH) : '';
  if (query['before'] === undefined) return { search, before: undefined };
  const before = readId(query['before']);
  if (before === undefined) throw new BadRequestException('Die Fortsetzungsmarke ist ungültig.');
  return { search, before };
}

export function parseCardId(value: string): number {
  const id = readId(value);
  if (id === undefined) throw new NotFoundException('Diese Karte gibt es nicht.');
  return id;
}

function readId(value: unknown): number | undefined {
  if (typeof value !== 'string' || !/^[1-9]\d{0,9}$/.test(value)) return undefined;
  const id = Number(value);
  return id <= MAX_ID ? id : undefined;
}

/**
 * Prisma reicht den Suchtext von "contains" unverändert an LIKE weiter. Ohne diesen Schritt fände
 * die Suche nach "_" jede Karte und "100%" auch "1000 Grüße".
 */
export function literalPattern(search: string): string {
  return search.replace(/[\\%_]/g, '\\$&');
}
