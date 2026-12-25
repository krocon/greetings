import { Module } from '@nestjs/common';
import { ADMIN_CONTROLLERS, ADMIN_PROVIDERS } from './admin/admin.providers.js';
import { CardsController } from './cards/cards.controller.js';
import { CardsService } from './cards/cards.service.js';
import { PrismaService } from './prisma.service.js';

@Module({
  controllers: [CardsController, ...ADMIN_CONTROLLERS],
  providers: [CardsService, PrismaService, ...ADMIN_PROVIDERS],
})
export class AppModule {}
