import { Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../prisma.service.js';
import { type ListQuery, literalPattern } from './admin-query.js';

const PAGE_SIZE = 50;

@Injectable()
export class AdminCardsService {
  constructor(private readonly prisma: PrismaService) {}

  /**
   * Neueste zuerst, mit allen Spalten: Was später an Card dazukommt, sieht die Verwaltung sofort.
   * total zählt alle Treffer der Suche, nicht nur die gelieferte Seite.
   */
  async list({ search, before }: ListQuery) {
    const contains = { contains: literalPattern(search), mode: 'insensitive' as const };
    const where = search
      ? { OR: [{ recipient: contains }, { sender: contains }, { message: contains }] }
      : {};
    const [total, found] = await Promise.all([
      this.prisma.card.count({ where }),
      this.prisma.card.findMany({
        where: before ? { ...where, id: { lt: before } } : where,
        orderBy: { id: 'desc' },
        // Eine Karte mehr zeigt, ob es eine weitere Seite gibt.
        take: PAGE_SIZE + 1,
      }),
    ]);
    const cards = found.slice(0, PAGE_SIZE);
    return { total, cards, next: found.length > PAGE_SIZE ? cards[PAGE_SIZE - 1].id : null };
  }

  async remove(id: number) {
    const { count } = await this.prisma.card.deleteMany({ where: { id } });
    if (!count) throw new NotFoundException('Diese Karte gibt es nicht.');
  }
}
