import { Component, computed, inject, model } from '@angular/core';
import { assetUrl } from '../asset-url';
import { CardLabel, filterLabels, TEMPLATE_LABELS } from '../card-label';
import { CARD_TEMPLATES, CardTemplate } from '../card-template';
import { I18n } from '../i18n/i18n';

interface Choice {
  label: CardLabel;
  count: number;
  /** Diese Vorlage steht als kleines Bild vor dem Eintrag. */
  template: CardTemplate;
}

const templatesWith = (label: CardLabel) =>
  CARD_TEMPLATES.filter((template) => TEMPLATE_LABELS[template].includes(label));

/** Jeder Anlass bekommt möglichst ein Bild, das noch kein anderer hat. */
function buildChoices(): Choice[] {
  const used = new Set<CardTemplate>();
  return filterLabels(CARD_TEMPLATES.map((template) => TEMPLATE_LABELS[template])).map((label) => {
    const templates = templatesWith(label);
    const template = templates.find((candidate) => !used.has(candidate)) ?? templates[0];
    used.add(template);
    return { label, count: templates.length, template };
  });
}

/**
 * Auswahlliste für den Anlass. Mit `appearance: base-select` erscheint sie gestaltet und mit Bildern,
 * andere Browser zeigen ihre eigene Liste mit denselben Texten.
 */
@Component({
  selector: 'app-scene-filter',
  // Ältere Browser entfernen Bilder und Knopf beim Lesen des HTML aus dem select. Die Hydrierung fände sie nicht wieder.
  host: { ngSkipHydration: 'true' },
  template: `
    <select [attr.aria-label]="texts().sceneLabel" (change)="choose($event)">
      <button type="button">
        @if (current(); as current) {
          <img [src]="picture(current.template)" alt="" />
          <span class="name">{{ texts().labels[current.label] }}</span>
        } @else {
          <svg class="all" viewBox="0 0 20 20" aria-hidden="true"><path [attr.d]="grid" /></svg>
          <span class="name">{{ texts().allScenes }}</span>
        }
      </button>
      <option value="" [selected]="!filter()">
        <svg class="all" viewBox="0 0 20 20" aria-hidden="true"><path [attr.d]="grid" /></svg>
        <span class="name">{{ texts().allScenes }}</span>
        &ngsp;<span class="count">{{ total }}</span>
      </option>
      @for (choice of choices; track choice.label) {
        <option [value]="choice.label" [selected]="filter() === choice.label">
          <img [src]="picture(choice.template)" alt="" />
          <span class="name">{{ texts().labels[choice.label] }}</span>
          &ngsp;<span class="count">{{ choice.count }}</span>
        </option>
      }
    </select>
    <svg class="arrow" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 8L10 13L15 8" /></svg>
  `,
  styles: `
    :host { position: relative; display: grid; align-items: center; min-width: 0; color: var(--snow); }
    select {
      appearance: none; width: 100%; min-width: 0; min-height: 3.25rem; padding: 0.4rem 2.8rem 0.4rem 0.9rem;
      border: 1px solid var(--line); border-radius: 0.8rem; background: var(--glass);
      color: inherit; font: 700 1.0625rem/1.25 var(--font-ui); text-overflow: ellipsis; cursor: pointer;
    }
    select:hover { border-color: var(--snow); }
    option { background: var(--panel); color: var(--snow); }
    .arrow {
      position: absolute; right: 1rem; width: 1.1rem; height: 1.1rem; pointer-events: none;
      fill: none; stroke: currentColor; stroke-width: 2;
    }

    @supports (appearance: base-select) {
      select, select::picker(select) { appearance: base-select; }
      select { display: flex; align-items: center; padding-left: 0.45rem; }
      select::picker-icon { display: none; }
      select button { display: flex; flex: 1; align-items: center; gap: 0.75rem; min-width: 0; text-align: start; }
      img, .all { flex: none; width: 3.4rem; height: 2.3rem; border-radius: 0.45rem; }
      img { object-fit: cover; object-position: 50% 80%; }
      .all { padding: 0.5rem; background: var(--accent); fill: var(--on-accent); }
      .name { min-width: 0; overflow-wrap: anywhere; }

      select::picker(select) {
        width: anchor-size(width); max-height: min(34rem, 70svh); margin-block: 0.4rem; padding: 0.4rem;
        border: 1px solid var(--line); border-radius: 1rem; background: var(--panel); color: var(--snow);
        box-shadow: 0 1.2rem 2.8rem -0.6rem #10182f73; scrollbar-width: thin; scrollbar-color: var(--line) transparent;
        opacity: 0; translate: 0 -0.4rem;
      }
      select:open::picker(select) { opacity: 1; translate: 0 0; }
      @starting-style {
        select:open::picker(select) { opacity: 0; translate: 0 -0.4rem; }
      }

      option {
        display: flex; align-items: center; gap: 0.75rem; padding: 0.35rem 0.8rem 0.35rem 0.35rem;
        border-radius: 0.65rem; background: transparent; font-weight: 400; cursor: pointer;
      }
      option::checkmark { display: none; }
      option:hover, option:focus-visible { background: color-mix(in srgb, var(--accent) 14%, transparent); }
      option:focus-visible { outline: 2px solid var(--accent-text); outline-offset: -2px; }
      option:checked { background: var(--accent); color: var(--on-accent); font-weight: 700; }
      .count { margin-inline-start: auto; font-variant-numeric: tabular-nums; }
      option:checked .all { background: var(--on-accent); fill: var(--accent); }

      select:open + .arrow { rotate: 180deg; }
      @media (prefers-reduced-motion: no-preference) {
        .arrow { transition: rotate 0.2s; }
        select::picker(select) {
          transition: opacity 0.18s, translate 0.18s, overlay 0.18s allow-discrete, display 0.18s allow-discrete;
        }
      }
    }
  `,
})
export class SceneFilter {
  /** Gewählter Anlass, null zeigt alle Karten. */
  readonly filter = model<CardLabel | null>(null);

  protected readonly texts = inject(I18n).texts;
  protected readonly choices = buildChoices();
  protected readonly total = CARD_TEMPLATES.length;
  protected readonly current = computed(() => this.choices.find(({ label }) => label === this.filter()));
  protected readonly grid = 'M2 2H9V9H2ZM11 2H18V9H11ZM2 11H9V18H2ZM11 11H18V18H11Z';
  protected readonly picture = (template: CardTemplate) => assetUrl(`${template}/hoch-ende.jpg`);

  protected choose(event: Event) {
    const { value } = event.target as HTMLSelectElement;
    this.filter.set((value || null) as CardLabel | null);
  }
}
