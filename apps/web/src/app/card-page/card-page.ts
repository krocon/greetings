import { Component, computed, effect, inject, input, RESPONSE_INIT } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CardResult } from '../card-api';
import { CardView } from '../card-view/card-view';
import { Playback } from '../card-view/playback';
import { I18n } from '../i18n/i18n';
import { LanguagePicker } from '../i18n/language-picker';
import { Page, PageMeta, pageTexts } from '../page-meta';
import { Share } from '../share/share';
import { VideoExport } from '../video-export/video-export';

const HTTP_STATUS = { ok: 200, missing: 404, error: 503 };

@Component({
  selector: 'app-card-page',
  imports: [CardView, LanguagePicker, Playback, RouterLink, Share, VideoExport],
  template: `
    @let current = result();
    @if (current.status === 'ok') {
      <main class="stage">
        <app-card-view
          #view
          class="full"
          [autoplay]="true"
          [template]="current.card.template"
          [recipient]="current.card.recipient"
          [message]="current.card.message"
          [sender]="current.card.sender"
          [year]="current.card.year"
        />
        <app-playback class="compact" [card]="view" />
      </main>
      <footer>
        <app-share [slug]="current.card.slug" />
        <app-video-export [card]="current.card" />
        <div class="end">
          <a class="button primary" routerLink="/">{{ texts().create }}</a>
          <app-language-picker />
        </div>
      </footer>
    } @else {
      <main class="notice">
        <h1>{{ notice().title }}</h1>
        <p>{{ notice().description }}</p>
        @if (current.status === 'error') {
          <button type="button" class="button primary" (click)="reload()">{{ texts().reload }}</button>
        } @else {
          <a class="button primary" routerLink="/">{{ texts().create }}</a>
        }
        <app-language-picker />
      </main>
    }
  `,
  styles: `
    .stage { position: relative; }
    .stage app-playback {
      position: absolute;
      right: max(0.75rem, env(safe-area-inset-right));
      bottom: 0.75rem;
    }
    footer {
      display: grid; gap: 2rem clamp(2rem, 6vw, 5rem);
      max-width: 72rem; margin: 0 auto; padding: clamp(2rem, 5vw, 4rem) var(--gutter);
    }
    .end {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1rem;
      padding-top: 1.75rem; border-top: 1px solid var(--rule);
    }
    @media (min-width: 48rem) {
      footer { grid-template-columns: 1fr 1fr; }
      .end { grid-column: 1 / -1; }
    }
    .notice {
      display: grid; align-content: center; justify-items: start; gap: 1.25rem;
      min-height: 100svh; max-width: 38rem; margin: 0 auto; padding: 3rem var(--gutter);
    }
    h1 { color: var(--cream); font: 700 clamp(2rem, 1.5rem + 2.5vw, 3rem) / 1.1 var(--font-story); text-wrap: balance; }
  `,
})
export class CardPage {
  readonly result = input.required<CardResult>();
  protected readonly texts = inject(I18n).texts;

  private readonly page = computed<Page>(() => {
    const { status } = this.result();
    return status === 'ok' ? 'card' : status;
  });
  protected readonly notice = computed(() => pageTexts(this.page(), this.texts()));

  constructor() {
    const meta = inject(PageMeta);
    const response = inject(RESPONSE_INIT, { optional: true });
    effect(() => {
      const result = this.result();
      const card = result.status === 'ok' ? result.card : undefined;
      meta.set({ page: this.page(), template: card?.template ?? 'winterwald', year: card?.year });
      if (response) response.status = HTTP_STATUS[result.status];
    });
  }

  protected reload() {
    location.reload();
  }
}
