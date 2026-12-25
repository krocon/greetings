import { NamePattern } from '../i18n/texts';

/**
 * „winterpost-blumenwalzer-rita.mp4“, alles klein geschrieben. Alles außer Buchstaben und Ziffern wird zu „-“.
 * Die Vorbelegungen („Für “) gehören nicht zum Namen. Ohne Empfänger entfällt der letzte Teil.
 */
export function videoFileName(cardName: string, recipient: string, patterns: readonly NamePattern[]): string {
  const name = recipient.trim();
  const pattern = patterns.find(
    ([before, after]) => name.length > before.length + after.length && name.startsWith(before) && name.endsWith(after),
  );
  const [before, after] = pattern ?? ['', ''];
  const person = name.slice(before.length, name.length - after.length);
  return ['winterpost', cardName, person].map(dashed).filter(Boolean).join('-').toLowerCase() + '.mp4';
}

function dashed(text: string): string {
  return text.normalize('NFC').replace(/[^\p{L}\p{M}\p{N}]+/gu, '-').replace(/^-|-$/g, '');
}
