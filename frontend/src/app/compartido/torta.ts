import { DecimalPipe } from '@angular/common';
import { Component, computed, input } from '@angular/core';

import { PALETA } from './util';

export interface Porcion { etiqueta: string; valor: number; color?: string; }

/** Gráfica de dona con conic-gradient. */
@Component({
  selector: 'cdp-torta',
  imports: [DecimalPipe],
  template: `
    <div class="torta">
      <div class="torta-dona" [style.background]="gradiente()">
        <div class="torta-centro"><strong>{{ total() | number }}</strong><small>total</small></div>
      </div>
      <ul class="torta-leyenda">
        @for (p of conColor(); track p.etiqueta) {
          <li>
            <span class="punto" [style.background]="p.color"></span>
            {{ p.etiqueta }} <strong>{{ p.valor | number }}</strong>
            <span class="tenue">({{ (100 * p.valor) / total() | number: '1.0-1' }}%)</span>
          </li>
        }
      </ul>
    </div>
  `,
})
export class Torta {
  porciones = input.required<Porcion[]>();
  conColor = computed(() => this.porciones().map((p, i) => ({ ...p, color: p.color ?? PALETA[i % PALETA.length] })));
  total = computed(() => Math.max(1, this.porciones().reduce((s, p) => s + p.valor, 0)));
  gradiente = computed(() => {
    let acumulado = 0;
    const tramos = this.conColor().map((p) => {
      const desde = acumulado;
      acumulado += (360 * p.valor) / this.total();
      return `${p.color} ${desde}deg ${acumulado}deg`;
    });
    return `conic-gradient(${tramos.join(', ')})`;
  });
}
