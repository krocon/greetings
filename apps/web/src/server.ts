import {
  AngularNodeAppEngine,
  createNodeRequestHandler,
  isMainModule,
  writeResponseToNodeResponse,
} from '@angular/ssr/node';
import express from 'express';
import { request } from 'node:http';
import { join } from 'node:path';
import { apiUrl } from './server-env';

const browserDistFolder = join(import.meta.dirname, '../browser');

const app = express();
const angularApp = new AngularNodeAppEngine();

/** Reicht /api an NestJS weiter, damit der Browser nur eine Adresse kennt (kein CORS nötig). */
app.use('/api', (req, res) => {
  const upstream = request(
    new URL(req.originalUrl, apiUrl()),
    { method: req.method, headers: req.headers },
    (response) => {
      res.writeHead(response.statusCode ?? 502, response.headers);
      response.pipe(res);
    },
  );
  upstream.on('error', () => {
    if (res.headersSent) res.destroy();
    else res.status(502).json({ message: 'Die API ist nicht erreichbar.' });
  });
  req.pipe(upstream);
});

app.use(express.static(browserDistFolder, { maxAge: '1h', index: false, redirect: false }));

app.use((req, res, next) => {
  // Die Seite hängt von der Sprachwahl ab, Zwischenspeicher müssen das wissen.
  res.vary('Accept-Language, Cookie');
  angularApp
    .handle(req)
    .then((response) => (response ? writeResponseToNodeResponse(response, res) : next()))
    .catch(next);
});

if (isMainModule(import.meta.url)) {
  const port = Number(process.env['WEB_PORT'] ?? 4200);
  app.listen(port, '127.0.0.1', (error) => {
    if (error) throw error;
    console.log(`Winterpost läuft auf http://localhost:${port}`);
  });
}

/** Wird von der Angular CLI (Entwicklungsserver und Build) verwendet. */
export const reqHandler = createNodeRequestHandler(app);
