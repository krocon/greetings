import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Admin } from './admin';
import { AdminCard } from './admin-api';

const PASSWORD = 'ein-langes-testpasswort';
const PAGE_SIZE = 2;

const card = (id: number, changes: Partial<AdminCard> = {}): AdminCard => ({
  id,
  slug: `${id}`.padStart(22, 'A'),
  recipient: `Liebe Frieda ${id}`,
  message: `Gruß Nummer ${id}`,
  sender: `Dein Jonte ${id}`,
  createdAt: '2026-12-24T19:05:00.000Z',
  ...changes,
});

/** Verhält sich wie die Admin-API, hält die Karten aber im Arbeitsspeicher. */
function fakeServer({ cards = [card(1), card(2)], configured = true, signedIn = false } = {}) {
  const requests: string[] = [];
  const reply = (status: number, body?: unknown) =>
    new Response(body === undefined ? null : JSON.stringify(body), { status });

  vi.stubGlobal('fetch', async (input: string, init: RequestInit = {}) => {
    const method = init.method ?? 'GET';
    const url = new URL(input, 'http://localhost');
    requests.push(`${method} ${url.pathname}${url.search}`);
    if (!configured) return reply(503, { message: 'nicht eingerichtet' });
    if (new Headers(init.headers).get('x-greetings-admin') !== '1') return reply(403);

    if (url.pathname === '/api/admin/session') {
      if (method === 'DELETE') signedIn = false;
      else if (JSON.parse(String(init.body)).password !== PASSWORD) return reply(401);
      else signedIn = true;
      return reply(204);
    }
    if (!signedIn) return reply(401);
    if (method === 'DELETE') {
      const index = cards.findIndex((stored) => `/api/admin/cards/${stored.id}` === url.pathname);
      if (index < 0) return reply(404);
      cards.splice(index, 1);
      return reply(204);
    }
    const search = (url.searchParams.get('q') ?? '').toLowerCase();
    const before = Number(url.searchParams.get('before') ?? Infinity);
    const found = cards
      .filter((stored) => `${stored.recipient} ${stored.message} ${stored.sender}`.toLowerCase().includes(search))
      .sort((a, b) => b.id - a.id);
    const page = found.filter((stored) => stored.id < before).slice(0, PAGE_SIZE + 1);
    return reply(200, {
      total: found.length,
      cards: page.slice(0, PAGE_SIZE),
      next: page.length > PAGE_SIZE ? page[PAGE_SIZE - 1].id : null,
    });
  });

  return { cards, requests, expire: () => (signedIn = false) };
}

function open() {
  const element: HTMLElement = TestBed.createComponent(Admin).nativeElement;
  const page = {
    element,
    text: () => (element.textContent ?? '').replace(/\s+/g, ' ').trim(),
    heading: () => element.querySelector('h1')?.textContent?.trim(),
    recipients: () => [...element.querySelectorAll('.recipient')].map((node) => node.textContent?.trim()),
    button: (label: string, within: ParentNode = element) => {
      const found = [...within.querySelectorAll('button')].find((node) => node.textContent?.trim() === label);
      if (!found) throw new Error(`Kein Knopf „${label}“ in: ${page.text()}`);
      return found;
    },
    fill: (selector: string, value: string) => {
      const input = element.querySelector<HTMLInputElement>(selector);
      if (!input) throw new Error(`Kein Feld ${selector} in: ${page.text()}`);
      input.value = value;
      input.dispatchEvent(new Event('input'));
    },
    signIn: async (password = PASSWORD) => {
      await vi.waitFor(() => page.fill('input[type=password]', password));
      page.button('Anmelden').click();
    },
  };
  return page;
}

describe('Admin', () => {
  beforeEach(() => TestBed.configureTestingModule({ providers: [provideRouter([])] }));
  afterEach(() => vi.unstubAllGlobals());

  it('fragt ohne Anmeldung nach dem Passwort und zeigt keine Karte', async () => {
    fakeServer();
    const page = open();

    await vi.waitFor(() => expect(page.heading()).toBe('Kartenverwaltung'));
    expect(page.element.querySelector('input[type=password]')).not.toBeNull();
    expect(page.text()).not.toMatch(/Frieda|Gruß|Jonte/);
  });

  it('zeigt nach der Anmeldung die Karten als reinen Text, neueste zuerst', async () => {
    fakeServer({ cards: [card(1), card(2, { message: '<b>Fetter</b> Gruß' })] });
    const page = open();

    await page.signIn();

    await vi.waitFor(() => expect(page.recipients()).toEqual(['Liebe Frieda 2', 'Liebe Frieda 1']));
    expect(page.heading()).toBe('Gespeicherte Karten');
    expect(page.text()).toContain('2 Karten');
    expect(page.element.querySelector('.message')?.textContent).toBe('<b>Fetter</b> Gruß');
    expect(page.element.querySelector('.message b')).toBeNull();
    const link = page.element.querySelector<HTMLAnchorElement>('.card a');
    expect(link?.getAttribute('href')).toBe('/karte/AAAAAAAAAAAAAAAAAAAAA2');
  });

  it('zeigt auch Karten ohne Namen und Gruß und nennt ihre Vorlage', async () => {
    fakeServer({
      signedIn: true,
      cards: [card(1, { recipient: '', message: '', sender: '', template: 'alpendorf' })],
    });
    const page = open();

    await vi.waitFor(() => expect(page.text()).toContain('Karte ohne Text'));
    expect(page.text()).toContain('Alpendorf');
    expect(page.element.querySelector('.card img')?.getAttribute('src')).toBe('/alpendorf/hoch-ende.jpg');

    page.button('Löschen').click();
    await vi.waitFor(() => page.button('Endgültig löschen').click());
    await vi.waitFor(() => expect(page.text()).toContain('Die Karte ist gelöscht.'));
  });

  it('zeigt die Karten sofort, wenn die Anmeldung noch gilt', async () => {
    fakeServer({ signedIn: true });
    const page = open();

    await vi.waitFor(() => expect(page.recipients()).toHaveLength(2));
    expect(page.element.querySelector('input[type=password]')).toBeNull();
  });

  it('meldet ein falsches Passwort und bleibt bei der Anmeldung', async () => {
    fakeServer();
    const page = open();

    await page.signIn('falsches-passwort!');

    await vi.waitFor(() => expect(page.text()).toContain('Das Passwort stimmt nicht.'));
    expect(page.recipients()).toEqual([]);
  });

  it('löscht eine Karte erst nach der Rückfrage', async () => {
    const server = fakeServer({ signedIn: true });
    const page = open();
    await vi.waitFor(() => expect(page.recipients()).toHaveLength(2));
    const first = page.element.querySelector('.card')!;

    page.button('Löschen', first).click();
    await vi.waitFor(() => page.button('Abbrechen', first).click());
    await vi.waitFor(() => expect(first.textContent).not.toContain('Endgültig löschen'));
    expect(server.cards).toHaveLength(2);

    page.button('Löschen', first).click();
    await vi.waitFor(() => page.button('Endgültig löschen', first).click());

    await vi.waitFor(() => expect(page.recipients()).toEqual(['Liebe Frieda 1']));
    expect(server.requests.filter((request) => request.startsWith('DELETE'))).toEqual([
      'DELETE /api/admin/cards/2',
    ]);
    expect(page.text()).toContain('1 Karte');
    expect(page.text()).toContain('Die Karte „Liebe Frieda 2“ ist gelöscht.');
  });

  it('sucht nach Namen und Text', async () => {
    fakeServer({ signedIn: true, cards: [card(1), card(2, { sender: 'Deine Oma Inge' }), card(3)] });
    const page = open();
    await vi.waitFor(() => expect(page.recipients()).toHaveLength(2));

    page.fill('input[type=search]', 'inge');
    page.button('Suchen').click();

    await vi.waitFor(() => expect(page.recipients()).toEqual(['Liebe Frieda 2']));
    expect(page.text()).toContain('1 Treffer');
  });

  it('sagt, wenn die Suche nichts findet', async () => {
    fakeServer({ signedIn: true });
    const page = open();
    await vi.waitFor(() => expect(page.recipients()).toHaveLength(2));

    page.fill('input[type=search]', 'Rumpelstilzchen');
    page.button('Suchen').click();

    await vi.waitFor(() => expect(page.text()).toContain('Keine Karte passt zu „Rumpelstilzchen“.'));
  });

  it('lädt weitere Karten nach', async () => {
    fakeServer({ signedIn: true, cards: [card(1), card(2), card(3)] });
    const page = open();
    await vi.waitFor(() => expect(page.recipients()).toEqual(['Liebe Frieda 3', 'Liebe Frieda 2']));
    expect(page.text()).toContain('3 Karten');

    page.button('Weitere Karten laden').click();

    await vi.waitFor(() =>
      expect(page.recipients()).toEqual(['Liebe Frieda 3', 'Liebe Frieda 2', 'Liebe Frieda 1']),
    );
    expect(page.text()).not.toContain('Weitere Karten laden');
  });

  it('fragt erneut nach dem Passwort, wenn die Anmeldung abgelaufen ist', async () => {
    const server = fakeServer({ signedIn: true });
    const page = open();
    await vi.waitFor(() => expect(page.recipients()).toHaveLength(2));
    const first = page.element.querySelector('.card')!;
    server.expire();

    page.button('Löschen', first).click();
    await vi.waitFor(() => page.button('Endgültig löschen', first).click());

    await vi.waitFor(() => expect(page.text()).toContain('Deine Anmeldung ist abgelaufen.'));
    expect(page.recipients()).toEqual([]);
    expect(server.cards).toHaveLength(2);
  });

  it('meldet ab und zeigt danach keine Karte mehr', async () => {
    fakeServer({ signedIn: true });
    const page = open();
    await vi.waitFor(() => expect(page.recipients()).toHaveLength(2));

    page.button('Abmelden').click();

    await vi.waitFor(() => expect(page.heading()).toBe('Kartenverwaltung'));
    expect(page.text()).not.toMatch(/Frieda|Gruß|Jonte/);
  });

  it('erklärt, wie der Admin-Bereich eingerichtet wird', async () => {
    fakeServer({ configured: false });
    const page = open();

    await vi.waitFor(() => expect(page.text()).toContain('ADMIN_PASSWORD'));
    expect(page.element.querySelector('input[type=password]')).toBeNull();
  });
});
