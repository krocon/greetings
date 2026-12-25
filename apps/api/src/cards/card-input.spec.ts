import { describe, expect, it } from 'vitest';
import { CARD_LIMITS, CARD_TEMPLATES, parseCardInput } from './card-input.js';

const valid = { recipient: 'Frieda', message: 'Frohe Weihnachten!', sender: 'Jonte' };
const parsed = { ...valid, template: 'winterwald' };

describe('parseCardInput', () => {
  it('übernimmt nur die bekannten Felder', () => {
    expect(parseCardInput({ ...valid, slug: 'selbst-gewaehlt' })).toEqual(parsed);
  });

  it('lässt HTML als reinen Text unverändert', () => {
    const message = '<script>alert(1)</script>';
    expect(parseCardInput({ ...valid, message }).message).toBe(message);
  });

  it('erlaubt leere Felder', () => {
    const empty = { recipient: '', message: '', sender: '', template: 'winterwald' };
    expect(parseCardInput({ ...valid, recipient: '  ', message: '\n', sender: '' })).toEqual(empty);
  });

  it('entfernt Steuerzeichen und vereinheitlicht Zeilenumbrüche', () => {
    expect(parseCardInput({ ...valid, message: ' a\r\nb\u0000 ' }).message).toBe('a\nb');
    expect(parseCardInput({ ...valid, recipient: 'Oma\nInge' }).recipient).toBe('Oma Inge');
  });

  it.each(['recipient', 'message', 'sender'] as const)('prüft die Länge von %s', (field) => {
    const max = CARD_LIMITS[field];
    expect(parseCardInput({ ...valid, [field]: 'x'.repeat(max) })[field]).toHaveLength(max);
    expect(() => parseCardInput({ ...valid, [field]: 'x'.repeat(max + 1) })).toThrow('höchstens');
  });

  it('nimmt den Winterwald, wenn keine Vorlage angegeben ist', () => {
    expect(parseCardInput(valid).template).toBe('winterwald');
  });

  it.each(CARD_TEMPLATES)('übernimmt die Vorlage %s', (template) => {
    expect(parseCardInput({ ...valid, template }).template).toBe(template);
  });

  it.each(['mond', '', 'Alpendorf', 5, null, ['alpendorf']])('lehnt die unbekannte Vorlage %j ab', (template) => {
    expect(() => parseCardInput({ ...valid, template })).toThrow('Kartenvorlage');
  });

  it.each([undefined, null, 'text', [], {}, { ...valid, message: 5 }])(
    'lehnt ungültigen Inhalt ab: %j',
    (body) => {
      expect(() => parseCardInput(body)).toThrow('fehlt');
    },
  );
});
