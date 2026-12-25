import { describe, expect, it } from 'vitest';
import { literalPattern, parseCardId, parseListQuery } from './admin-query.js';

describe('parseListQuery', () => {
  it('liefert ohne Angaben die erste Seite ohne Suche', () => {
    expect(parseListQuery({})).toEqual({ search: '', before: undefined });
  });

  it('übernimmt Suchtext und Fortsetzungsmarke', () => {
    expect(parseListQuery({ q: '  Rita ', before: '42' })).toEqual({ search: 'Rita', before: 42 });
  });

  it('kürzt überlange Suchtexte', () => {
    expect(parseListQuery({ q: 'x'.repeat(500) }).search).toHaveLength(100);
  });

  it.each([['a', 'b'], { toString: () => 'x' }, 7])('ignoriert die Suche %j', (q) => {
    expect(parseListQuery({ q }).search).toBe('');
  });

  it.each(['0', '-3', '1.5', 'abc', '', '99999999999999999999', ['4']])(
    'lehnt die Fortsetzungsmarke %j ab',
    (before) => {
      expect(() => parseListQuery({ before })).toThrow('Fortsetzungsmarke');
    },
  );
});

describe('parseCardId', () => {
  it('liest eine Kartennummer', () => {
    expect(parseCardId('17')).toBe(17);
  });

  it.each(['0', '-1', '1e3', '17abc', ' 17', '', '2147483648'])('kennt keine Karte %j', (id) => {
    expect(() => parseCardId(id)).toThrow('Diese Karte gibt es nicht.');
  });
});

describe('literalPattern', () => {
  it('lässt gewöhnlichen Text unverändert', () => {
    expect(literalPattern('Oma Inge')).toBe('Oma Inge');
  });

  it('nimmt den Platzhaltern von LIKE ihre Wirkung', () => {
    expect(literalPattern('100%')).toBe('100\\%');
    expect(literalPattern('Karl_Heinz')).toBe('Karl\\_Heinz');
    expect(literalPattern('a\\b')).toBe('a\\\\b');
  });
});
