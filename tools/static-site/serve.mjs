#!/usr/bin/env node
// Kleiner Dateiserver zum Ausprobieren der statischen Fassung auf dem eigenen Rechner. Er tut nur, was
// jeder Webspace auch tut: Dateien ausliefern, bei Ordnern die index.html, bei unbekannten Adressen 404.html.
// Zum Veröffentlichen braucht es ihn nicht, dafür genügt es, den Ausgabeordner hochzuladen.
//
// Aufruf: node tools/static-site/serve.mjs [ordner] [port] [pfad]
// Ohne Angaben: apps/web/dist/static auf http://localhost:4201. HOST=0.0.0.0 macht ihn im eigenen Netz erreichbar.
// Mit einem Pfad wie /cards/ (oder STATIC_PATH=/cards/) liegt die Fassung wie auf einem Webspace in einem
// Unterordner: http://localhost:4201/cards/. Außerhalb davon gibt es dann nichts.

import { createReadStream, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(process.argv[2] ?? join(dirname(fileURLToPath(import.meta.url)), '../../apps/web/dist/static'));
const port = Number(process.argv[3] ?? process.env.STATIC_PORT ?? 4201);
const host = process.env.HOST ?? '127.0.0.1';
/** Ordner der Adresse, unter dem die Dateien liegen: immer mit "/" am Anfang und am Ende. */
const mount = `/${process.argv[4] ?? process.env.STATIC_PATH ?? ''}/`.replace(/\/{2,}/g, '/');

const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json',
  '.txt': 'text/plain; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.jpg': 'image/jpeg',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.mp4': 'video/mp4',
  '.m4a': 'audio/mp4',
  '.woff2': 'font/woff2',
};

const stat = (file) => {
  try {
    return statSync(file);
  } catch {
    return null;
  }
};

createServer((request, response) => {
  let path;
  try {
    path = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
  } catch {
    path = '\0';
  }
  const toFolder = () =>
    response.writeHead(301, { Location: `${path}/${new URL(request.url, 'http://localhost').search}` }).end();
  if (`${path}/` === mount) return toFolder();
  if (!path.startsWith(mount)) {
    response.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }).end('Nicht gefunden');
    return;
  }
  let file = resolve(join(root, path.slice(mount.length)));
  let status = 200;
  if (path.includes('\0') || (file !== root && !file.startsWith(root + sep))) file = '';
  if (file && stat(file)?.isDirectory()) {
    if (!path.endsWith('/')) return toFolder();
    file = join(file, 'index.html');
  }
  if (!file || !stat(file)?.isFile()) {
    file = join(root, '404.html');
    status = 404;
  }
  const info = stat(file);
  if (!info) {
    response.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }).end('Nicht gefunden');
    return;
  }
  const headers = {
    'Content-Type': TYPES[extname(file)] ?? 'application/octet-stream',
    'Accept-Ranges': 'bytes',
    'Cache-Control': 'no-cache',
  };
  // Safari spielt Videos nur ab, wenn der Server Teilabrufe beantwortet.
  const range = status === 200 && /^bytes=(\d*)-(\d*)$/.exec(request.headers.range ?? '');
  let start = 0;
  let end = info.size - 1;
  if (range && (range[1] || range[2])) {
    if (range[1]) {
      start = Number(range[1]);
      if (range[2]) end = Math.min(Number(range[2]), end);
    } else {
      start = Math.max(0, info.size - Number(range[2]));
    }
    if (start > end) {
      response.writeHead(416, { 'Content-Range': `bytes */${info.size}` }).end();
      return;
    }
    status = 206;
    headers['Content-Range'] = `bytes ${start}-${end}/${info.size}`;
  }
  headers['Content-Length'] = info.size ? end - start + 1 : 0;
  response.writeHead(status, headers);
  if (request.method === 'HEAD' || !info.size) response.end();
  else createReadStream(file, { start, end }).pipe(response);
}).listen(port, host, () => {
  console.log(`Statische Winterpost aus ${root}: http://${host === '0.0.0.0' ? 'localhost' : host}:${port}${mount}`);
});
