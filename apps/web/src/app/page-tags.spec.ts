import de from './i18n/texts/de';
import fr from './i18n/texts/fr';
import { pageTags } from './page-tags';

const german = { language: 'de', texts: de } as const;

describe('Kopfangaben einer Seite', () => {
  it('beschreibt eine Karte mit festen Texten und dem Vorschaubild ihrer Vorlage', () => {
    const tags = pageTags({
      page: 'card',
      template: 'mondnacht',
      own: de,
      shared: german,
      base: 'https://karten.example',
      path: '/karte/abc?lang=de',
    });
    expect(tags.title).toBe('Eine Karte für dich');
    expect(tags.meta).toEqual({
      description: de.cardDescription,
      robots: 'noindex',
      'twitter:card': 'summary_large_image',
    });
    expect(tags.og).toEqual({
      'og:type': 'website',
      'og:site_name': 'Winterpost',
      'og:locale': 'de_DE',
      'og:title': 'Eine Karte für dich',
      'og:description': de.cardDescription,
      'og:url': 'https://karten.example/karte/abc?lang=de',
      'og:image': 'https://karten.example/vorschau-mondnacht.jpg',
      'og:image:type': 'image/jpeg',
      'og:image:width': '1200',
      'og:image:height': '630',
      'og:image:alt': de.templates.mondnacht.alt,
    });
  });

  it('nimmt für die Link-Vorschau die Sprache, in der geteilt wurde', () => {
    const tags = pageTags({
      page: 'card',
      template: 'winterwald',
      own: de,
      shared: { language: 'fr', texts: fr },
      base: 'https://karten.example',
      path: '/karte/abc?lang=fr',
    });
    expect(tags.title).toBe(de.cardTitle);
    expect(tags.og['og:title']).toBe(fr.cardTitle);
    expect(tags.og['og:locale']).toBe('fr_FR');
    expect(tags.og['og:image:alt']).toBe(fr.templates.winterwald.alt);
  });

  it('zeigt bei Vorlagen mit Jahreszahl das Bild des Jahres', () => {
    const tags = pageTags({ page: 'card', template: 'grandhotel', year: 2028, own: de, shared: german, base: 'https://k.example', path: '/' });
    expect(tags.og['og:image']).toBe('https://k.example/vorschau-grandhotel-2028.jpg');
  });

  it('lässt nur den Editor in Suchmaschinen', () => {
    const tags = pageTags({ page: 'editor', template: 'winterwald', own: de, shared: german, base: 'https://k.example', path: '/' });
    expect(tags.title).toBe(`Winterpost: ${de.siteTitle}`);
    expect(tags.meta['robots']).toBe('index, follow');
    expect(tags.og['og:url']).toBe('https://k.example/');
  });

  it('schreibt ohne bekannte Adresse Pfade ab der Wurzel', () => {
    const tags = pageTags({ page: 'editor', template: 'winterwald', own: de, shared: german, path: '/' });
    expect(tags.og['og:url']).toBe('/');
    expect(tags.og['og:image']).toBe('/vorschau-winterwald.jpg');
  });
});
