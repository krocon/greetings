import { inject } from '@angular/core';
import { Routes } from '@angular/router';
import { CardApi } from './card-api';

export const routes: Routes = [
  {
    path: '',
    pathMatch: 'full',
    loadComponent: () => import('./editor/editor').then((m) => m.Editor),
  },
  {
    path: 'karte/:slug',
    loadComponent: () => import('./card-page/card-page').then((m) => m.CardPage),
    resolve: { result: (route: { params: Record<string, string> }) => inject(CardApi).load(route.params['slug']) },
  },
  {
    path: 'admin',
    loadComponent: () => import('./admin/admin').then((m) => m.Admin),
  },
  {
    path: '**',
    loadComponent: () => import('./card-page/card-page').then((m) => m.CardPage),
    data: { result: { status: 'missing' } },
  },
];
