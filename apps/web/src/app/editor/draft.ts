import { Card, CARD_LIMITS, CardText } from '../card';
import { CARD_LABELS, CardLabel } from '../card-label';
import { CARD_TEMPLATES, CardTemplate } from '../card-template';
import { Language, matchLanguage } from '../i18n/languages';

/** Alles, was im Editor nach dem Neuladen wieder da sein soll. */
export interface Draft {
  /** Sprache der Vorbelegungen und Textbausteine in text. */
  language: Language;
  text: CardText;
  ownMessage: string;
  filter: CardLabel | null;
  saved: Card | null;
}

const KEY = 'winterpost.editor';

export function readDraft(): Draft | null {
  try {
    return parseDraft(localStorage.getItem(KEY));
  } catch {
    return null;
  }
}

export function writeDraft(draft: Draft) {
  try {
    localStorage.setItem(KEY, JSON.stringify(draft));
  } catch {
    // Ohne Speicher (gesperrt oder voll) geht nur das Merken verloren.
  }
}

/** Prüft Gespeichertes, denn es kann beschädigt sein oder eine Vorlage nennen, die es nicht mehr gibt. */
export function parseDraft(json: string | null): Draft | null {
  let data: Partial<Record<keyof Draft, unknown>> | null;
  try {
    data = JSON.parse(json ?? 'null');
  } catch {
    return null;
  }
  const text = cardText(data?.text);
  const language = typeof data?.language === 'string' ? matchLanguage(data.language) : null;
  if (!data || !text || !language) return null;
  return {
    language,
    text,
    ownMessage: typeof data.ownMessage === 'string' ? data.ownMessage.slice(0, CARD_LIMITS.message) : '',
    filter: CARD_LABELS.find((label) => label === data.filter) ?? null,
    saved: savedCard(data.saved),
  };
}

function cardText(value: unknown): CardText | null {
  const { template, recipient, message, sender } = (value ?? {}) as Record<string, unknown>;
  if (!CARD_TEMPLATES.includes(template as CardTemplate)) return null;
  if (typeof recipient !== 'string' || typeof message !== 'string' || typeof sender !== 'string') return null;
  return {
    template: template as CardTemplate,
    recipient: recipient.slice(0, CARD_LIMITS.recipient),
    message: message.slice(0, CARD_LIMITS.message),
    sender: sender.slice(0, CARD_LIMITS.sender),
  };
}

function savedCard(value: unknown): Card | null {
  const text = cardText(value);
  const { slug, year } = (value ?? {}) as Record<string, unknown>;
  if (!text || typeof slug !== 'string' || !/^[\w-]+$/.test(slug) || typeof year !== 'number') return null;
  return { ...text, slug, year };
}
