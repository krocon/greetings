import { Component, computed, DOCUMENT, ElementRef, inject, input, signal, viewChild } from '@angular/core';
import { I18n } from '../i18n/i18n';

export function whatsAppUrl(text: string, cardUrl: string): string {
  return `https://wa.me/?text=${encodeURIComponent(`${text} ${cardUrl}`)}`;
}

@Component({
  selector: 'app-share',
  template: `
    <label for="card-link">{{ texts().link }}</label>
    <input #link id="card-link" type="text" readonly [value]="url()" (focus)="link.select()" />
    <div class="actions">
      <button type="button" class="button" (click)="copy()">{{ texts().copy }}</button>
      <a class="button" [href]="whatsApp()" target="_blank" rel="noopener noreferrer">
        {{ texts().whatsApp }}
      </a>
    </div>
    <p class="note" role="status">
      @switch (note()) {
        @case ('copied') { {{ texts().copied }} }
        @case ('failed') { {{ texts().copyFailed }} }
      }
    </p>
  `,
  styles: `
    :host { display: block; min-width: 0; }
    label { display: block; margin-bottom: 0.4rem; font-weight: 700; }
    input { margin-bottom: 0.75rem; text-overflow: ellipsis; }
    .actions { display: flex; flex-wrap: wrap; gap: 0.6rem; }
    .actions > * { flex: 1 1 11rem; }
    .note { min-height: 1.5em; margin-top: 0.4rem; }
  `,
})
export class Share {
  readonly slug = input.required<string>();

  private readonly i18n = inject(I18n);
  private readonly document = inject(DOCUMENT);
  private readonly linkField = viewChild.required<ElementRef<HTMLInputElement>>('link');

  protected readonly texts = this.i18n.texts;
  /** Die Sprache im Link gilt für die Vorschau in Messengern, nicht für die Empfänger. */
  protected readonly url = computed(
    () => new URL(`/karte/${this.slug()}?lang=${this.i18n.language()}`, this.document.location.origin).href,
  );
  protected readonly whatsApp = computed(() => whatsAppUrl(this.texts().whatsAppText, this.url()));
  protected readonly note = signal<'' | 'copied' | 'failed'>('');

  protected async copy() {
    try {
      await navigator.clipboard.writeText(this.url());
      this.note.set('copied');
    } catch {
      this.linkField().nativeElement.select();
      this.note.set('failed');
    }
  }
}
