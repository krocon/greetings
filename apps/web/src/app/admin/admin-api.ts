import { Injectable } from '@angular/core';

export interface AdminCard {
  id: number;
  slug: string;
  recipient: string;
  message: string;
  sender: string;
  createdAt: string;
  /** Ordner der Vorlage in public/. Fehlt bei Karten aus der Zeit mit nur einer Vorlage. */
  template?: string;
}

export interface AdminCardPage {
  /** Alle Treffer, nicht nur die dieser Seite. */
  total: number;
  cards: AdminCard[];
  /** Marke für die nächste Seite oder null am Ende. */
  next: number | null;
}

export type AdminFailure = 'signedOut' | 'unconfigured' | 'locked' | 'missing' | 'unreachable';

export class AdminError extends Error {
  constructor(readonly reason: AdminFailure) {
    super(reason);
  }
}

const FAILURES: Record<number, AdminFailure> = {
  401: 'signedOut',
  404: 'missing',
  429: 'locked',
  503: 'unconfigured',
};

/**
 * Spricht mit /api/admin. Die Anmeldung liegt in einem Cookie, das Skripte nicht lesen können.
 * Der Header weist die Anfrage als eine der eigenen Seite aus, siehe admin-auth.ts in der API.
 */
@Injectable({ providedIn: 'root' })
export class AdminApi {
  async signIn(password: string): Promise<void> {
    await this.send('POST', 'session', { password });
  }

  async signOut(): Promise<void> {
    await this.send('DELETE', 'session');
  }

  async list(search: string, before?: number): Promise<AdminCardPage> {
    const query = new URLSearchParams();
    if (search) query.set('q', search);
    if (before) query.set('before', `${before}`);
    const response = await this.send('GET', `cards?${query}`);
    return response.json();
  }

  async remove(id: number): Promise<void> {
    await this.send('DELETE', `cards/${id}`);
  }

  private async send(method: string, path: string, body?: unknown): Promise<Response> {
    let response: Response;
    try {
      response = await fetch(`/api/admin/${path}`, {
        method,
        headers: {
          'X-Greetings-Admin': '1',
          ...(body ? { 'Content-Type': 'application/json' } : {}),
        },
        body: body ? JSON.stringify(body) : undefined,
        signal: AbortSignal.timeout(8000),
      });
    } catch {
      throw new AdminError('unreachable');
    }
    if (!response.ok) throw new AdminError(FAILURES[response.status] ?? 'unreachable');
    return response;
  }
}
