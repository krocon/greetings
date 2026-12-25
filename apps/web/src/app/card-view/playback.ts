import { Component, inject, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { I18n } from '../i18n/i18n';
import { CardView } from './card-view';

/** Neustart, Anhalten und Ton als Glasknöpfe. Die Seite legt sie unten auf die Karte. */
@Component({
  selector: 'app-playback',
  imports: [RouterLink],
  template: `
    @let view = card();
    @if (!view.closed()) {
      <button type="button" class="motion" (click)="view.replay()">
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 3H6V17H3ZM17 3V17L7 10Z" /></svg>
        <span>{{ texts().replay }}</span>
      </button>
      <button type="button" class="motion" (click)="view.toggle()">
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path [attr.d]="view.paused() ? 'M5 3 17 10 5 17Z' : 'M5 3H8.5V17H5ZM11.5 3H15V17H11.5Z'" />
        </svg>
        <span>{{ view.paused() ? texts().resume : texts().pause }}</span>
      </button>
    }
    @if (view.hasMusic()) {
      <button type="button" (click)="view.toggleSound()">
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M2 7.5H5.5L10.5 3.5V16.5L5.5 12.5H2Z" />
          <path
            class="line"
            [attr.d]="view.sound() ? 'M13 7.2Q15 10 13 12.8M15.3 5Q19 10 15.3 15' : 'M13.2 7.5 18 12.5M18 7.5 13.2 12.5'"
          />
        </svg>
        <span>{{ view.sound() ? texts().soundOff : texts().soundOn }}</span>
      </button>
    }
    @if (slug(); as slug) {
      <a class="icon" [routerLink]="['/karte', slug]" [title]="texts().view" [attr.aria-label]="texts().view">
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path class="line" d="M12 3H17V8M17 3 11.5 8.5M8 17H3V12M3 17 8.5 11.5" />
        </svg>
      </a>
    }
  `,
  styles: `
    :host { display: flex; flex-wrap: wrap; gap: 0.5rem; }
    button, a {
      display: inline-flex; align-items: center; justify-content: center; gap: 0.55rem;
      min-height: 2.75rem; padding: 0.4rem 1rem; border: 1px solid #ffffff66; border-radius: 1.4rem;
      /* Klares Glas: Das Bild bleibt erkennbar. Leichte Abdunklung und der Schatten an der Schrift halten sie auch vor Schnee lesbar. */
      background: linear-gradient(#ffffff1f, #ffffff0a); color: #fff; font: 700 1rem/1.2 var(--font-ui); cursor: pointer;
      backdrop-filter: blur(3px) brightness(0.6) saturate(1.5);
      box-shadow: inset 0 1px 0 #ffffff80, 0 6px 18px #0000003d; text-shadow: 0 0 3px #000c, 0 1px 8px #000c;
    }
    :focus-visible { outline-color: #fff; }
    button:hover, a:hover { border-color: #fff; background: linear-gradient(#ffffff40, #ffffff24); }
    svg { filter: drop-shadow(0 0 2px #000b); flex: none; width: 1rem; height: 1rem; fill: currentColor; }
    .line { fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linecap: round; }

    .icon { width: 2.75rem; padding: 0; }
    .icon svg { width: 1.2rem; height: 1.2rem; }

    /* Auf der Vollbildkarte und auf schmalen Karten nur Symbole */
    :host(.compact) button { width: 2.75rem; padding: 0; }
    :host(.compact) span {
      position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);
    }
    :host(:not(.compact)) { container-type: inline-size; }
    @container (max-width: 30rem) {
      button { width: 2.75rem; padding: 0; }
      span { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
    }

    /* Ohne Film gibt es nichts anzuhalten, die Musik bleibt schaltbar. */
    @media (prefers-reduced-motion: reduce) { .motion { display: none; } }
  `,
})
export class Playback {
  readonly card = input.required<CardView>();
  /** Gespeicherte Karte: Dann führt ein Symbol zu ihrer Seite. */
  readonly slug = input<string>();
  protected readonly texts = inject(I18n).texts;
}
