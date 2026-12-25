import { createHash, createHmac, timingSafeEqual } from 'node:crypto';

export const ADMIN_COOKIE = 'greetings_admin';
/**
 * Formulare und Links fremder Seiten können keine eigenen Header setzen, und fetch() von einer
 * anderen Adresse scheitert daran, dass die API kein CORS erlaubt. Das Cookie allein reicht nicht:
 * SameSite unterscheidet keine Ports, ein anderes Programm auf localhost gälte als dieselbe Seite.
 */
export const ADMIN_HEADER = 'x-greetings-admin';
export const MIN_PASSWORD_LENGTH = 12;

const SESSION_MS = 8 * 60 * 60 * 1000;
const MAX_FAILURES = 5;
const FAILURE_WINDOW_MS = 5 * 60 * 1000;

type Headers = Record<string, string | string[] | undefined>;

export type LoginResult = { status: 'ok'; token: string } | { status: 'wrong' | 'locked' };
export type Access = 'ok' | 'unconfigured' | 'foreign' | 'anonymous';

/**
 * Zugangsschutz für den Admin-Bereich mit einem einzigen Passwort aus der Umgebung.
 * Die Anmeldung ist ein signiertes Ablaufdatum und übersteht damit Neustarts der API.
 * Abmelden löscht nur das Cookie, die Signatur selbst bleibt bis zum Ablauf gültig.
 */
export class AdminAuth {
  private readonly password: string;
  private failures: number[] = [];

  constructor(
    password: string | undefined,
    private readonly now: () => number = Date.now,
  ) {
    this.password = password ?? '';
  }

  /** Ohne ausreichend langes Passwort bleibt der Admin-Bereich geschlossen. */
  get configured(): boolean {
    return this.password.length >= MIN_PASSWORD_LENGTH;
  }

  login(password: unknown): LoginResult {
    if (!this.configured) return { status: 'wrong' };
    const now = this.now();
    this.failures = this.failures.filter((time) => now - time < FAILURE_WINDOW_MS);
    if (this.failures.length >= MAX_FAILURES) return { status: 'locked' };
    if (typeof password !== 'string' || !sameText(password, this.password)) {
      this.failures.push(now);
      return { status: 'wrong' };
    }
    this.failures = [];
    const expires = now + SESSION_MS;
    return { status: 'ok', token: `${expires}.${this.sign(expires)}` };
  }

  /** Prüft eine Anfrage an die Admin-API. Nur die Anmeldung selbst kommt ohne Sitzung aus. */
  check(headers: Headers, needsSession: boolean): Access {
    if (!this.configured) return 'unconfigured';
    if (headers[ADMIN_HEADER] !== '1') return 'foreign';
    if (!needsSession) return 'ok';
    const cookies = headers['cookie'];
    const token = readCookie(typeof cookies === 'string' ? cookies : undefined, ADMIN_COOKIE);
    return token && this.isValid(token) ? 'ok' : 'anonymous';
  }

  private isValid(token: string): boolean {
    const match = /^(\d{1,15})\.([\w-]{43})$/.exec(token);
    if (!match) return false;
    const expires = Number(match[1]);
    return expires > this.now() && sameText(match[2], this.sign(expires));
  }

  private sign(expires: number): string {
    return createHmac('sha256', this.password).update(`greetings-admin:${expires}`).digest('base64url');
  }
}

/** Vergleich ohne Rückschluss über die Laufzeit, auch bei unterschiedlicher Länge. */
function sameText(a: string, b: string): boolean {
  const digest = (text: string) => createHash('sha256').update(text).digest();
  return timingSafeEqual(digest(a), digest(b));
}

export function readCookie(header: string | undefined, name: string): string | undefined {
  for (const part of header?.split(';') ?? []) {
    const [key, ...value] = part.trim().split('=');
    if (key === name) return value.join('=');
  }
  return undefined;
}

/** Ohne Token entsteht ein Cookie, das das vorhandene sofort löscht. */
export function sessionCookie(token: string | null, secure: boolean): string {
  const maxAge = token ? SESSION_MS / 1000 : 0;
  return (
    `${ADMIN_COOKIE}=${token ?? ''}; Path=/api/admin; HttpOnly; SameSite=Strict; Max-Age=${maxAge}` +
    (secure ? '; Secure' : '')
  );
}
