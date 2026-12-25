import { Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../prisma.service.js';
import type { CardInput } from './card-input.js';
import { cardYear } from './card-year.js';
import { createSlug, isSlug } from './slug.js';

const PUBLIC_FIELDS = { slug: true, recipient: true, message: true, sender: true, template: true, createdAt: true } as const;

/** Nach außen geht nicht das Anlegedatum, sondern nur das Jahr, das die Karte auf ihrem Motiv zeigt. */
function publicCard<T extends { createdAt: Date }>({ createdAt, ...card }: T) {
  return { ...card, year: cardYear(createdAt) };
}

@Injectable()
export class CardsService {
  constructor(private readonly prisma: PrismaService) {}

  async create(input: CardInput) {
    const card = await this.prisma.card.create({
      data: { ...input, slug: createSlug() },
      select: PUBLIC_FIELDS,
    });
    return publicCard(card);
  }

  async find(slug: string) {
    const card = isSlug(slug)
      ? await this.prisma.card.findUnique({ where: { slug }, select: PUBLIC_FIELDS })
      : null;
    if (!card) throw new NotFoundException('Diese Karte gibt es nicht.');
    return publicCard(card);
  }
}
