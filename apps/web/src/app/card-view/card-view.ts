import {
  afterNextRender,
  afterRenderEffect,
  Component,
  computed,
  DestroyRef,
  ElementRef,
  inject,
  input,
  linkedSignal,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { assetUrl } from '../asset-url';
import { LONG_NAME } from '../card';
import { cardOverlay } from '../card-overlay';
import { CardTemplate } from '../card-template';
import { cardTone } from '../card-tone';
import { cardYear, YEAR_SIGNS, yearDigits, yearPicture } from '../card-year';
import { I18n } from '../i18n/i18n';
import { CardMusic } from './card-music';

type Phase = 'film' | 'rest';

/** Ab hier leuchtet der Baum, der Gruß darf erscheinen (Sekunden im Film). */
const GREETING_AT = 9.6;
const WIDE = '(min-aspect-ratio: 1/1)';
const NEVER = 'not all';

/**
 * Die Karte: Film im Hintergrund, darüber der Gruß als echter HTML-Text.
 * Phase "film" ist der Flug in den Wald, "rest" die ruhige Endlosschleife auf der Lichtung.
 * Bei reduzierter Bewegung wird kein Video geladen und nur das Schlussbild gezeigt.
 * Zur Karte gehört Musik. Weil Browser Ton erst nach einem Klick erlauben, wartet die
 * Kartenseite (autoplay) mit dem Startbild auf "Karte öffnen", dann beginnen Film und Musik gemeinsam.
 */
@Component({
  selector: 'app-card-view',
  templateUrl: './card-view.html',
  styleUrl: './card-view.css',
  host: { '[class.paused]': 'paused()', '[class.auto]': 'layout() === "auto"' },
})
export class CardView {
  readonly template = input.required<CardTemplate>();
  readonly recipient = input.required<string>();
  readonly message = input.required<string>();
  readonly sender = input.required<string>();
  /** Jahr für Vorlagen mit Jahreszahl im Bild (card-year.ts). Ohne Angabe gilt das heutige Datum. */
  readonly year = input<number>();
  /** Startet den Film beim Öffnen. Ohne Autoplay steht der Gruß sofort da. */
  readonly autoplay = input(false);
  /** "auto" nutzt in breiten Fenstern den Querformat-Film, "tall" bleibt immer im Hochformat. */
  readonly layout = input<'auto' | 'tall'>('auto');

  protected readonly texts = inject(I18n).texts;
  private readonly music = new CardMusic();
  private readonly filmVideo = viewChild.required<ElementRef<HTMLVideoElement>>('filmVideo');
  private readonly loopVideo = viewChild.required<ElementRef<HTMLVideoElement>>('loopVideo');

  readonly paused = signal(false);
  /** Die Karte ist noch nicht geöffnet und wartet auf den Klick. */
  readonly closed = linkedSignal(() => this.autoplay());
  /** Erst im Browser wahr: Vor der Hydrierung könnte der Knopf zum Öffnen noch nichts auslösen. */
  protected readonly canOpen = signal(false);
  readonly hasMusic = computed(() => this.music.available() !== false);
  /** Ob Musik zu hören ist. Vor dem Öffnen: ob die Karte mit Musik beginnen wird. */
  readonly sound = computed(() => (this.closed() ? this.music.wanted() : this.music.audible()));
  /** Neue Eingaben beenden den Film, damit die Live-Vorschau den Text immer zeigt. */
  protected readonly phase = linkedSignal<unknown, Phase>({
    source: () => [this.template(), this.recipient(), this.message(), this.sender()],
    computation: () => (this.autoplay() ? 'film' : 'rest'),
  });
  protected readonly revealed = linkedSignal(() => this.phase() === 'rest');
  /** Die Ziffern der Jahreszahl, die als Bilder über dem Film liegen. Null bei Vorlagen ohne Jahreszahl. */
  protected readonly yearDigits = computed(() => yearDigits(this.template(), this.year() ?? cardYear(new Date())));
  /** Die Jahreszahl leuchtet: im Film ab ihrem Zeitpunkt, in der Schleife immer. */
  protected readonly yearLit = linkedSignal(() => this.phase() === 'rest');
  protected readonly yearPicture = yearPicture;
  private yearFrame = 0;
  /** Der Film verschwindet erst, wenn die Schleife darunter wirklich läuft. */
  protected readonly loopVisible = linkedSignal(() => this.phase() === 'rest' && !this.autoplay());
  /** Ohne Text braucht das Bild keine Abdunklung. */
  protected readonly blank = computed(
    () => !(this.recipient() + this.message() + this.sender()).trim(),
  );
  protected readonly longName = computed(() => this.recipient().trim().length > LONG_NAME);
  protected readonly longMessage = computed(() => this.message().length > 220);

  protected readonly wideMedia = computed(() => (this.layout() === 'auto' ? WIDE : NEVER));
  protected readonly folder = computed(() => assetUrl(`${this.template()}/`));
  /** Schnee, Glühwürmchen oder nichts, je nach Vorlage. */
  protected readonly overlay = computed(() => cardOverlay(this.template()));
  /** Tageslichtkarten bekommen einen hellen Schleier und dunkle Schrift (card-tone.ts). */
  protected readonly day = computed(() => cardTone(this.template()) === 'day');
  protected readonly alt = computed(() => this.texts().templates[this.template()].alt);
  protected readonly still = computed(() => (this.phase() === 'film' ? 'start' : 'ende'));

  constructor() {
    afterNextRender(() => this.canOpen.set(true));
    inject(DestroyRef).onDestroy(() => {
      this.music.destroy();
      globalThis.cancelAnimationFrame?.(this.yearFrame);
    });
    let shown: CardTemplate | undefined;
    afterRenderEffect(() => {
      const film = this.filmVideo().nativeElement;
      const loop = this.loopVideo().nativeElement;
      const template = this.template();
      const paused = this.paused();
      // Die Musik hat eigene Signale. Sie sollen diesen Effekt nicht neu auslösen.
      untracked(() => {
        this.music.use(template, this.autoplay());
        this.music.hold(paused);
      });
      if (shown && shown !== template) {
        // Neue <source>-Adressen übernimmt ein Video erst nach load().
        film.load();
        loop.load();
      }
      shown = template;
      if (globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
        // Ohne Film gibt es nichts zu öffnen. Die Musik startet dann über den Ton-Knopf.
        this.closed.set(false);
        this.phase.set('rest');
        return;
      }
      if (this.closed()) {
        // Eine Vorlage ohne Musik muss auf keinen Klick warten und läuft stumm los.
        if (this.music.available() === false) this.closed.set(false);
        film.pause();
        return;
      }
      const inFilm = this.phase() === 'film';
      if (inFilm && (film.ended || film.networkState === HTMLMediaElement.NETWORK_NO_SOURCE)) {
        // Der Film kann schon vor der Hydrierung zu Ende gelaufen oder gescheitert sein.
        this.phase.set('rest');
        return;
      }
      if (inFilm) untracked(() => this.watchYear());
      (inFilm ? loop : film).pause();
      const active = inFilm ? film : loop;
      if (this.paused()) {
        active.pause();
      } else {
        active.play()?.catch((error: unknown) => {
          // AbortError heißt nur, dass inzwischen pausiert oder umgeschaltet wurde.
          if (error instanceof DOMException && error.name === 'AbortError') return;
          this.phase.set('rest');
        });
      }
    });
  }

  protected onFilmTime() {
    const time = this.filmVideo().nativeElement.currentTime;
    if (time >= GREETING_AT) this.revealed.set(true);
    if (time >= (YEAR_SIGNS[this.template()]?.at ?? Infinity)) this.yearLit.set(true);
    if (this.phase() === 'film') this.music.follow(time);
  }

  /**
   * Lässt die Jahreszahl im selben Augenblick aufleuchten wie im Film. "timeupdate" käme dafür zu selten,
   * deshalb wird die Filmzeit bis dahin bei jedem Bild des Browsers gelesen.
   */
  private watchYear() {
    const sign = YEAR_SIGNS[this.template()];
    if (!sign || typeof requestAnimationFrame !== 'function') return;
    cancelAnimationFrame(this.yearFrame);
    const look = () => {
      if (this.phase() !== 'film' || this.yearLit()) return;
      if (this.filmVideo().nativeElement.currentTime >= sign.at) this.yearLit.set(true);
      else this.yearFrame = requestAnimationFrame(look);
    };
    this.yearFrame = requestAnimationFrame(look);
  }

  /** Öffnet die Karte: Film und Musik beginnen gemeinsam. */
  open() {
    this.closed.set(false);
    this.music.start();
  }

  /** Der Ton-Knopf. Vor dem Öffnen legt er nur fest, ob die Karte mit Musik beginnt. */
  toggleSound() {
    if (this.closed()) {
      this.music.prefer(!this.music.wanted());
      return;
    }
    this.music.toggle(this.phase() === 'film' ? this.filmVideo().nativeElement.currentTime : null);
  }

  toggle() {
    this.paused.update((paused) => !paused);
  }

  replay() {
    this.filmVideo().nativeElement.currentTime = 0;
    this.closed.set(false);
    this.paused.set(false);
    this.revealed.set(false);
    this.phase.set('film');
    this.music.start();
  }
}
