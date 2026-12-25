import { setAssetRoot } from '../asset-url';
import de from '../i18n/texts/de';
import { pageHtml, staticPages } from './static-pages';

const INDEX = `<!doctype html>
<html lang="de" data-farben="himmel">
  <head>
    <meta charset="utf-8">
    <title>Winterpost</title>
    <base href="./">
    <meta name="viewport" content="width=device-width, initial-scale=1">
  </head>
  <body><app-root></app-root><script src="main-ABC.js" type="module"></script></body>
</html>`;

describe('Fertige Seiten der statischen Fassung', () => {
  afterEach(() => setAssetRoot('/'));

  it('sind die Startseite und dieselbe Seite für unbekannte Adressen', async () => {
    const pages = await staticPages('https://karten.example');
    expect(pages.map(({ file }) => file)).toEqual(['index.html', '404.html']);
    expect(pages[1].tags).toEqual(pages[0].tags);
  });

  it('tragen Titel, Beschreibung und Vorschaubild des Portals mit vollständiger Adresse', async () => {
    const [{ language, tags }] = await staticPages('https://karten.example');
    expect(language).toBe('de');
    expect(tags.title).toBe(`Winterpost: ${de.siteTitle}`);
    expect(tags.meta['robots']).toBe('index, follow');
    expect(tags.og['og:url']).toBe('https://karten.example/');
    expect(tags.og['og:image']).toBe('https://karten.example/vorschau-winterwald.jpg');
  });

  it('nehmen den Ordner aus der öffentlichen Adresse, mit oder ohne "/" am Ende', async () => {
    for (const base of ['https://krocon.example/cards/', 'https://krocon.example/cards']) {
      const [{ tags }] = await staticPages(base);
      expect(tags.og['og:url']).toBe('https://krocon.example/cards/');
      expect(tags.og['og:image']).toBe('https://krocon.example/cards/vorschau-winterwald.jpg');
    }
  });

  it('schreiben ohne bekannte Adresse Pfade ab dem eigenen Ordner, damit die Fassung überall liegen kann', async () => {
    const [{ tags }] = await staticPages(undefined);
    expect(tags.og['og:url']).toBe('./');
    expect(tags.og['og:image']).toBe('vorschau-winterwald.jpg');
  });

  it('lassen die Startseite ihre Dateien im eigenen Ordner suchen', async () => {
    const [index] = await staticPages('https://krocon.example/cards/');
    expect(index.baseHref).toBeUndefined();
    expect(pageHtml(INDEX, index)).toContain('<base href="./">');
  });

  it('nennen der Seite für unbekannte Adressen den Ordner des Portals, weil sie unter fremden Adressen erscheint', async () => {
    const [, missing] = await staticPages('https://krocon.example/cards');
    expect(missing.baseHref).toBe('/cards/');
    const html = pageHtml(INDEX, missing);
    expect(html).toContain('<base href="/cards/">');
    expect(html.match(/<base /g)).toHaveLength(1);
    expect((await staticPages('https://karten.example'))[1].baseHref).toBe('/');
    expect((await staticPages(undefined))[1].baseHref).toBe('/');
  });

  it('setzt die Kopfangaben in die gebaute Startseite ein und lässt den Rest stehen', async () => {
    const [page] = await staticPages('https://karten.example');
    const html = pageHtml(INDEX, page);
    expect(html).toContain('<html lang="de" data-farben="himmel">');
    expect(html).toContain(`<title>${page.tags.title}</title>`);
    expect(html).toContain('<meta name="robots" content="index, follow">');
    expect(html).toContain('<meta property="og:image" content="https://karten.example/vorschau-winterwald.jpg">');
    expect(html).toContain('<base href="./">');
    expect(html).toContain('<meta name="viewport" content="width=device-width, initial-scale=1">');
    expect(html).toContain('<script src="main-ABC.js" type="module"></script>');
    expect(html.match(/<title>/g)).toHaveLength(1);
  });

  it('ersetzt Kopfangaben, die schon in der Startseite stehen, statt sie zu verdoppeln', async () => {
    const [page] = await staticPages('https://karten.example');
    const [other] = await staticPages(undefined);
    expect(pageHtml(pageHtml(INDEX, other), page)).toBe(pageHtml(INDEX, page));
  });

  it('maskiert Sonderzeichen in den Kopfangaben', () => {
    const tags = { title: 'A & B <c>', meta: { description: 'Sag "Hallo" & <b>' }, og: {} };
    const html = pageHtml(INDEX, { language: 'de', tags });
    expect(html).toContain('<title>A &amp; B &lt;c&gt;</title>');
    expect(html).toContain('<meta name="description" content="Sag &quot;Hallo&quot; &amp; &lt;b&gt;">');
  });
});
