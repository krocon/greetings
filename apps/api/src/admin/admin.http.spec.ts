import 'reflect-metadata';
import { type INestApplication, Module } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import type { AddressInfo } from 'node:net';
import { afterEach, describe, expect, it } from 'vitest';
import { PrismaService } from '../prisma.service.js';
import { ADMIN_CONTROLLERS, ADMIN_PROVIDERS } from './admin.providers.js';

const PASSWORD = 'ein-langes-testpasswort';
const HEADER = { 'X-Greetings-Admin': '1' };

interface StoredCard {
  id: number;
  slug: string;
  recipient: string;
  message: string;
  sender: string;
  createdAt: Date;
}

const card = (id: number): StoredCard => ({
  id,
  slug: `${id}`.padStart(22, 'A'),
  recipient: `Empfängerin ${id}`,
  message: `Privater Gruß ${id}`,
  sender: `Absender ${id}`,
  createdAt: new Date(Date.UTC(2026, 11, 24, 12, id)),
});

let app: INestApplication | undefined;

/** Startet nur die Admin-Routen mit einem Kartenspeicher im Arbeitsspeicher. */
async function start(password: string | null = PASSWORD) {
  const cards = [card(1), card(2)];
  const prisma = {
    card: {
      count: async () => cards.length,
      findMany: async () => cards.toReversed(),
      deleteMany: async ({ where }: { where: { id: number } }) => {
        const index = cards.findIndex((stored) => stored.id === where.id);
        if (index >= 0) cards.splice(index, 1);
        return { count: index >= 0 ? 1 : 0 };
      },
    },
  };

  @Module({
    controllers: ADMIN_CONTROLLERS,
    providers: [...ADMIN_PROVIDERS, { provide: PrismaService, useValue: prisma }],
  })
  class AdminTestModule {}

  const before = process.env.ADMIN_PASSWORD;
  if (password === null) delete process.env.ADMIN_PASSWORD;
  else process.env.ADMIN_PASSWORD = password;
  try {
    app = await NestFactory.create(AdminTestModule, { logger: false });
    await app.listen(0, '127.0.0.1');
  } finally {
    if (before === undefined) delete process.env.ADMIN_PASSWORD;
    else process.env.ADMIN_PASSWORD = before;
  }
  const { port } = app.getHttpServer().address() as AddressInfo;
  const call = (method: string, path: string, headers: Record<string, string> = {}, body?: unknown) =>
    fetch(`http://127.0.0.1:${port}${path}`, {
      method,
      headers: { ...headers, ...(body ? { 'Content-Type': 'application/json' } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });

  const login = async () => {
    const response = await call('POST', '/admin/session', HEADER, { password: PASSWORD });
    const cookie = response.headers.get('set-cookie')?.split(';')[0] ?? '';
    return { response, session: { ...HEADER, Cookie: cookie } };
  };

  return { cards, call, login };
}

afterEach(async () => {
  await app?.close();
  app = undefined;
});

describe('Admin-API', () => {
  it.each([
    ['GET', '/admin/cards'],
    ['DELETE', '/admin/cards/1'],
  ])('verweigert %s %s ohne Anmeldung', async (method, path) => {
    const { cards, call } = await start();

    const response = await call(method, path, HEADER);

    expect(response.status).toBe(401);
    expect(await response.text()).not.toMatch(/Privat|Empfängerin|Absender/);
    expect(cards).toHaveLength(2);
  });

  it('verweigert Anfragen ohne den Header der Admin-Seite, auch mit Anmeldung', async () => {
    const { cards, call, login } = await start();
    const { session } = await login();

    const response = await call('DELETE', '/admin/cards/1', { Cookie: session.Cookie });

    expect(response.status).toBe(403);
    expect(cards).toHaveLength(2);
  });

  it('meldet mit dem richtigen Passwort an und zeigt die Karten, neueste zuerst', async () => {
    const { call, login } = await start();
    const { response, session } = await login();
    expect(response.status).toBe(204);
    expect(response.headers.get('set-cookie')).toMatch(/HttpOnly; SameSite=Strict/);

    const list = await call('GET', '/admin/cards', session);

    expect(list.status).toBe(200);
    expect(list.headers.get('cache-control')).toBe('private, no-store');
    const body = await list.json();
    expect(body).toMatchObject({ total: 2, next: null });
    expect(body.cards.map((entry: StoredCard) => entry.id)).toEqual([2, 1]);
    expect(body.cards[0]).toEqual({ ...card(2), createdAt: card(2).createdAt.toISOString() });
  });

  it('gibt bei falschem Passwort keine Anmeldung aus', async () => {
    const { call } = await start();

    const response = await call('POST', '/admin/session', HEADER, { password: 'falsches-passwort!' });

    expect(response.status).toBe(401);
    expect(response.headers.get('set-cookie')).toBeNull();
    expect((await response.json()).message).toBe('Das Passwort stimmt nicht.');
  });

  it('bremst nach fünf Fehlversuchen', async () => {
    const { call, login } = await start();
    for (let attempt = 0; attempt < 5; attempt++) {
      await call('POST', '/admin/session', HEADER, { password: 'falsches-passwort!' });
    }

    const { response } = await login();

    expect(response.status).toBe(429);
    expect(response.headers.get('set-cookie')).toBeNull();
  });

  it('löscht eine Karte und meldet eine schon gelöschte als unbekannt', async () => {
    const { cards, call, login } = await start();
    const { session } = await login();

    expect((await call('DELETE', '/admin/cards/1', session)).status).toBe(204);
    expect(cards.map((stored) => stored.id)).toEqual([2]);
    expect((await call('DELETE', '/admin/cards/1', session)).status).toBe(404);
    expect((await call('DELETE', '/admin/cards/abc', session)).status).toBe(404);
    expect(cards.map((stored) => stored.id)).toEqual([2]);
  });

  it('löscht beim Abmelden das Cookie', async () => {
    const { call, login } = await start();
    const { session } = await login();

    const response = await call('DELETE', '/admin/session', session);

    expect(response.status).toBe(204);
    expect(response.headers.get('set-cookie')).toMatch(/^greetings_admin=; .*Max-Age=0/);
  });

  it('bleibt ohne ADMIN_PASSWORD geschlossen', async () => {
    const { call } = await start(null);

    const list = await call('GET', '/admin/cards', HEADER);
    const login = await call('POST', '/admin/session', HEADER, { password: '' });

    expect(list.status).toBe(503);
    expect(login.status).toBe(503);
    expect((await login.json()).message).toContain('ADMIN_PASSWORD');
  });
});
