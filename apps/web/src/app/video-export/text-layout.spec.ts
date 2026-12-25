import { wrapText } from './text-layout';

const measure = (text: string) => text.length;

describe('wrapText', () => {
  it('bricht an Wortgrenzen um und behält Absätze', () => {
    expect(wrapText('eins zwei drei\n\nvier', 9, measure)).toEqual(['eins zwei', 'drei', '', 'vier']);
  });

  it('teilt zu lange Wörter, ohne Text zu verlieren', () => {
    const lines = wrapText('a ' + 'x'.repeat(25), 10, measure);
    expect(lines).toEqual(['a', 'x'.repeat(10), 'x'.repeat(10), 'x'.repeat(5)]);
  });

  it('zerreißt keine zusammengesetzten Emojis', () => {
    const family = '👨‍👩‍👧';
    expect(wrapText(family.repeat(2), family.length, measure)).toEqual([family, family]);
  });
});
