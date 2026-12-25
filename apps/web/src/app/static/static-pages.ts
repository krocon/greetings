import { setAssetRoot } from '../asset-url';
import { Language, LANGUAGES } from '../i18n/languages';
import { PageTags, pageTags } from '../page-tags';

/**
 * Die fertigen Seiten der statischen Fassung. Messenger und Suchmaschinen lesen nur die Datei, die der
 * Server ausliefert, und führen kein JavaScript aus: Titel, Beschreibung und Vorschaubild des Portals
 * müssen deshalb schon in der Startseite stehen. Dieselbe Seite liegt als 404.html daneben, die manche
 * Webspaces bei unbekannten Adressen ausliefern. Die App führt von dort zum Editor.
 * Die Fassung darf in jedem Ordner liegen: Die Startseite sucht ihre Dateien neben sich (<base href="./">,
 * angular.json). 404.html erscheint unter fremden Adressen und braucht den Ordner deshalb ausgeschrieben.
 * Diese Datei läuft beim Bauen in Node (tools/static-site/pages.mjs) und kommt ohne Angular aus.
 */

/** Sprache der fertigen Seiten. Der Browser stellt danach auf die eigene um. */
const SITE_LANGUAGE: Language = 'de';

export interface StaticPage {
  /** Datei im Ausgabeordner */
  file: string;
  language: Language;
  tags: PageTags;
  /** Ordner, in dem die Seite ihre Dateien sucht. Ohne Angabe bleibt, was die gebaute Startseite nennt. */
  baseHref?: string;
}

/**
 * base: öffentliche Adresse des Portals samt Ordner, falls bekannt (https://krocon.example/cards/).
 * Ohne sie stehen die Adressen in den Kopfangaben ab dem Ordner der Seite.
 */
export async function staticPages(base: string | undefined): Promise<StaticPage[]> {
  const home = base && (base.endsWith('/') ? base : `${base}/`);
  const texts = (await LANGUAGES[SITE_LANGUAGE].load()).default;
  // Wie die App im Browser (app.config.static.ts): Dateien liegen neben der Startseite, nicht im Hauptverzeichnis.
  setAssetRoot('');
  const tags = pageTags({
    page: 'editor',
    template: 'winterwald',
    own: texts,
    shared: { language: SITE_LANGUAGE, texts },
    base: home,
    path: './',
  });
  return [
    { file: 'index.html', language: SITE_LANGUAGE, tags },
    { file: '404.html', language: SITE_LANGUAGE, tags, baseHref: home ? new URL(home).pathname : '/' },
  ];
}

/** Die gebaute Startseite mit den Kopfangaben einer Seite. */
export function pageHtml(index: string, page: Pick<StaticPage, 'language' | 'tags' | 'baseHref'>): string {
  const { title, meta, og } = page.tags;
  const { baseHref } = page;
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
    .replace(/<base href="[^"]*"/, (tag) => (baseHref === undefined ? tag : `<base href="${escape(baseHref)}"`))
    .replace(/<title>[^<]*<\/title>/, () => head.join(`\n${indent}`));
}

function escape(text: string): string {
  return text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}
