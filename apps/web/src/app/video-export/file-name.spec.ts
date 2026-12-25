import { NamePattern } from '../i18n/texts';
import { videoFileName } from './file-name';

const de: NamePattern = ['Für ', ''];

describe('videoFileName', () => {
  it.each([
    ['Blumenwalzer', 'Für Rita', 'winterpost-blumenwalzer-rita.mp4'],
    ['Tangled lights', 'Dear Melanie', 'winterpost-tangled-lights-dear-melanie.mp4'],
    ['Schnee-Engel', 'Liebe Rita!', 'winterpost-schnee-engel-liebe-rita.mp4'],
    ['Winterwald', 'Für Oma & Opa / Müller', 'winterpost-winterwald-oma-opa-müller.mp4'],
    ['Зимний лес', 'Для Анны', 'winterpost-зимний-лес-для-анны.mp4'],
    ['Winterwald', '../..\\x', 'winterpost-winterwald-x.mp4'],
    ['Winterwald', ' ', 'winterpost-winterwald.mp4'],
    ['Winterwald', '🎄', 'winterpost-winterwald.mp4'],
  ])('%s, %s', (card, recipient, expected) => {
    expect(videoFileName(card, recipient, [de])).toBe(expected);
  });

  it('entfernt auch nachgestellte Vorbelegungen', () => {
    expect(videoFileName('Erdő', 'Anna részére', [de, ['', ' részére']])).toBe('winterpost-erdő-anna.mp4');
  });
});
