import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
  { path: 'dashboard', title: 'Dashboard · CDP', loadComponent: () => import('./paginas/dashboard').then((m) => m.Dashboard) },
  { path: 'campanas/nueva', title: 'Nueva campaña · CDP', loadComponent: () => import('./paginas/nueva-campana').then((m) => m.NuevaCampana) },
  { path: 'campanas', title: 'Campañas · CDP', loadComponent: () => import('./paginas/campanas').then((m) => m.Campanas) },
  { path: 'clientes', title: 'Clientes · CDP', loadComponent: () => import('./paginas/clientes').then((m) => m.Clientes) },
  { path: 'fuga', title: 'Prevención de fuga · CDP', loadComponent: () => import('./paginas/fuga').then((m) => m.Fuga) },
  { path: 'generar', title: 'Generar con IA · CDP', loadComponent: () => import('./paginas/generar').then((m) => m.Generar) },
  { path: 'asistente', title: 'Asistente · CDP', loadComponent: () => import('./paginas/asistente').then((m) => m.Asistente) },
  { path: 'aprendizaje', title: 'Aprendizaje · CDP', loadComponent: () => import('./paginas/aprendizaje').then((m) => m.Aprendizaje) },
  { path: '**', redirectTo: 'dashboard' },
];
