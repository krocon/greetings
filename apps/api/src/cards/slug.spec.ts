import { expect, it } from 'vitest';
import { createSlug, isSlug } from './slug.js';

it('erzeugt gültige, unterschiedliche Kennungen', () => {
  const slugs = Array.from({ length: 1000 }, createSlug);
  expect(slugs.every(isSlug)).toBe(true);
  expect(new Set(slugs).size).toBe(1000);
});

it.each(['', '1', '../../etc/passwd', 'x'.repeat(23)])('erkennt ungültige Kennung %j', (value) => {
  expect(isSlug(value)).toBe(false);
});
