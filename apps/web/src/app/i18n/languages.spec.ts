import { CARD_LIMITS } from '../card';
import { chooseLanguage, LANGUAGE_CODES, LANGUAGES, matchLanguage } from './languages';

describe('Sprachwahl', () => {
  it('nimmt die Browsersprache in der gewünschten Reihenfolge', () => {
    expect(chooseLanguage({ acceptLanguage: 'ja, en;q=0.5, fr-CH;q=0.9' })).toBe('fr');
    expect(chooseLanguage({ acceptLanguage: 'de-AT,de;q=0.9' })).toBe('de');
  });

  it('gibt der eigenen Auswahl Vorrang und nutzt den Link nur ohne Browsersprache', () => {
    expect(chooseLanguage({ cookie: 'a=1; lang=pl', acceptLanguage: 'de' })).toBe('pl');
    expect(chooseLanguage({ acceptLanguage: 'de', link: 'pl' })).toBe('de');
    expect(chooseLanguage({ link: 'pl' })).toBe('pl');
    expect(chooseLanguage({ cookie: 'lang=constructor', acceptLanguage: 'ja' })).toBe('en');
    expect(chooseLanguage({ link: '<b>' })).toBe('de');
  });

  it('kennt abweichende Kennungen', () => {
    expect(['nn-NO', 'sr-ME', 'sr-Latn-RS', 'sr-RS', 'zz'].map(matchLanguage)).toEqual([
      'nb', 'cnr', 'sr-Latn', 'sr', undefined,
    ]);
  });

  it('hat in jeder Sprache vollständige Texte, die in die Karte passen', async () => {
    for (const code of LANGUAGE_CODES) {
      const { default: texts } = await LANGUAGES[code].load();
      expect(texts.to.join('').trim() && texts.from.join('').trim(), code).toBeTruthy();
      expect(Math.max(texts.to.join('').length, texts.from.join('').length)).toBeLessThan(CARD_LIMITS.sender - 15);
      for (const template of Object.values(texts.templates)) {
        expect(new Set(template.messages).size, code).toBe(5);
        for (const message of template.messages) expect(message.length).toBeLessThanOrEqual(CARD_LIMITS.message);
      }
    }
  });
});
