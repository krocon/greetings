import { chooseLanguage, Language } from '../i18n/languages';

/**
 * Ohne Server wählt der Browser die Sprache selbst, nach derselben Regel: eigene Auswahl (Cookie),
 * dann die Sprachen des Browsers in ihrer Reihenfolge.
 */
export function browserLanguage(document: Document): Language {
  return chooseLanguage({
    cookie: document.cookie,
    acceptLanguage: document.defaultView?.navigator.languages?.join(','),
  });
}
