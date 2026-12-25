import {
  ApplicationConfig,
  DOCUMENT,
  inject,
  provideAppInitializer,
  provideBrowserGlobalErrorListeners,
  provideZonelessChangeDetection,
} from '@angular/core';
import { provideRouter, Routes } from '@angular/router';
import { setAssetRoot } from '../asset-url';
import { SAVES_CARDS } from '../card-api';
import { I18n } from '../i18n/i18n';
import { browserLanguage } from './browser-language';

const routes: Routes = [
  {
    path: '',
    pathMatch: 'full',
    loadComponent: () => import('../editor/editor').then((m) => m.Editor),
  },
  // Es gibt nur den Editor: keine Kartenseite, keinen Admin-Bereich. Jede andere Adresse führt zu ihm.
  { path: '**', redirectTo: '' },
];

/**
 * Die Fassung ohne Backend (npm run build:static): nur Dateien, kein Server, keine Datenbank.
 * Sie besteht aus dem Editor mit Vorschau, die Karte gibt es dort als Video zum Herunterladen und
 * Teilen. Gespeichert wird nichts, deshalb hat eine Karte hier keinen Link.
 */
export const staticConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideZonelessChangeDetection(),
    { provide: SAVES_CARDS, useValue: false },
    provideAppInitializer(() => {
      // Die Fassung darf in jedem Ordner eines Webspace liegen: Filme, Bilder und Musik sucht sie neben
      // ihrer Startseite, nicht im Hauptverzeichnis. Den Ordner nennt <base href> der Startseite.
      setAssetRoot('');
      // I18n übernimmt im Browser die Sprache aus <html lang>. Dort schreibt sie sonst der Server hinein.
      const document = inject(DOCUMENT);
      document.documentElement.lang = browserLanguage(document);
      return inject(I18n).init();
    }),
    provideRouter(routes),
  ],
};
