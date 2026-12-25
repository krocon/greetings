export type Measure = (text: string) => number;

/** Bricht Text wie in der Karte um: Zeilenumbrüche bleiben, zu lange Wörter werden geteilt. */
export function wrapText(text: string, maxWidth: number, measure: Measure): string[] {
  return text.split('\n').flatMap((paragraph) => {
    const lines: string[] = [];
    let line = '';
    for (const word of paragraph.split(/[ \t]+/).filter(Boolean)) {
      const candidate = line ? `${line} ${word}` : word;
      if (measure(candidate) <= maxWidth) {
        line = candidate;
        continue;
      }
      if (line) lines.push(line);
      line = '';
      for (const char of graphemes(word)) {
        if (line && measure(line + char) > maxWidth) {
          lines.push(line);
          line = '';
        }
        line += char;
      }
    }
    lines.push(line);
    return lines;
  });
}

/** Zerlegt in sichtbare Zeichen, damit zusammengesetzte Emojis ganz bleiben. */
function graphemes(text: string): string[] {
  return [...new Intl.Segmenter('de', { granularity: 'grapheme' }).segment(text)].map(
    ({ segment }) => segment,
  );
}
