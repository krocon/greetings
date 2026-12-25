import type { Texts } from './texts';

interface LanguageInfo {
  /** Eigenname, so wie er in der Auswahl steht. */
  name: string;
  /** Kennung für Open Graph. */
  locale: string;
  load: () => Promise<{ default: Texts }>;
}

export const LANGUAGES = {
  bs: { name: 'Bosanski', locale: 'bs_BA', load: () => import('./texts/bs') },
  ca: { name: 'Català', locale: 'ca_ES', load: () => import('./texts/ca') },
  cs: { name: 'Čeština', locale: 'cs_CZ', load: () => import('./texts/cs') },
  cnr: { name: 'Crnogorski', locale: 'sr_ME', load: () => import('./texts/cnr') },
  cy: { name: 'Cymraeg', locale: 'cy_GB', load: () => import('./texts/cy') },
  da: { name: 'Dansk', locale: 'da_DK', load: () => import('./texts/da') },
  de: { name: 'Deutsch', locale: 'de_DE', load: () => import('./texts/de') },
  et: { name: 'Eesti', locale: 'et_EE', load: () => import('./texts/et') },
  en: { name: 'English', locale: 'en_GB', load: () => import('./texts/en') },
  es: { name: 'Español', locale: 'es_ES', load: () => import('./texts/es') },
  eu: { name: 'Euskara', locale: 'eu_ES', load: () => import('./texts/eu') },
  fr: { name: 'Français', locale: 'fr_FR', load: () => import('./texts/fr') },
  ga: { name: 'Gaeilge', locale: 'ga_IE', load: () => import('./texts/ga') },
  gl: { name: 'Galego', locale: 'gl_ES', load: () => import('./texts/gl') },
  hr: { name: 'Hrvatski', locale: 'hr_HR', load: () => import('./texts/hr') },
  is: { name: 'Íslenska', locale: 'is_IS', load: () => import('./texts/is') },
  it: { name: 'Italiano', locale: 'it_IT', load: () => import('./texts/it') },
  lv: { name: 'Latviešu', locale: 'lv_LV', load: () => import('./texts/lv') },
  lb: { name: 'Lëtzebuergesch', locale: 'lb_LU', load: () => import('./texts/lb') },
  lt: { name: 'Lietuvių', locale: 'lt_LT', load: () => import('./texts/lt') },
  hu: { name: 'Magyar', locale: 'hu_HU', load: () => import('./texts/hu') },
  mt: { name: 'Malti', locale: 'mt_MT', load: () => import('./texts/mt') },
  nl: { name: 'Nederlands', locale: 'nl_NL', load: () => import('./texts/nl') },
  nb: { name: 'Norsk', locale: 'nb_NO', load: () => import('./texts/nb') },
  pl: { name: 'Polski', locale: 'pl_PL', load: () => import('./texts/pl') },
  pt: { name: 'Português', locale: 'pt_PT', load: () => import('./texts/pt') },
  ro: { name: 'Română', locale: 'ro_RO', load: () => import('./texts/ro') },
  sq: { name: 'Shqip', locale: 'sq_AL', load: () => import('./texts/sq') },
  sk: { name: 'Slovenčina', locale: 'sk_SK', load: () => import('./texts/sk') },
  sl: { name: 'Slovenščina', locale: 'sl_SI', load: () => import('./texts/sl') },
  'sr-Latn': { name: 'Srpski', locale: 'sr_RS', load: () => import('./texts/sr-Latn') },
  fi: { name: 'Suomi', locale: 'fi_FI', load: () => import('./texts/fi') },
  sv: { name: 'Svenska', locale: 'sv_SE', load: () => import('./texts/sv') },
  tr: { name: 'Türkçe', locale: 'tr_TR', load: () => import('./texts/tr') },
  el: { name: 'Ελληνικά', locale: 'el_GR', load: () => import('./texts/el') },
  be: { name: 'Беларуская', locale: 'be_BY', load: () => import('./texts/be') },
  bg: { name: 'Български', locale: 'bg_BG', load: () => import('./texts/bg') },
  mk: { name: 'Македонски', locale: 'mk_MK', load: () => import('./texts/mk') },
  ru: { name: 'Русский', locale: 'ru_RU', load: () => import('./texts/ru') },
  sr: { name: 'Српски', locale: 'sr_RS', load: () => import('./texts/sr') },
  uk: { name: 'Українська', locale: 'uk_UA', load: () => import('./texts/uk') },
} satisfies Record<string, LanguageInfo>;

export type Language = keyof typeof LANGUAGES;
export const LANGUAGE_CODES = Object.keys(LANGUAGES) as Language[];

/** Browserkennungen, die unter einem anderen Namen geführt werden. */
const ALIASES = new Map<string, Language>([
  ['no', 'nb'],
  ['nn', 'nb'],
  ['mo', 'ro'],
  ['sh', 'sr-Latn'],
  ['sr-me', 'cnr'],
  ['sr-latn-me', 'cnr'],
  ['sr-cyrl-me', 'cnr'],
]);

/** Findet zu einer Kennung wie "de-AT" oder "sr-Latn-RS" die passende Sprache. */
export function matchLanguage(tag: string | null | undefined): Language | undefined {
  const parts = (tag ?? '').trim().toLowerCase().replaceAll('_', '-').split('-');
  for (; parts.length; parts.pop()) {
    const part = parts.join('-');
    const match = ALIASES.get(part) ?? LANGUAGE_CODES.find((code) => code.toLowerCase() === part);
    if (match) return match;
  }
  return undefined;
}

/** Wählt die Sprache: eigene Auswahl, dann Browsersprachen nach Vorliebe, dann die des Links. */
export function chooseLanguage(from: {
  cookie?: string | null;
  acceptLanguage?: string | null;
  link?: string | null;
}): Language {
  const chosen = /(?:^|;\s*)lang=([\w-]+)/.exec(from.cookie ?? '')?.[1];
  const preferred = (from.acceptLanguage ?? '')
    .split(',')
    .map((entry) => {
      const [tag, ...params] = entry.split(';');
      const quality = params.find((param) => param.trim().startsWith('q='));
      return { tag, quality: quality ? Number(quality.trim().slice(2)) || 0 : 1 };
    })
    .filter(({ tag, quality }) => tag.trim() && quality > 0)
    .sort((a, b) => b.quality - a.quality)
    .map(({ tag }) => tag);
  for (const tag of [chosen, ...preferred, from.link]) {
    const match = matchLanguage(tag);
    if (match) return match;
  }
  // Wer eine hier fehlende Sprache spricht, kommt mit Englisch meist weiter.
  return preferred.length ? 'en' : 'de';
}
