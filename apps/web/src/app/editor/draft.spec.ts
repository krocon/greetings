import { Draft, parseDraft } from './draft';

const text = { template: 'mondnacht', recipient: '', message: 'Hallo', sender: 'Dein Marc' } as const;
const draft: Draft = {
  language: 'de',
  text,
  ownMessage: 'Hallo',
  filter: 'christmas',
  saved: { ...text, slug: 'abc-_1', year: 2027 },
};

describe('Gemerkter Editor', () => {
  it('stellt alles wieder her, auch leere Felder', () => {
    expect(parseDraft(JSON.stringify(draft))).toEqual(draft);
  });

  it('verwirft beschädigte Daten und unbekannte Vorlagen', () => {
    for (const json of [null, '', '{', 'null', '3', '[]', '{}']) expect(parseDraft(json)).toBeNull();
    expect(parseDraft(JSON.stringify({ ...draft, text: { ...text, template: 'gibtsnicht' } }))).toBeNull();
    expect(parseDraft(JSON.stringify({ ...draft, text: { ...text, sender: 5 } }))).toBeNull();
    expect(parseDraft(JSON.stringify({ ...draft, language: 'xx' }))).toBeNull();
  });

  it('lässt nur weg, was allein nicht stimmt, und kürzt zu lange Texte', () => {
    const changed = { ...draft, filter: 'x', saved: { ...draft.saved, slug: '../x' }, text: { ...text, recipient: 'a'.repeat(99) } };
    expect(parseDraft(JSON.stringify(changed))).toEqual({
      ...draft,
      filter: null,
      saved: null,
      text: { ...text, recipient: 'a'.repeat(80) },
    });
  });
});
