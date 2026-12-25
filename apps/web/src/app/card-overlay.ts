import { CardTemplate } from './card-template';

/** Was über dem Bild einer Karte schwebt: Schnee, Glühwürmchen oder nichts. */
export type CardOverlay = 'snow' | 'fireflies' | 'none';

/**
 * Hier legt jede Vorlage fest, was über ihrem Bild schwebt. Das gilt für die Karte (card-view)
 * und für das MP4 (video-export/render-card.ts). Wer hier nicht steht, bekommt Schnee.
 */
const OVERLAYS: Partial<Record<CardTemplate, CardOverlay>> = {
  wichtelfest: 'fireflies',
  blumenwalzer: 'none',
  tastentanz: 'none',
  heimweg: 'none',
  silvesternacht: 'none',
  grandhotel: 'none',
  neujahrsstaendchen: 'none',
  schafspelz: 'none',
  koenigstein: 'none',
  funkelstart: 'none',
  kullerei: 'none',
  lichtbluete: 'none',
  schlosshotel: 'none',
};

export function cardOverlay(template: CardTemplate): CardOverlay {
  return OVERLAYS[template] ?? 'snow';
}
