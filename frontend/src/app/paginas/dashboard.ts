import { DecimalPipe, PercentPipe } from '@angular/common';
import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';

import { FugaService, ModeloService, ResumenService } from '../api/servicios';
import { Barras } from '../compartido/barras';
import { Torta } from '../compartido/torta';
import { COLOR_NIVEL } from '../compartido/util';

@Component({
  selector: 'cdp-dashboard',
  imports: [DecimalPipe, PercentPipe, RouterLink, Barras, Torta],
  template: `
    <div class="encabezado">
      <div>
        <h1>Dashboard</h1>
        <p>Quiénes son tus clientes y cuántos están por irse.</p>
      </div>
      <a routerLink="/campanas/nueva"><button class="primario">Nueva campaña</button></a>
    </div>

    @if (resumen(); as r) {
      <div class="kpis">
        <div class="kpi"><span>Clientes</span><strong>{{ r.total_clientes | number }}</strong></div>
        @for (p of r.por_producto; track p.producto) {
          <div class="kpi"><span>{{ p.producto === 'Ambos' ? 'Con ambos productos' : p.producto }}</span><strong>{{ p.clientes | number }}</strong></div>
        }
        <div class="kpi"><span>Campañas activas</span><strong>{{ r.campanas_activas }}</strong><small>de {{ r.campanas }} creadas</small></div>
        @if (fuga(); as f) {
          <div class="kpi"><span>En riesgo (crítico + alto)</span><strong style="color: var(--critico)">{{ f.en_riesgo | number }}</strong>
            <small>{{ f.en_riesgo / f.analizados | percent: '1.0-1' }} de la base</small></div>
        }
      </div>

      <div class="rejilla rejilla-2 mb">
        <section class="tarjeta">
          <h2>Clientes por producto</h2>
          <cdp-torta [porciones]="porProducto()" />
        </section>
        <section class="tarjeta">
          <h2>Top 10 ciudades</h2>
          <cdp-barras [barras]="ciudades()" />
        </section>
      </div>
    } @else {
      <p class="cargando">Cargando…</p>
    }

    <div class="rejilla rejilla-2">
      @if (fuga(); as f) {
        <section class="tarjeta">
          <div class="fila"><h2>Riesgo de fuga</h2><span class="espacio"></span><a routerLink="/fuga">Ver detalle →</a></div>
          <cdp-barras [barras]="niveles()" />
          <p class="tenue">Fuga = más de {{ f.umbral_dias }} días sin comprar. Modelo v{{ f.id_modelo }}, corte {{ f.fecha_corte }}.</p>
        </section>
      }
      @if (modelo(); as m) {
        <section class="tarjeta">
          <h2>Modelo de fuga vigente</h2>
          <dl class="datos">
            <dt>Versión</dt><dd>v{{ m.id }}</dd>
            <dt>Clientes de entrenamiento</dt><dd>{{ m.n_clientes | number }}</dd>
            <dt>Tasa de fuga</dt><dd>{{ m.tasa_fuga | percent: '1.1-1' }}</dd>
            <dt>C-index (validación)</dt><dd>{{ m.c_index_validacion | number: '1.3-3' }}</dd>
          </dl>
        </section>
      }
    </div>
  `,
})
export class Dashboard {
  resumen = toSignal(inject(ResumenService).resumen());
  fuga = toSignal(inject(FugaService).resumen());
  modelo = toSignal(inject(ModeloService).vigente());

  porProducto = computed(() => (this.resumen()?.por_producto ?? []).map((p) => ({ etiqueta: p.producto, valor: p.clientes })));
  ciudades = computed(() => (this.resumen()?.top_ciudades ?? []).map((c) => ({ etiqueta: c.valor, valor: c.clientes })));
  niveles = computed(() =>
    (this.fuga()?.distribucion ?? []).map((d) => ({ etiqueta: d.nivel, valor: d.clientes, color: COLOR_NIVEL[d.nivel], detalle: `${d.porcentaje}%` })),
  );
}
