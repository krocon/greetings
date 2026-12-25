/**
 * Das Jahr, das eine Karte auf ihrem Motiv zeigt (Vorlagen mit Jahreszahl, etwa "grandhotel").
 * Eine im Januar angelegte Karte gehört zum gerade begonnenen Jahr, jede spätere zum kommenden.
 * Es hängt nur am Anlegedatum: Eine gespeicherte Karte behält ihr Jahr für immer.
 * Muss zu apps/web/src/app/card-year.ts passen, dort gilt dieselbe Regel für die Vorschau im Editor.
 */
export function cardYear(createdAt: Date): number {
  const year = createdAt.getUTCFullYear();
  return createdAt.getUTCMonth() === 0 ? year : year + 1;
}
