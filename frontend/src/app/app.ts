import { DecimalPipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { catchError, filter, of, startWith, switchMap } from 'rxjs';

import { ResumenService } from './api/servicios';
import { Resumen } from './api/tipos';
import { AvisosComponent } from './compartido/avisos';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, DecimalPipe, AvisosComponent],
  template: `
    <aside class="lateral">
      <div class="marca">
        <span class="marca-logo">CDP</span>
        <span class="marca-texto">Inteligencia comercial</span>
      </div>
      <nav>
        @for (item of menu; track item.ruta) {
          <a [routerLink]="item.ruta" routerLinkActive="activo" [routerLinkActiveOptions]="{ exact: true }">
            <span class="icono">{{ item.icono }}</span>{{ item.texto }}
          </a>
        }
      </nav>
      @if (resumen(); as r) {
        <div class="lateral-conteos">
          @for (p of r.por_producto; track p.producto) {
            <div><span>{{ p.producto }}</span><strong>{{ p.clientes | number }}</strong></div>
          }
          <div><span>Campañas</span><strong>{{ r.campanas }}</strong></div>
          <div><span>Activas</span><strong>{{ r.campanas_activas }}</strong></div>
        </div>
      }
      <p class="lateral-pie">Prototipo · datos sintéticos</p>
    </aside>
    <main class="contenido">
      <router-outlet />
    </main>
    <cdp-avisos />
  `,
})
export class App {
  protected readonly menu = [
    { ruta: '/dashboard', texto: 'Dashboard', icono: '▦' },
    { ruta: '/campanas/nueva', texto: 'Nueva campaña', icono: '＋' },
    { ruta: '/campanas', texto: 'Campañas', icono: '✉' },
    { ruta: '/clientes', texto: 'Clientes', icono: '☰' },
    { ruta: '/fuga', texto: 'Prevención de fuga', icono: '⚠' },
    { ruta: '/generar', texto: 'Generar con IA', icono: '✦' },
    { ruta: '/asistente', texto: 'Asistente', icono: '💬' },
    { ruta: '/aprendizaje', texto: 'Aprendizaje', icono: '◔' },
  ];
  protected readonly resumen = signal<Resumen | null>(null);

  constructor() {
    const api = inject(ResumenService);
    // Los conteos de la barra lateral se refrescan al cambiar de pantalla.
    inject(Router).events.pipe(
      filter((e) => e instanceof NavigationEnd),
      startWith(null),
      switchMap(() => api.resumen().pipe(catchError(() => of(null)))),
      takeUntilDestroyed(),
    ).subscribe((r) => this.resumen.set(r));
  }
}
