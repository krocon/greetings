import { randomBytes } from 'node:crypto';

/** 128 Bit aus dem kryptografischen Zufallsgenerator, als 22 URL-sichere Zeichen. */
export function createSlug(): string {
  return randomBytes(16).toString('base64url');
}

export function isSlug(value: string): boolean {
  return /^[\w-]{22}$/.test(value);
}
