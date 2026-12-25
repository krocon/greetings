import { bootstrapApplication } from '@angular/platform-browser';
import { App } from './app/app';
import { staticConfig } from './app/static/app.config.static';

/** Einstieg der Fassung ohne Backend (Ziel "build-static" in angular.json). */
bootstrapApplication(App, staticConfig)
  .catch((err) => console.error(err));
