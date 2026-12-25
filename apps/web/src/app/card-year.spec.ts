import { cardYear, previewPicture, yearDigits, yearGlow, yearPicture } from './card-year';

describe('Jahreszahl auf der Karte', () => {
  it.each([
    ['2026-12-25T09:00:00Z', 2027],
    ['2027-01-01T00:00:00Z', 2027],
    ['2027-01-31T23:59:59Z', 2027],
    ['2027-02-01T00:00:00Z', 2028],
  ])('eine am %s angelegte Karte zeigt %i', (created, year) => {
    expect(cardYear(new Date(created))).toBe(year);
  });

  it('zerlegt das Jahr nur bei Vorlagen mit Jahreszahl in Ziffern', () => {
    expect(yearDigits('grandhotel', 2027)).toEqual(['2', '0', '2', '7']);
    expect(yearDigits('winterwald', 2027)).toBeNull();
  });

  it('nennt das Bild einer Ziffer nach Format, Stelle und Ziffer', () => {
    expect(yearPicture('grandhotel', 'hoch', 3, '7')).toBe('/grandhotel/jahr/hoch-37.webp');
  });

  it('lässt die Stellen nacheinander aufflackern und dann ruhig leuchten', () => {
    expect(yearGlow(-0.1, 0)).toBe(0);
    expect(yearGlow(0.05, 0)).toBeGreaterThan(0.9);
    expect(yearGlow(0.05, 3)).toBe(0);
    expect(yearGlow(0.12, 0)).toBeLessThan(0.5);
    expect(yearGlow(1, 3)).toBe(1);
  });

  it('wählt für Links das Vorschaubild mit der Jahreszahl der Karte', () => {
    expect(previewPicture('grandhotel', 2027)).toBe('/vorschau-grandhotel-2027.jpg');
    expect(previewPicture('grandhotel', 2040)).toBe('/vorschau-grandhotel-2040.jpg');
  });

  it('bleibt beim Vorschaubild ohne Zahl, wenn es für das Jahr keines gibt', () => {
    expect(previewPicture('grandhotel', 2026)).toBe('/vorschau-grandhotel.jpg');
    expect(previewPicture('grandhotel', 2041)).toBe('/vorschau-grandhotel.jpg');
    expect(previewPicture('grandhotel')).toBe('/vorschau-grandhotel.jpg');
    expect(previewPicture('winterwald', 2027)).toBe('/vorschau-winterwald.jpg');
  });
});
