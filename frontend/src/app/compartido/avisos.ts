import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { Component, Injectable, inject, signal } from '@angular/core';
import { catchError, throwError } from 'rxjs';

export interface Aviso { id: number; texto: string; tipo: 'ok' | 'error'; }

@Injectable({ providedIn: 'root' })
export class Avisos {
  readonly lista = signal<Aviso[]>([]);
  private siguiente = 1;

  ok(texto: string) { this.agregar(texto, 'ok'); }
  error(texto: string) { this.agregar(texto, 'error'); }

  cerrar(id: number) { this.lista.update((l) => l.filter((a) => a.id !== id)); }

  private agregar(texto: string, tipo: Aviso['tipo']) {
    const id = this.siguiente++;
    this.lista.update((l) => [...l, { id, texto, tipo }]);
    setTimeout(() => this.cerrar(id), tipo === 'error' ? 7000 : 4000);
  }
}

/** Muestra un aviso con el mensaje del backend cuando una llamada falla. */
export const interceptorErrores: HttpInterceptorFn = (req, next) => {
  const avisos = inject(Avisos);
  return next(req).pipe(
    catchError((e: HttpErrorResponse) => {
      let detalle = e.status === 0 ? 'No hay conexión con la API. ¿Está corriendo el backend?' : e.message;
      const cuerpo = e.error;
      if (cuerpo && typeof cuerpo === 'object' && 'detail' in cuerpo) {
        detalle = Array.isArray(cuerpo.detail) ? cuerpo.detail.map((d: { msg: string }) => d.msg).join('; ') : String(cuerpo.detail);
      }
      avisos.error(detalle);
      return throwError(() => e);
    }),
  );
};

@Component({
  selector: 'cdp-avisos',
  template: `
    <div class="avisos">
      @for (a of avisos.lista(); track a.id) {
        <div class="aviso" [class.aviso-error]="a.tipo === 'error'" (click)="avisos.cerrar(a.id)">{{ a.texto }}</div>
      }
    </div>
  `,
})
export class AvisosComponent {
  avisos = inject(Avisos);
}
