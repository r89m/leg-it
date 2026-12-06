import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    pathMatch: 'full',
    loadComponent: () => import('./board/board').then((m) => m.Board),
  },
  {
    // The journey lives in the address, so the link can be sent to someone at home.
    path: 'journey/:route/:train',
    loadComponent: () => import('./journey/journey').then((m) => m.Journey),
  },
  { path: '**', redirectTo: '' },
];
