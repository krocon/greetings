import { describe, expect, it } from 'vitest';
import { ADMIN_COOKIE, ADMIN_HEADER, AdminAuth, readCookie, sessionCookie } from './admin-auth.js';

const PASSWORD = 'ein-langes-testpasswort';
const MINUTE = 60_000;
const HOUR = 60 * MINUTE;

function setup(password: string | undefined = PASSWORD) {
  const clock = { now: Date.UTC(2026, 11, 24, 20) };
  return { auth: new AdminAuth(password, () => clock.now), clock };
}

function request(token?: string) {
  return { [ADMIN_HEADER]: '1', ...(token ? { cookie: `${ADMIN_COOKIE}=${token}` } : {}) };
}

function login(auth: AdminAuth, password: unknown = PASSWORD): string {
  const result = auth.login(password);
  if (result.status !== 'ok') throw new Error(`Anmeldung abgelehnt: ${result.status}`);
  return result.token;
}

describe('AdminAuth', () => {
  it('lässt eine Anfrage mit gültiger Anmeldung durch', () => {
    const { auth } = setup();
    expect(auth.check(request(login(auth)), true)).toBe('ok');
  });

  it('weist Anfragen ohne Anmeldung ab', () => {
    const { auth } = setup();
    expect(auth.check(request(), true)).toBe('anonymous');
    expect(auth.check(request('irgendwas'), true)).toBe('anonymous');
  });

  it.each(['falsches-passwort!', '', undefined, null, 5, { length: 23 }, [PASSWORD]])(
    'lehnt das Passwort %j ab',
    (password) => {
      expect(setup().auth.login(password)).toEqual({ status: 'wrong' });
    },
  );

  it('beendet die Anmeldung nach acht Stunden', () => {
    const { auth, clock } = setup();
    const token = login(auth);
    clock.now += 8 * HOUR - 1;
    expect(auth.check(request(token), true)).toBe('ok');
    clock.now += 1;
    expect(auth.check(request(token), true)).toBe('anonymous');
  });

  it('erkennt eine nachträglich verlängerte Anmeldung', () => {
    const { auth, clock } = setup();
    const [expires, signature] = login(auth).split('.');
    clock.now += 9 * HOUR;
    const forged = `${Number(expires) + 24 * HOUR}.${signature}`;
    expect(auth.check(request(forged), true)).toBe('anonymous');
  });

  it('nimmt keine Anmeldung an, die mit einem anderen Passwort entstanden ist', () => {
    const other = setup('ein-ganz-anderes-passwort').auth;
    const token = login(other, 'ein-ganz-anderes-passwort');
    expect(setup().auth.check(request(token), true)).toBe('anonymous');
  });

  it('verlangt den eigenen Header, damit fremde Seiten keine Anfragen auslösen können', () => {
    const { auth } = setup();
    const cookie = `${ADMIN_COOKIE}=${login(auth)}`;
    expect(auth.check({ cookie }, true)).toBe('foreign');
    expect(auth.check({}, false)).toBe('foreign');
    expect(auth.check({ [ADMIN_HEADER]: '1' }, false)).toBe('ok');
  });

  it.each([undefined, '', 'zu-kurz'])('bleibt mit dem Passwort %j abgeschaltet', (password) => {
    const auth = new AdminAuth(password);
    expect(auth.check(request(), false)).toBe('unconfigured');
    expect(auth.check(request(), true)).toBe('unconfigured');
    expect(auth.login(password)).toEqual({ status: 'wrong' });
  });

  it('sperrt nach fünf Fehlversuchen auch das richtige Passwort', () => {
    const { auth } = setup();
    for (let attempt = 0; attempt < 5; attempt++) {
      expect(auth.login('falsches-passwort!')).toEqual({ status: 'wrong' });
    }
    expect(auth.login(PASSWORD)).toEqual({ status: 'locked' });
  });

  it('gibt die Anmeldung fünf Minuten nach den Fehlversuchen wieder frei', () => {
    const { auth, clock } = setup();
    for (let attempt = 0; attempt < 5; attempt++) auth.login('falsches-passwort!');
    clock.now += 5 * MINUTE;
    expect(auth.login(PASSWORD).status).toBe('ok');
  });

  it('vergisst Fehlversuche nach einer erfolgreichen Anmeldung', () => {
    const { auth } = setup();
    for (let attempt = 0; attempt < 4; attempt++) auth.login('falsches-passwort!');
    login(auth);
    for (let attempt = 0; attempt < 4; attempt++) auth.login('falsches-passwort!');
    expect(auth.login(PASSWORD).status).toBe('ok');
  });
});

describe('readCookie', () => {
  it('findet das Cookie zwischen anderen', () => {
    expect(readCookie('a=1; greetings_admin=123.abc; b=2', 'greetings_admin')).toBe('123.abc');
  });

  it('liefert nichts, wenn das Cookie fehlt', () => {
    expect(readCookie(undefined, 'greetings_admin')).toBeUndefined();
    expect(readCookie('xgreetings_admin=1; other=2', 'greetings_admin')).toBeUndefined();
  });
});

describe('sessionCookie', () => {
  it('ist für Skripte unsichtbar und gilt nur für die Admin-API der eigenen Seite', () => {
    expect(sessionCookie('123.abc', false)).toBe(
      'greetings_admin=123.abc; Path=/api/admin; HttpOnly; SameSite=Strict; Max-Age=28800',
    );
  });

  it('wird über HTTPS nur verschlüsselt gesendet', () => {
    expect(sessionCookie('123.abc', true)).toMatch(/; Secure$/);
  });

  it('löscht das Cookie beim Abmelden', () => {
    expect(sessionCookie(null, false)).toBe(
      'greetings_admin=; Path=/api/admin; HttpOnly; SameSite=Strict; Max-Age=0',
    );
  });
});
