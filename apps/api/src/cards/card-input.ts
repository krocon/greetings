import { BadRequestException } from '@nestjs/common';

/** Muss zu prisma/schema.prisma und apps/web/src/app/card.ts passen. */
export const CARD_LIMITS = { recipient: 80, message: 400, sender: 80 } as const;

/** Kartenvorlagen. Jede hat ihre Filme in apps/web/public/<name>, die erste ist der Standard. */
export const CARD_TEMPLATES = ['winterwald', 'alpendorf', 'mondnacht', 'winterbach', 'blumenwalzer', 'tastentanz', 'wichtelfest', 'schneeengel', 'heimweg', 'lichtersalat', 'kaminpanne', 'silvesternacht', 'neujahrsweg', 'grandhotel', 'mitternachtskuss', 'neujahrsstaendchen', 'schafspelz', 'koenigstein', 'kullerei', 'lichtbluete', 'funkelstart', 'wunderkerze', 'schlosshotel'] as const;
export type CardTemplate = (typeof CARD_TEMPLATES)[number];

type Field = keyof typeof CARD_LIMITS;
export type CardInput = Record<Field, string> & { template: CardTemplate };

const LABELS: Record<Field, string> = {
  recipient: 'Empfängername',
  message: 'Grußtext',
  sender: 'Absendername',
};

/** Prüft den Request-Body und liefert bereinigten reinen Text. Leere Felder sind erlaubt, ohne Vorlage gilt die erste. */
export function parseCardInput(body: unknown): CardInput {
  const source = (typeof body === 'object' && body !== null ? body : {}) as Record<string, unknown>;
  const read = (field: Field): string => {
    const value = source[field];
    if (typeof value !== 'string') {
      throw new BadRequestException(`${LABELS[field]} fehlt.`);
    }
    const text = cleanText(value, field === 'message');
    if (text.length > CARD_LIMITS[field]) {
      throw new BadRequestException(
        `${LABELS[field]} darf höchstens ${CARD_LIMITS[field]} Zeichen lang sein.`,
      );
    }
    return text;
  };
  return {
    recipient: read('recipient'),
    message: read('message'),
    sender: read('sender'),
    template: readTemplate(source['template']),
  };
}

function readTemplate(value: unknown): CardTemplate {
  if (value === undefined) return CARD_TEMPLATES[0];
  const template = CARD_TEMPLATES.find((name) => name === value);
  if (!template) throw new BadRequestException('Diese Kartenvorlage gibt es nicht.');
  return template;
}

function cleanText(value: string, multiline: boolean): string {
  const text = value.toWellFormed().replace(/\r\n?/g, '\n').replace(/\t/g, ' ');
  return (multiline ? text : text.replace(/\s+/g, ' '))
    // Steuerzeichen außer Zeilenumbruch entfernen. PostgreSQL lehnt NUL in Texten ab.
    .replace(/[\u0000-\u0009\u000b-\u001f\u007f-\u009f]/g, '')
    .trim();
}
