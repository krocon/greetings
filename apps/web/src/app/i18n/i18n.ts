import { computed, DOCUMENT, inject, Injectable, REQUEST, signal } from '@angular/core';
import { chooseLanguage, Language, LANGUAGES, matchLanguage } from './languages';
import type { Texts } from './texts';

const ONE_YEAR = 60 * 60 * 24 * 365;

/**
 * Sprache der Oberfläche. Der Server wählt sie anhand von Cookie und Accept-Language und schreibt
 * sie in <html lang>. Der Browser übernimmt sie von dort, damit die Hydrierung dieselben Texte sieht.
 */
@Injectable({ providedIn: 'root' })
export class I18n {
  private readonly document = inject(DOCUMENT);
  private readonly request = inject(REQUEST, { optional: true });
  private readonly loaded = signal<{ language: Language; texts: Texts } | null>(null);
  private readonly linkLoaded = signal<{ language: Language; texts: Texts } | null>(null);
  private wanted?: Language;

  private readonly current = computed(() => {
    const loaded = this.loaded();
    if (!loaded) throw new Error('I18n.init() muss vor der ersten Anzeige laufen.');
    return loaded;
  });
  readonly language = computed(() => this.current().language);
  readonly texts = computed(() => this.current().texts);
  /** Für die Link-Vorschau: Sprache, in der die Karte geteilt wurde. Abrufdienste haben keine eigene. */
  readonly shared = computed(() => this.linkLoaded() ?? this.current());

  async init() {
    const url = this.request?.url ?? this.document.location.href;
    const link = matchLanguage(new URL(url).searchParams.get('lang'));
    const language = this.request
      ? chooseLanguage({
          cookie: this.request.headers.get('cookie'),
          acceptLanguage: this.request.headers.get('accept-language'),
          link,
        })
      : (matchLanguage(this.document.documentElement.lang) ?? 'de');
    await this.show(language);
    if (link && link !== language) {
      this.linkLoaded.set({ language: link, texts: (await LANGUAGES[link].load()).default });
    }
  }

  /** Wechselt die Sprache und merkt sich die Auswahl. */
  async choose(language: Language) {
    this.document.cookie = `lang=${language}; path=/; max-age=${ONE_YEAR}; samesite=lax`;
    await this.show(language);
  }

  private async show(language: Language) {
    this.wanted = language;
    const { default: texts } = await LANGUAGES[language].load();
    // Bei schnellem Wechsel gewinnt die letzte Auswahl.
    if (this.wanted !== language) return;
    this.loaded.set({ language, texts });
    this.document.documentElement.lang = language;
  }
}
