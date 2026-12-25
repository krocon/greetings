import { CardTemplate } from './card-template';

/**
 * Labels der Kartenvorlagen, in der Reihenfolge der Anzeige. Ein neues Label hier eintragen,
 * TypeScript meldet dann jede Sprache in i18n/texts/, in der die Übersetzung fehlt.
 */
export const CARD_LABELS = [
  // Feste und Jahreszeit
  'christmas',
  'newYear',
  'easter',
  'hanukkah',
  'passover',
  'eid',
  'jewishHoliday',
  'muslimHoliday',
  'winterGreeting',
  // Persönliche Anlässe
  'birthday',
  'sympathy',
  'thankYou',
  'newBaby',
  'thinkingOfYou',
  'bonVoyage',
  'weddingAnniversary',
  'newHome',
  'sayingHi',
  'goodLuckRetirement',
  'getWell',
  'congratulations',
] as const;

export type CardLabel = (typeof CARD_LABELS)[number];

export const TEMPLATE_LABELS: Record<CardTemplate, readonly CardLabel[]> = {
  winterwald: ['christmas', 'winterGreeting'],
  alpendorf: ['christmas', 'winterGreeting'],
  mondnacht: ['christmas', 'winterGreeting'],
  winterbach: ['christmas', 'winterGreeting'],
  schneeengel: ['christmas', 'winterGreeting'],
  wichtelfest: ['birthday'],
  blumenwalzer: ['thankYou', 'birthday', 'getWell', 'thinkingOfYou', 'congratulations', 'weddingAnniversary'],
  tastentanz: ['thankYou', 'thinkingOfYou', 'sayingHi'],
  heimweg: ['newHome', 'thinkingOfYou', 'sayingHi', 'thankYou'],
  lichtersalat: ['christmas', 'winterGreeting'],
  kaminpanne: ['christmas', 'winterGreeting'],
  silvesternacht: ['newYear', 'winterGreeting'],
  neujahrsweg: ['newYear', 'winterGreeting'],
  grandhotel: ['newYear'],
  mitternachtskuss: ['newYear'],
  neujahrsstaendchen: ['newYear'],
  schafspelz: ['easter'],
  koenigstein: ['newYear'],
  funkelstart: ['newYear', 'winterGreeting'],
  wunderkerze: ['newYear', 'winterGreeting'],
  schlosshotel: ['newYear', 'winterGreeting'],
  kullerei: ['easter'],
  lichtbluete: ['newYear'],
};

/**
 * Labels, nach denen sich filtern lässt. Ein Label ohne Karte oder eines,
 * das alle Karten tragen, würde nichts eingrenzen und erscheint deshalb nicht.
 */
export function filterLabels(labelSets: readonly (readonly CardLabel[])[]): CardLabel[] {
  return CARD_LABELS.filter((label) => {
    const count = labelSets.filter((labels) => labels.includes(label)).length;
    return count > 0 && count < labelSets.length;
  });
}
