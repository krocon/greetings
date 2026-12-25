import { DOCUMENT, inject, Injectable, InjectionToken, REQUEST } from '@angular/core';
import { Meta, Title } from '@angular/platform-browser';
import { Router } from '@angular/router';
import { CardTemplate } from './card-template';
import { I18n } from './i18n/i18n';
import { Page, pageTags } from './page-tags';

export type { Page } from './page-tags';
export { pageTexts } from './page-tags';

export const PUBLIC_BASE_URL = new InjectionToken<string | undefined>('PUBLIC_BASE_URL', {
  factory: () => undefined,
});

@Injectable({ providedIn: 'root' })
export class PageMeta {
  private readonly title = inject(Title);
  private readonly meta = inject(Meta);
  private readonly document = inject(DOCUMENT);
  private readonly request = inject(REQUEST, { optional: true });
  private readonly publicBaseUrl = inject(PUBLIC_BASE_URL);
  private readonly router = inject(Router);
  private readonly i18n = inject(I18n);

  /** year: Jahr einer gespeicherten Karte. Vorlagen mit Jahreszahl zeigen es auch im Vorschaubild. */
  set({ page, template, year }: { page: Page; template: CardTemplate; year?: number }) {
    const tags = pageTags({
      page,
      template,
      year,
      own: this.i18n.texts(),
      shared: this.i18n.shared(),
      base: this.publicBaseUrl ?? this.request?.url ?? this.document.location.origin,
      path: this.router.url,
    });
    this.title.setTitle(tags.title);
    for (const [name, content] of Object.entries(tags.meta)) {
      this.meta.updateTag({ name, content });
    }
    for (const [property, content] of Object.entries(tags.og)) {
      this.meta.updateTag({ property, content });
    }
  }
}
