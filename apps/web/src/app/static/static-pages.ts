import { Language, LANGUAGES } from '../i18n/languages';
import { PageTags, pageTags } from '../page-tags';

/**
 * Die fertigen Seiten der statischen Fassung. Messenger und Suchmaschinen lesen nur die Datei, die der
 * Server ausliefert, und führen kein JavaScript aus: Titel, Beschreibung und Vorschaubild des Portals
 * müssen deshalb schon in der Startseite stehen. Dieselbe Seite liegt als 404.html daneben, die ein
 * Webspace bei unbekannten Adressen ausliefert. Die App führt von dort zum Editor.
 * Diese Datei läuft beim Bauen in Node (tools/static-site/pages.mjs) und kommt ohne Angular aus.
 */

/** Sprache der fertigen Seiten. Der Browser stellt danach auf die eigene um. */
const SITE_LANGUAGE: Language = 'de';

export interface StaticPage {
  /** Datei im Ausgabeordner */
  file: string;
  language: Language;
  tags: PageTags;
}

/** base: öffentliche Adresse des Portals, falls bekannt. */
export async function staticPages(base: string | undefined): Promise<StaticPage[]> {
  const texts = (await LANGUAGES[SITE_LANGUAGE].load()).default;
  const tags = pageTags({
    page: 'editor',
    template: 'winterwald',
    own: texts,
    shared: { language: SITE_LANGUAGE, texts },
    base,
    path: '/',
  });
  return ['index.html', '404.html'].map((file) => ({ file, language: SITE_LANGUAGE, tags }));
}

/** Die gebaute Startseite mit den Kopfangaben einer Seite. */
export function pageHtml(index: string, page: Pick<StaticPage, 'language' | 'tags'>): string {
  const { title, meta, og } = page.tags;
  const head = [
    `<title>${escape(title)}</title>`,
    ...Object.entries(meta).map(([name, content]) => `<meta name="${escape(name)}" content="${escape(content)}">`),
    ...Object.entries(og).map(([property, content]) => `<meta property="${escape(property)}" content="${escape(content)}">`),
  ];
  const indent = /\n([ \t]*)<title>/.exec(index)?.[1] ?? '';
  return index
    // Läuft das Werkzeug ein zweites Mal über denselben Ordner, stehen die Angaben schon in der Startseite.
    .replace(/[ \t]*<meta (?:name|property)="([^"]*)" content="[^"]*">\n?/g, (tag, key: string) =>
      Object.hasOwn(meta, key) || Object.hasOwn(og, key) ? '' : tag,
    )
    .replace(/<html lang="[^"]*"/, () => `<html lang="${escape(page.language)}"`)
    .replace(/<title>[^<]*<\/title>/, () => head.join(`\n${indent}`));
}

function escape(text: string): string {
  return text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}
