import {
  afterNextRender,
  Component,
  computed,
  DOCUMENT,
  ElementRef,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { Meta, Title } from '@angular/platform-browser';
import { RouterLink } from '@angular/router';
import { AdminApi, AdminCard, AdminError } from './admin-api';

type View = 'checking' | 'signIn' | 'cards' | 'unconfigured' | 'unreachable';

const DAY = new Intl.DateTimeFormat('de-DE', { day: 'numeric', month: 'long', year: 'numeric' });
const TIME = new Intl.DateTimeFormat('de-DE', { hour: '2-digit', minute: '2-digit' });

/**
 * Verwaltung der gespeicherten Karten unter /admin. Bewusst nur auf Deutsch und nur im Browser
 * gerendert: Der Server liefert eine leere Hülle, die Karten kommen erst nach der Anmeldung.
 */
@Component({
  selector: 'app-admin',
  imports: [RouterLink],
  templateUrl: './admin.html',
  styleUrl: './admin.css',
  host: { lang: 'de' },
})
export class Admin {
  private readonly api = inject(AdminApi);
  private readonly document = inject(DOCUMENT);
  private readonly heading = viewChild<ElementRef<HTMLElement>>('heading');

  protected readonly view = signal<View>('checking');
  protected readonly cards = signal<AdminCard[]>([]);
  protected readonly total = signal(0);
  protected readonly next = signal<number | null>(null);
  /** Die Suche, zu der die gezeigten Karten gehören. */
  protected readonly search = signal('');
  protected readonly loading = signal(false);
  protected readonly note = signal('');

  protected readonly signingIn = signal(false);
  protected readonly signInNote = signal('');

  /** Karte, für die gerade die Rückfrage zum Löschen offen ist. */
  protected readonly asking = signal<number | null>(null);
  protected readonly removing = signal(false);
  protected readonly copied = signal<number | null>(null);

  protected readonly summary = computed(() => {
    const total = this.total();
    if (this.search()) return `${total} Treffer`;
    return total === 1 ? '1 Karte' : `${total} Karten`;
  });

  /** Verwirft Antworten auf überholte Anfragen, etwa nach einer neuen Suche. */
  private request = 0;

  constructor() {
    inject(Title).setTitle('Winterpost: Kartenverwaltung');
    inject(Meta).updateTag({ name: 'robots', content: 'noindex' });
    afterNextRender(() => void this.load());
  }

  protected day(card: AdminCard): string {
    return DAY.format(new Date(card.createdAt));
  }

  protected time(card: AdminCard): string {
    return `${TIME.format(new Date(card.createdAt))} Uhr`;
  }

  private template(card: AdminCard): string {
    return /^[a-z]{1,20}$/.test(card.template ?? '') ? card.template! : 'winterwald';
  }

  protected templateName(card: AdminCard): string {
    const template = this.template(card);
    return template[0].toUpperCase() + template.slice(1);
  }

  protected picture(card: AdminCard): string {
    return `/${this.template(card)}/hoch-ende.jpg`;
  }

  protected async signIn(event: Event, field: HTMLInputElement) {
    event.preventDefault();
    if (this.signingIn()) return;
    if (!field.value) {
      this.signInNote.set('Gib das Passwort ein.');
      field.focus();
      return;
    }
    this.signingIn.set(true);
    this.signInNote.set('');
    try {
      await this.api.signIn(field.value);
      await this.load();
    } catch (error) {
      if (!(error instanceof AdminError)) throw error;
      if (error.reason === 'unconfigured') {
        this.view.set('unconfigured');
      } else {
        this.signInNote.set(
          error.reason === 'signedOut'
            ? 'Das Passwort stimmt nicht.'
            : error.reason === 'locked'
              ? 'Zu viele Fehlversuche. Versuche es in ein paar Minuten noch einmal.'
              : 'Die Anmeldung antwortet nicht. Prüfe, ob die API läuft.',
        );
        field.select();
      }
    } finally {
      this.signingIn.set(false);
    }
  }

  protected async signOut() {
    // Auch ohne Antwort der API ist danach nichts mehr zu sehen.
    await this.api.signOut().catch(() => undefined);
    this.close('');
  }

  protected find(event: Event, field: HTMLInputElement) {
    event.preventDefault();
    this.show(field.value.trim());
  }

  /** Wer das Suchfeld leert, sieht wieder alle Karten, ohne eigens zu suchen. */
  protected edited(field: HTMLInputElement) {
    if (!field.value && this.search()) this.show('');
  }

  protected more() {
    const next = this.next();
    if (next !== null) void this.load(this.search(), next);
  }

  protected retry() {
    this.view.set('checking');
    void this.load();
  }

  protected ask(card: AdminCard) {
    this.asking.update((id) => (id === card.id ? null : card.id));
  }

  protected async remove(card: AdminCard) {
    if (this.removing()) return;
    this.removing.set(true);
    try {
      await this.api.remove(card.id);
      this.forget(card, card.recipient ? `Die Karte „${card.recipient}“ ist gelöscht.` : 'Die Karte ist gelöscht.');
    } catch (error) {
      if (!(error instanceof AdminError)) throw error;
      if (error.reason === 'missing') this.forget(card, 'Diese Karte war schon gelöscht.');
      else if (error.reason === 'unreachable') {
        this.note.set('Die Karte ist noch da, die API antwortet nicht. Versuche es gleich noch einmal.');
      } else this.fail(error);
    } finally {
      this.removing.set(false);
    }
  }

  protected async copyLink(card: AdminCard) {
    const url = new URL(`/karte/${card.slug}`, this.document.location.origin).href;
    try {
      await navigator.clipboard.writeText(url);
      this.copied.set(card.id);
      this.note.set('Der Link zur Karte ist kopiert.');
    } catch {
      this.note.set('Der Browser erlaubt das Kopieren nicht. Öffne die Karte und kopiere ihre Adresse.');
    }
  }

  private show(search: string) {
    this.asking.set(null);
    this.note.set('');
    void this.load(search);
  }

  private async load(search = this.search(), before?: number) {
    const request = ++this.request;
    this.loading.set(true);
    try {
      const page = await this.api.list(search, before);
      if (request !== this.request) return;
      this.cards.update((cards) => (before ? [...cards, ...page.cards] : page.cards));
      this.total.set(page.total);
      this.next.set(page.next);
      this.search.set(search);
      this.view.set('cards');
    } catch (error) {
      if (request !== this.request) return;
      if (!(error instanceof AdminError)) throw error;
      this.fail(error);
    } finally {
      if (request === this.request) this.loading.set(false);
    }
  }

  private forget(card: AdminCard, note: string) {
    this.cards.update((cards) => cards.filter((other) => other.id !== card.id));
    this.total.update((total) => Math.max(0, total - 1));
    this.asking.set(null);
    this.note.set(note);
    // Der gedrückte Knopf verschwindet mit der Karte, der Fokus soll nicht ins Leere fallen.
    this.heading()?.nativeElement.focus();
  }

  private fail(error: AdminError) {
    if (error.reason === 'signedOut') {
      this.close(this.view() === 'cards' ? 'Deine Anmeldung ist abgelaufen. Melde dich erneut an.' : '');
    } else {
      this.view.set(error.reason === 'unconfigured' ? 'unconfigured' : 'unreachable');
    }
  }

  /** Zurück zur Anmeldung, ohne Karten im Speicher zu behalten. */
  private close(note: string) {
    this.cards.set([]);
    this.total.set(0);
    this.next.set(null);
    this.search.set('');
    this.asking.set(null);
    this.note.set('');
    this.signInNote.set(note);
    this.view.set('signIn');
  }
}
