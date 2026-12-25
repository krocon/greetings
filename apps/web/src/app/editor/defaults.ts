import { CARD_LIMITS, CardText } from '../card';
import { NamePattern, Texts } from '../i18n/texts';

/** Startwerte: „Für “ und „Dein “ stehen schon im Feld, nur der Name fehlt noch. */
export function defaultText(texts: Texts): CardText {
  return {
    template: 'winterwald',
    recipient: texts.to.join(''),
    message: texts.templates.winterwald.messages[0],
    sender: texts.from.join(''),
  };
}

/** Trifft auf leere Felder zu und auf solche, in denen nur die Vorbelegung steht. */
export function nameMissing(value: string, pattern: NamePattern): boolean {
  const text = value.trim();
  return !text || text === pattern.join('').trim();
}

/** Was auf der Karte steht: Ein „Für “ ohne Namen gehört nicht darauf. */
export function cardText(text: CardText, texts: Texts): CardText {
  return {
    ...text,
    recipient: nameMissing(text.recipient, texts.to) ? '' : text.recipient,
    sender: nameMissing(text.sender, texts.from) ? '' : text.sender,
  };
}

/** Übersetzt Vorbelegungen und Textbausteine. Selbst Geschriebenes bleibt, wie es ist. */
export function translateDefaults(text: CardText, before: Texts, after: Texts): CardText {
  const tone = before.templates[text.template].messages.indexOf(text.message);
  return {
    ...text,
    recipient: swapPattern(text.recipient, before.to, after.to, CARD_LIMITS.recipient),
    message: tone < 0 ? text.message : after.templates[text.template].messages[tone],
    sender: swapPattern(text.sender, before.from, after.from, CARD_LIMITS.sender),
  };
}

function swapPattern(value: string, before: NamePattern, after: NamePattern, limit: number): string {
  // Ein geleertes Feld bleibt leer.
  if (!value.trim()) return value;
  if (nameMissing(value, before)) return after.join('');
  const [start, end] = before;
  if (!value.startsWith(start) || !value.endsWith(end)) return value;
  const swapped = after.join(value.slice(start.length, value.length - end.length).trim());
  return swapped.length <= limit ? swapped : value;
}
