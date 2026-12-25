import { Component, inject } from '@angular/core';
import { I18n } from './i18n';
import { Language, LANGUAGE_CODES, LANGUAGES } from './languages';

@Component({
  selector: 'app-language-picker',
  template: `
    <svg viewBox="0 0 20 20" aria-hidden="true">
      <circle cx="10" cy="10" r="7.5" />
      <ellipse cx="10" cy="10" rx="3.4" ry="7.5" />
      <path d="M2.9 7.5H17.1M2.9 12.5H17.1" />
    </svg>
    <select [attr.aria-label]="i18n.texts().language" (change)="choose($event)">
      @for (code of codes; track code) {
        <option [value]="code" [attr.lang]="code" [selected]="code === i18n.language()">
          {{ languages[code].name }}
        </option>
      }
    </select>
    <svg class="arrow" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 8L10 13L15 8" /></svg>
  `,
  styles: `
    :host { position: relative; display: inline-flex; min-width: 0; align-items: center; color: var(--snow); }
    select {
      appearance: none; min-width: 0; max-width: min(13rem, 48vw); field-sizing: content; min-height: 2.75rem; padding: 0 2.3rem 0 2.5rem;
      border: 1px solid var(--line); border-radius: 1.4rem; background: var(--glass);
      color: inherit; font: 700 1rem/1.2 var(--font-ui); text-overflow: ellipsis; cursor: pointer;
    }
    select:hover { border-color: var(--snow); }
    option { background: var(--panel); color: var(--snow); }
    svg {
      position: absolute; left: 0.8rem; width: 1.2rem; height: 1.2rem; pointer-events: none;
      fill: none; stroke: currentColor; stroke-width: 1.5;
    }
    .arrow { right: 0.8rem; left: auto; width: 1rem; height: 1rem; stroke-width: 2; }
  `,
})
export class LanguagePicker {
  protected readonly i18n = inject(I18n);
  protected readonly codes = LANGUAGE_CODES;
  protected readonly languages = LANGUAGES;

  protected choose(event: Event) {
    const select = event.target as HTMLSelectElement;
    this.i18n.choose(select.value as Language).catch(() => {
      // Ohne Verbindung bleibt die bisherige Sprache stehen.
      select.value = this.i18n.language();
    });
  }
}
