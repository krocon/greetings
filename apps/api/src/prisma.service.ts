import { Injectable, type OnApplicationShutdown } from '@nestjs/common';
import { PrismaPg } from '@prisma/adapter-pg';
import { PrismaClient } from './generated/prisma/client.js';

@Injectable()
export class PrismaService extends PrismaClient implements OnApplicationShutdown {
  constructor() {
    const connectionString = process.env.DATABASE_URL;
    if (!connectionString) {
      throw new Error('DATABASE_URL fehlt. Lege die Datei .env an: cp .env.example .env');
    }
    super({ adapter: new PrismaPg({ connectionString }) });
  }

  async onApplicationShutdown() {
    await this.$disconnect();
  }
}
