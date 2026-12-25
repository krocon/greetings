import { afterNextRender, Component, computed, effect, inject, signal, untracked } from '@angular/core';
import { assetUrl } from '../asset-url';
import { Card, CARD_LIMITS, CardText } from '../card';
import { CardApi, SAVES_CARDS, SaveError } from '../card-api';
import { CardLabel, filterLabels, TEMPLATE_LABELS } from '../card-label';
import { CARD_TEMPLATES, CardTemplate } from '../card-template';
import { cardYear, yearDigits, yearPicture } from '../card-year';
import { CardView } from '../card-view/card-view';
import { Playback } from '../card-view/playback';
import { I18n } from '../i18n/i18n';
import { LANGUAGES } from '../i18n/languages';
import { LanguagePicker } from '../i18n/language-picker';
import { NamePattern } from '../i18n/texts';
import { PageMeta } from '../page-meta';
import { Share } from '../share/share';
import { VideoExport } from '../video-export/video-export';
import { cardText, defaultText, nameMissing, translateDefaults } from './defaults';
import { readDraft, writeDraft } from './draft';
import { SceneFilter } from './scene-filter';

type Field = 'recipient' | 'message' | 'sender';

@Component({
  selector: 'app-editor',
  imports: [CardView, LanguagePicker, Playback, SceneFilter, Share, VideoExport],
  templateUrl: './editor.html',
  styleUrl: './editor.css',
})
export class Editor {
  private readonly api = inject(CardApi);
  private readonly i18n = inject(I18n);
  protected readonly texts = this.i18n.texts;
  /** Ohne Speicher (statische Fassung) gibt es keinen Link, das Video entsteht direkt aus der Vorschau. */
  protected readonly savesCards = inject(SAVES_CARDS);

  protected readonly limits = CARD_LIMITS;
  protected readonly templates = CARD_TEMPLATES;
  /** Kleines Bild einer Vorlage in der Auswahl. */
  protected readonly picture = (template: CardTemplate) => assetUrl(`${template}/hoch-ende.jpg`);
  /** Ziffern der Jahreszahl für das kleine Bild einer Vorlage in der Auswahl. Leer bei Vorlagen ohne Jahreszahl. */
  protected readonly yearDigits = (template: CardTemplate) => yearDigits(template, cardYear(new Date())) ?? [];
  protected readonly yearPicture = yearPicture;
  protected readonly filters = filterLabels(CARD_TEMPLATES.map((template) => TEMPLATE_LABELS[template]));
  protected readonly filter = signal<CardLabel | null>(null);
  protected readonly matching = computed(() => {
    const filter = this.filter();
    return CARD_TEMPLATES.filter((template) => !filter || TEMPLATE_LABELS[template].includes(filter));
  });
  protected readonly text = signal<CardText>(defaultText(this.texts()));
  /** Der zuletzt selbst geschriebene Gruß, damit ein Textbaustein ihn nicht verschluckt. */
  protected readonly ownMessage = signal('');
  protected readonly saving = signal(false);
  protected readonly saveFailed = signal(false);
  protected readonly saved = signal<Card | null>(null);

  /** Erst nach dem Wiederherstellen wird gemerkt, sonst überschriebe der Startzustand alles. */
  private readonly restored = signal(false);

  protected readonly scene = computed(() => this.texts().templates[this.text().template]);
  /** Genau das zeigt die Vorschau, und genau das wird gespeichert. */
  protected readonly onCard = computed(() => cardText(this.text(), this.texts()));

  constructor() {
    const meta = inject(PageMeta);
    effect(() => meta.set({ page: 'editor', template: 'winterwald' }));

    let before = this.texts();
    effect(() => {
      const after = this.texts();
      untracked(() => {
        // Eine gespeicherte Karte bleibt unverändert, auch wenn die Oberfläche die Sprache wechselt.
        if (after !== before && !this.saved()) {
          this.text.update((text) => translateDefaults(text, before, after));
        }
        before = after;
      });
    });

    // Der Server kennt den gemerkten Stand nicht. Er kommt deshalb erst nach der Hydrierung dazu.
    afterNextRender(async () => {
      await this.restore();
      this.restored.set(true);
    });
    effect(() => {
      if (!this.restored()) return;
      writeDraft({
        language: this.i18n.language(),
        text: this.text(),
        ownMessage: this.ownMessage(),
        filter: this.filter(),
        saved: this.saved(),
      });
    });
  }

  private async restore() {
    const draft = readDraft();
    if (!draft) return;
    const { language } = draft;
    const saved = this.savesCards ? draft.saved : null;
    let { text } = draft;
    // Die Sprache kann inzwischen auf einer anderen Seite gewechselt haben.
    if (!saved && language !== this.i18n.language()) {
      text = translateDefaults(text, (await LANGUAGES[language].load()).default, this.texts());
    }
    this.text.set(text);
    this.ownMessage.set(draft.ownMessage);
    if (draft.filter && this.filters.includes(draft.filter)) this.filter.set(draft.filter);
    this.saved.set(saved);
    // Wurde die Karte inzwischen gelöscht, führt ihr Link ins Leere.
    if (saved && (await this.api.load(saved.slug)).status === 'missing' && this.saved() === saved) {
      this.saved.set(null);
    }
  }

  protected update(field: Field, event: Event) {
    const { value } = event.target as HTMLInputElement | HTMLTextAreaElement;
    this.change({ [field]: value.slice(0, CARD_LIMITS[field]) });
    if (field === 'message' && !this.scene().messages.includes(value)) this.ownMessage.set(value);
  }

  protected change(change: Partial<CardText>) {
    this.text.update((text) => ({ ...text, ...change }));
    this.saved.set(null);
  }

  protected chooseTemplate(template: CardTemplate) {
    const tone = this.scene().messages.indexOf(this.text().message);
    const { messages } = this.texts().templates[template];
    this.change({ template, ...(tone >= 0 && { message: messages[tone] }) });
  }

  /** Setzt die Schreibmarke dorthin, wo der Name fehlt. */
  protected placeCaret(event: Event, pattern: NamePattern) {
    const field = event.target as HTMLInputElement;
    if (!nameMissing(field.value, pattern) || !field.value.trim()) return;
    // Beim Hineinspringen mit Tab markiert der Browser erst nach dem Ereignis alles.
    setTimeout(() => field.setSelectionRange(pattern[0].length, pattern[0].length));
  }

  protected async save(event: Event) {
    event.preventDefault();
    if (!this.savesCards || this.saving()) return;
    this.saveFailed.set(false);
    const text = this.text();
    this.saving.set(true);
    try {
      const card = await this.api.save(this.onCard());
      // Wurde währenddessen weitergeschrieben, passt der Link nicht mehr zur Vorschau.
      if (this.text() === text) this.saved.set(card);
    } catch (error) {
      if (!(error instanceof SaveError)) throw error;
      this.saveFailed.set(true);
    } finally {
      this.saving.set(false);
    }
  }
}
