import { ApplicationConfig, mergeApplicationConfig } from '@angular/core';
import { provideServerRendering, withRoutes } from '@angular/ssr';
import { apiUrl, publicBaseUrl } from '../server-env';
import { appConfig } from './app.config';
import { serverRoutes } from './app.routes.server';
import { API_BASE_URL } from './card-api';
import { PUBLIC_BASE_URL } from './page-meta';

const serverConfig: ApplicationConfig = {
  providers: [
    provideServerRendering(withRoutes(serverRoutes)),
    { provide: API_BASE_URL, useFactory: apiUrl },
    { provide: PUBLIC_BASE_URL, useFactory: publicBaseUrl },
  ],
};

export const config = mergeApplicationConfig(appConfig, serverConfig);
