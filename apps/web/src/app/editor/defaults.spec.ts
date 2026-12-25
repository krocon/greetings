import de from '../i18n/texts/de';
import en from '../i18n/texts/en';
import hu from '../i18n/texts/hu';
import { cardText, defaultText, nameMissing, translateDefaults } from './defaults';

describe('Vorbelegung', () => {
  it('füllt die Namensfelder je Sprache vor und erkennt den fehlenden Namen', () => {
    expect(defaultText(de)).toMatchObject({ recipient: 'Für ', sender: 'Dein ' });
    expect(nameMissing('Für ', de.to)).toBe(true);
    expect(nameMissing('Für', de.to)).toBe(true);
    expect(nameMissing('Für Rita', de.to)).toBe(false);
  });

  it('bringt Vorbelegungen ohne Namen nicht auf die Karte', () => {
    expect(cardText(defaultText(de), de)).toMatchObject({ recipient: '', sender: '' });
    const text = { ...defaultText(de), recipient: 'Für Rita', message: '', sender: 'Marc' };
    expect(cardText(text, de)).toEqual(text);
  });

  it('lässt geleerte Felder beim Sprachwechsel leer', () => {
    const text = { ...defaultText(de), recipient: '', message: '', sender: '' };
    expect(translateDefaults(text, de, en)).toEqual(text);
  });

  it('übersetzt Vorbelegung und Textbaustein, aber keinen eigenen Text', () => {
    const text = { ...defaultText(de), recipient: 'Für Rita', message: de.templates.winterwald.messages[2] };
    expect(translateDefaults(text, de, hu)).toMatchObject({
      recipient: 'Rita részére',
      message: hu.templates.winterwald.messages[2],
      sender: 'Szeretettel, ',
    });
    expect(translateDefaults(translateDefaults(text, de, hu), hu, de)).toEqual(text);

    const own = { ...text, recipient: 'Liebe Rita', message: 'Eigenes', sender: 'Marc' };
    expect(translateDefaults(own, de, en)).toEqual(own);
  });
});
