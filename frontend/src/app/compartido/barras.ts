import { DecimalPipe } from '@angular/common';
import { Component, computed, input } from '@angular/core';

export interface Barra { etiqueta: string; valor: number; color?: string; detalle?: string; }

/** Barras horizontales simples, sin librería de gráficas. */
@Component({
  selector: 'cdp-barras',
  imports: [DecimalPipe],
  template: `
    @for (b of barras(); track b.etiqueta) {
      <div class="barra-fila">
        <span class="barra-etiqueta" [title]="b.etiqueta">{{ b.etiqueta }}</span>
        <span class="barra-pista">
          <span class="barra-relleno" [style.width.%]="(100 * b.valor) / maximo()" [style.background]="b.color ?? 'var(--acento)'"></span>
        </span>
        <span class="barra-valor">{{ b.valor | number: formato() }}@if (b.detalle) {<small> {{ b.detalle }}</small>}</span>
      </div>
    } @empty {
      <p class="tenue">Sin datos</p>
    }
  `,
})
export class Barras {
  barras = input.required<Barra[]>();
  formato = input('1.0-0');
  maximo = computed(() => Math.max(1, ...this.barras().map((b) => b.valor)));
}
