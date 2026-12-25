import { CardTemplate } from './card-template';
import { previewPicture } from './card-year';
import { Language, LANGUAGES } from './i18n/languages';
import { Texts } from './i18n/texts';

/**
 * Kopfangaben einer Seite (Titel, Beschreibung, Open Graph) als reine Daten. page-meta.ts schreibt sie
 * in die laufende Seite, die statische Fassung beim Bauen in ihre Startseite (static/static-pages.ts).
 * Diese Datei kommt deshalb ohne Angular aus.
 */
export type Page = 'editor' | 'card' | 'missing' | 'error';

/** Titel und Beschreibung je Seite. Bekommt bewusst nur feste Texte und nie die Inhalte einer Karte. */
export function pageTexts(page: Page, texts: Texts): { title: string; description: string } {
  switch (page) {
    case 'editor':
      return {
        title: `Winterpost: ${texts.siteTitle}`,
        description: texts.templates.winterwald.description,
      };
    case 'card':
      return { title: texts.cardTitle, description: texts.cardDescription };
    case 'missing':
      return { title: texts.missingTitle, description: texts.missingText };
    case 'error':
      return { title: texts.errorTitle, description: texts.errorText };
  }
}

export interface PageTags {
  title: string;
  /** <meta name="…">, in dieser Reihenfolge */
  meta: Record<string, string>;
  /** <meta property="…">, in dieser Reihenfolge */
  og: Record<string, string>;
}

export function pageTags(from: {
  page: Page;
  template: CardTemplate;
  /** Jahr einer gespeicherten Karte. Vorlagen mit Jahreszahl zeigen es auch im Vorschaubild. */
  year?: number;
  /** Texte in der Sprache der Oberfläche */
  own: Texts;
  /** Sprache, in der die Karte geteilt wurde: Sie gilt für die Link-Vorschau. */
  shared: { language: Language; texts: Texts };
  /** Öffentliche Adresse des Portals. Ohne sie bleiben die Adressen Pfade ab der Wurzel. */
  base?: string;
  /** Pfad der Seite, mit "?lang=", falls vorhanden */
  path: string;
}): PageTags {
  const { page, template, base } = from;
  const absolute = (path: string) => (base ? new URL(path, base).href : path);
  const own = pageTexts(page, from.own);
  const shared = pageTexts(page, from.shared.texts);
  return {
    title: own.title,
    meta: {
      description: own.description,
      // Kartenseiten sind nur über ihren Link gedacht und sollen nicht in Suchmaschinen landen.
      robots: page === 'editor' ? 'index, follow' : 'noindex',
      'twitter:card': 'summary_large_image',
    },
    og: {
      'og:type': 'website',
      'og:site_name': 'Winterpost',
      'og:locale': LANGUAGES[from.shared.language].locale,
      'og:title': shared.title,
      'og:description': shared.description,
      'og:url': absolute(from.path),
      'og:image': absolute(previewPicture(template, from.year)),
      'og:image:type': 'image/jpeg',
      'og:image:width': '1200',
      'og:image:height': '630',
      'og:image:alt': from.shared.texts.templates[template].alt,
    },
  };
}
