import type { Provider } from '@nestjs/common';
import { AdminAuth } from './admin-auth.js';
import { AdminCardsService } from './admin-cards.service.js';
import { AdminCardsController, AdminSessionController } from './admin.controller.js';

/** Werden in app.module.ts eingehängt und teilen sich dort den PrismaService. */
export const ADMIN_CONTROLLERS = [AdminSessionController, AdminCardsController];

export const ADMIN_PROVIDERS: Provider[] = [
  AdminCardsService,
  { provide: AdminAuth, useFactory: () => new AdminAuth(process.env.ADMIN_PASSWORD) },
];
