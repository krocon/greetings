import { afterNextRender, afterRenderEffect, Component, DestroyRef, effect, inject, input, signal, untracked } from '@angular/core';
import { CardText } from '../card';
import { I18n } from '../i18n/i18n';
import { videoFileName } from './file-name';
import { canExportSound, canExportVideo, VideoFormat } from './formats';
import { readVideoOptions, writeVideoOptions } from './video-options';

type State = 'checking' | 'unsupported' | 'ready' | 'rendering' | 'done' | 'failed';

@Component({
  selector: 'app-video-export',
  template: `
    @switch (state()) {
      @case ('checking') {}
      @case ('unsupported') {
        <p>{{ texts().videoUnsupported }}</p>
      }
      @default {
        <fieldset [disabled]="state() === 'rendering'">
          <legend>{{ texts().video }}</legend>
          @for (option of formats; track option.value) {
            <label>
              <input
                type="radio"
                name="video-format"
                [value]="option.value"
                [checked]="format() === option.value"
                (change)="choose(option.value)"
              />
              {{ texts()[option.label] }}
            </label>
          }
          @if (canSound()) {
            <label>
              <input type="checkbox" [checked]="music()" (change)="toggleMusic()" />
              {{ texts().withMusic }}
            </label>
          }
        </fieldset>

        @if (state() === 'rendering') {
          <div class="progress">
            <progress max="100" [value]="percent()" [attr.aria-label]="texts().video"></progress>
            <span>{{ percent() }} %</span>
            <button type="button" class="button" (click)="cancel()">{{ texts().cancel }}</button>
          </div>
        } @else {
          <div class="actions">
            <button type="button" class="button" (click)="download()">{{ texts().download }}</button>
            @if (canShare()) {
              <button type="button" class="button primary" (click)="share()">{{ texts().shareVideo }}</button>
            }
          </div>
        }
      }
    }
    <p class="note" role="status">
      @switch (state()) {
        @case ('rendering') {
          {{ texts().rendering }}
        }
        @case ('done') {
          @if (note(); as note) {
            {{ texts()[note] }}
            @if (note !== 'shareReady') {
              <a [href]="fileUrl()" [attr.download]="fileName()">{{ texts().saveFile }}</a>
            }
          }
        }
        @case ('failed') {
          {{ texts().videoFailed }}
        }
      }
    </p>
  `,
  styles: `
    :host { display: block; min-width: 0; }
    fieldset { display: flex; flex-wrap: wrap; gap: 0.4rem; margin: 0 0 0.75rem; padding: 0; border: 0; }
    legend { margin-bottom: 0.4rem; padding: 0; font-weight: 700; }
    label {
      display: flex; flex: 1 1 auto; align-items: center; gap: 0.4rem; min-height: 3.1rem; padding: 0.4rem 0.55rem;
      border: 1px solid var(--line); border-radius: 0.6rem; background: var(--glass); cursor: pointer;
    }
    label:has(:checked) { border-color: var(--accent-text); color: var(--accent-text); }
    label:has(:focus-visible) { outline: 3px solid var(--accent-text); outline-offset: 3px; }
    fieldset:disabled { opacity: 0.6; }
    input { width: 1.05rem; height: 1.05rem; margin: 0; flex: none; accent-color: var(--accent); outline: 0; }
    .button { width: 100%; }
    .actions { display: grid; gap: 0.6rem; }
    .progress { display: grid; grid-template-columns: 1fr auto auto; align-items: center; gap: 0.75rem; }
    .progress span { min-width: 3.2rem; text-align: right; font-variant-numeric: tabular-nums; }
    .progress .button { width: auto; }
    progress {
      width: 100%; height: 0.6rem; appearance: none; border: 0; border-radius: 0.3rem;
      background: var(--rule); overflow: hidden;
    }
    progress::-webkit-progress-bar { background: transparent; }
    progress::-webkit-progress-value { background: var(--accent); }
    progress::-moz-progress-bar { background: var(--accent); }
    .note { min-height: 1.5em; margin-top: 0.4rem; }
    .note a { color: var(--accent-text); }
  `,
})
export class VideoExport {
  readonly card = input.required<CardText>();

  private readonly i18n = inject(I18n);
  protected readonly texts = this.i18n.texts;
  protected readonly formats: { value: VideoFormat; label: 'portrait' | 'landscape' }[] = [
    { value: 'hoch', label: 'portrait' },
    { value: 'quer', label: 'landscape' },
  ];
  protected readonly format = signal<VideoFormat>('hoch');
  protected readonly music = signal(true);
  /** Die Vorlage hat Musik, und der Browser kann sie ins Video schreiben. */
  protected readonly canSound = signal(false);
  protected readonly state = signal<State>('checking');
  protected readonly percent = signal(0);
  protected readonly fileUrl = signal('');
  protected readonly fileName = signal('');

  /** Der Browser kann Videodateien an andere Apps weitergeben. */
  protected readonly canShare = signal(false);
  /** Was unter dem fertigen Video steht */
  protected readonly note = signal<'videoDone' | 'shareReady' | 'shareFailed' | null>(null);

  private abort?: AbortController;
  private file?: File;

  constructor() {
    afterNextRender(async () => {
      const options = readVideoOptions();
      this.format.set(options.format);
      this.music.set(options.music);
      const sample = new File([''], 'video.mp4', { type: 'video/mp4' });
      this.canShare.set(!!navigator.canShare?.({ files: [sample] }));
      this.state.set((await canExportVideo()) ? 'ready' : 'unsupported');
    });
    // Ändert sich die Karte, gehört ein fertiges oder gerade entstehendes Video zum alten Text.
    effect(() => {
      this.card();
      untracked(() => this.discard());
    });
    afterRenderEffect(() => {
      const template = this.card().template;
      canExportSound(template).then((can) => {
        if (this.card().template === template) this.canSound.set(can);
      });
    });
    inject(DestroyRef).onDestroy(() => {
      this.cancel();
      this.releaseFile();
    });
  }

  protected choose(format: VideoFormat) {
    this.format.set(format);
    this.state.set('ready');
    this.remember();
  }

  protected toggleMusic() {
    this.music.update((music) => !music);
    this.state.set('ready');
    this.remember();
  }

  private remember() {
    writeVideoOptions({ format: this.format(), music: this.music() });
  }

  protected cancel() {
    this.abort?.abort();
  }

  protected async download() {
    if (this.state() !== 'done' && !(await this.render())) return;
    this.note.set('videoDone');
    const link = document.createElement('a');
    link.href = this.fileUrl();
    link.download = this.fileName();
    link.click();
  }

  /** Öffnet das Teilen-Menü des Geräts und erstellt das Video vorher, falls es noch fehlt. */
  protected async share() {
    if (this.state() !== 'done') {
      if (!(await this.render())) return;
      // Das Menü öffnet sich nur kurz nach einem Klick. Hat das Rechnen länger gedauert, ist ein neuer nötig.
      if (navigator.userActivation?.isActive === false) {
        this.note.set('shareReady');
        return;
      }
    }
    this.note.set(null);
    try {
      await navigator.share({ files: [this.file!] });
    } catch (error) {
      const { name } = error as DOMException;
      // Wer das Menü schließt, bricht nur ab. Ohne frischen Klick lehnt der Browser ab.
      if (name === 'NotAllowedError') this.note.set('shareReady');
      else if (name !== 'AbortError') this.note.set('shareFailed');
    }
  }

  /** Erstellt das Video und meldet, ob es fertig geworden ist. */
  private async render(): Promise<boolean> {
    const abort = (this.abort = new AbortController());
    const card = this.card();
    const format = this.format();
    this.releaseFile();
    this.percent.set(0);
    this.state.set('rendering');
    try {
      // Die Videobibliothek wird erst jetzt geladen.
      const { renderCard } = await import('./render-card');
      const video = await renderCard(card, format, {
        music: this.music() && this.canSound(),
        signal: abort.signal,
        onProgress: (share) => this.percent.set(Math.floor(share * 100)),
      });
      const texts = this.texts();
      const patterns = [texts.to, this.i18n.shared().texts.to];
      this.fileName.set(videoFileName(texts.templates[card.template].name, card.recipient, patterns));
      this.file = new File([video], this.fileName(), { type: 'video/mp4' });
      this.fileUrl.set(URL.createObjectURL(this.file));
      this.note.set(null);
      this.state.set('done');
      return true;
    } catch (error) {
      if (abort.signal.aborted) {
        this.state.set('ready');
        return false;
      }
      console.error(error);
      this.state.set('failed');
      return false;
    }
  }

  private discard() {
    this.cancel();
    this.releaseFile();
    if (this.state() === 'done' || this.state() === 'failed') this.state.set('ready');
  }

  private releaseFile() {
    if (this.fileUrl()) URL.revokeObjectURL(this.fileUrl());
    this.fileUrl.set('');
    this.file = undefined;
  }
}
