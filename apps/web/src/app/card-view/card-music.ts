import { computed, signal } from '@angular/core';
import { CardTemplate } from '../card-template';
import { musicUrl } from '../video-export/formats';

/** Hier erscheint der Gruß, und hier setzt in jeder Kartenmusik das Thema ein (Sekunden). */
const THEME_AT = 9.6;
/** So weit dürfen Film und Musik auseinanderliegen, bevor die Musik nachgezogen wird (Sekunden). */
const TOLERANCE = 0.3;

/** "Ton an oder aus" gilt für alle Karten, solange die Seite geöffnet ist. */
const wanted = signal(true);

/**
 * Die Musik einer Karte. Sie liegt als musik.m4a im Ordner der Vorlage und wird mit
 * tools/card-music erzeugt. Browser erlauben Ton erst nach einem Klick, deshalb beginnt sie
 * nur aus einem Klick heraus: beim Öffnen der Karte, bei "Von vorn" oder über den Ton-Knopf.
 */
export class CardMusic {
  private audio?: HTMLAudioElement;
  private held = false;
  private hidden = false;
  private readonly running = signal(false);

  /** Ob der Ton eingeschaltet ist. */
  readonly wanted = wanted.asReadonly();
  /** Ob die Musik gerade läuft (oder nach dem Anhalten weiterläuft). */
  readonly audible = computed(() => wanted() && this.running());
  /** Ob die Vorlage Musik hat. null, solange das noch nicht feststeht. */
  readonly available = signal<boolean | null>(null);

  /** Wählt die Musik der Vorlage. eager lädt sie ganz, sonst nur so viel, dass klar ist, ob es sie gibt. */
  use(template: CardTemplate, eager: boolean) {
    // Auf dem Server gibt es keinen Ton.
    if (typeof Audio === 'undefined') return;
    const src = musicUrl(template);
    if (this.audio?.getAttribute('src') === src) return;
    const playing = this.running();
    this.stop();
    this.audio ??= this.create();
    this.available.set(null);
    this.audio.preload = eager ? 'auto' : 'metadata';
    this.audio.src = src;
    // Wer im Editor die Vorlage wechselt, hört gleich deren Musik.
    if (playing) this.start(THEME_AT);
  }

  /** Schaltet den Ton ein oder aus, ohne etwas abzuspielen: die Wahl vor dem Öffnen der Karte. */
  prefer(on: boolean) {
    wanted.set(on);
  }

  /** Beginnt an der Stelle at, sofern der Ton nicht abgeschaltet ist. Muss aus einem Klick kommen. */
  start(at = 0) {
    const audio = this.audio;
    if (!audio || !wanted()) return;
    audio.currentTime = at;
    this.running.set(true);
    this.play();
  }

  /** Hält die Musik zusammen mit dem Film an und setzt sie mit ihm fort. */
  hold(paused: boolean) {
    this.held = paused;
    if (!this.running()) return;
    if (paused) this.audio?.pause();
    else this.play();
  }

  /** Zieht die Musik nach, falls der Film beim Laden gestockt hat. filmTime in Sekunden. */
  follow(filmTime: number) {
    const audio = this.audio;
    if (audio && this.running() && Math.abs(audio.currentTime - filmTime) > TOLERANCE) {
      audio.currentTime = filmTime;
    }
  }

  /**
   * Der Ton-Knopf: schaltet laufende Musik ab oder Musik ein. filmTime ist die Stelle im Film,
   * solange er läuft. Danach geht es dort weiter, wo die Musik aufgehört hat, frühestens beim Thema.
   */
  toggle(filmTime: number | null) {
    if (this.audible()) {
      wanted.set(false);
      this.stop();
      return;
    }
    wanted.set(true);
    const audio = this.audio;
    if (!audio) return;
    const resume = audio.ended ? THEME_AT : Math.max(audio.currentTime, THEME_AT);
    this.start(filmTime ?? resume);
  }

  destroy() {
    this.stop();
    if (!this.audio) return;
    document.removeEventListener('visibilitychange', this.onVisibility);
    this.audio.removeAttribute('src');
    this.audio.load();
  }

  private stop() {
    this.audio?.pause();
    this.running.set(false);
  }

  private play() {
    if (this.held || this.hidden) return;
    this.audio?.play().catch((error: unknown) => {
      // AbortError heißt nur, dass inzwischen angehalten wurde.
      if (error instanceof DOMException && error.name === 'AbortError') return;
      // Der Browser hat den Ton nicht erlaubt, oder die Datei fehlt.
      this.running.set(false);
    });
  }

  private create() {
    const audio = new Audio();
    audio.addEventListener('loadedmetadata', () => this.available.set(true));
    audio.addEventListener('error', () => {
      this.available.set(false);
      this.running.set(false);
    });
    audio.addEventListener('ended', () => this.running.set(false));
    document.addEventListener('visibilitychange', this.onVisibility);
    return audio;
  }

  /** In einem Tab im Hintergrund soll keine Musik weiterlaufen. */
  private readonly onVisibility = () => {
    this.hidden = document.hidden;
    if (!this.running()) return;
    if (this.hidden) this.audio?.pause();
    else this.play();
  };
}
