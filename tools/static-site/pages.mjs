#!/usr/bin/env node
// Zweiter Schritt von "npm run build:static": schreibt in die gebaute Startseite Titel, Beschreibung und
// Vorschaubild des Portals und legt sie zusätzlich als 404.html ab, die manche Webspaces bei unbekannten
// Adressen ausliefern. Messenger und Suchmaschinen führen kein JavaScript aus, deshalb müssen diese
// Angaben schon in der Datei stehen. Was hineinkommt, legt apps/web/src/app/static/static-pages.ts fest.
//
// Aufruf: node tools/static-site/pages.mjs [ausgabeordner]
// PUBLIC_BASE_URL=https://karten.example/cards/ setzt die öffentliche Adresse samt Ordner in die
// Kopfangaben. WhatsApp und andere Dienste verlangen für das Vorschaubild eine vollständige Adresse.
// Zum Laufen braucht die Fassung sie nicht: Der Ordner darf ohne neuen Build überall liegen.

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';

const here = dirname(fileURLToPath(import.meta.url));
const web = join(here, '../../apps/web');
const out = resolve(process.argv[2] ?? join(web, 'dist/static'));

// Die Seiten kommen aus dem TypeScript der App, damit App und Dateien nie auseinanderlaufen.
// Node lädt es hier direkt: Importe ohne Endung bekommen ".ts", der Compiler entfernt nur die Typen.
registerHooks({
  resolve(specifier, context, nextResolve) {
    try {
      return nextResolve(specifier, context);
    } catch (error) {
      if (!specifier.startsWith('.')) throw error;
      return nextResolve(`${specifier}.ts`, context);
    }
  },
  load(url, context, nextLoad) {
    if (!url.endsWith('.ts')) return nextLoad(url, context);
    const { outputText } = ts.transpileModule(readFileSync(fileURLToPath(url), 'utf8'), {
      compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
    });
    return { format: 'module', source: outputText, shortCircuit: true };
  },
});

const base = process.env.PUBLIC_BASE_URL?.trim() || undefined;
if (base && !/^https?:\/\/[^/?#\s]+(\/[^?#\s]*)?$/.test(base)) {
  console.error(
    `PUBLIC_BASE_URL muss die Adresse des Portals sein, mit Ordner, falls es in einem liegt, zum Beispiel https://karten.example/cards/ (ist: ${base}).`,
  );
  process.exit(1);
}

let index;
try {
  index = readFileSync(join(out, 'index.html'), 'utf8');
} catch {
  console.error(`In ${out} liegt keine index.html. Zuerst die App bauen: npm run build:static`);
  process.exit(1);
}

const { staticPages, pageHtml } = await import(join(web, 'src/app/static/static-pages.ts'));
const pages = await staticPages(base);
for (const page of pages) {
  const file = join(out, page.file);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, pageHtml(index, page));
}

console.log(`${pages.map((page) => page.file).join(' und ')} in ${out} geschrieben.`);
console.log(
  base
    ? `Öffentliche Adresse in den Kopfangaben: ${base}`
    : 'Ohne PUBLIC_BASE_URL steht das Vorschaubild des Portals nur mit seinem Dateinamen in der Startseite. WhatsApp zeigt es erst, wenn die öffentliche Adresse beim Bauen angegeben ist.',
);
