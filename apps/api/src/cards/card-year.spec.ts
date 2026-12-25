import { expect, it } from 'vitest';
import { cardYear } from './card-year.js';

it.each([
  ['2026-12-25T09:00:00Z', 2027],
  ['2026-12-31T23:59:59Z', 2027],
  ['2027-01-01T00:00:00Z', 2027],
  ['2027-01-31T23:59:59Z', 2027],
  ['2027-02-01T00:00:00Z', 2028],
  ['2027-07-15T12:00:00Z', 2028],
])('eine am %s angelegte Karte zeigt %i', (created, year) => {
  expect(cardYear(new Date(created))).toBe(year);
});
