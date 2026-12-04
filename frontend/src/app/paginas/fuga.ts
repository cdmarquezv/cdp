import { DecimalPipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';

import { FugaService } from '../api/servicios';
import { Nivel, Recomendacion } from '../api/tipos';
import { Avisos } from '../compartido/avisos';
import { Barras } from '../compartido/barras';
import { COLOR_NIVEL, claseNivel } from '../compartido/util';

@Component({
  selector: 'cdp-fuga',
  imports: [DecimalPipe, RouterLink, Barras],
  template: `
    <div class="encabezado">
      <div>
        <h1>Prevención de fuga</h1>
        <p>Riesgo calculado con un modelo de supervivencia (CoxPH) sobre el historial de compras de toda la base.</p>
      </div>
    </div>

    @if (resumen(); as r) {
      <div class="kpis">
        <div class="kpi"><span>Clientes analizados</span><strong>{{ r.analizados | number }}</strong></div>
        <div class="kpi"><span>En riesgo (crítico + alto)</span><strong style="color: var(--critico)">{{ r.en_riesgo | number }}</strong></div>
        <div class="kpi"><span>Índice de riesgo promedio</span><strong>{{ r.riesgo_promedio | number: '1.1-1' }}</strong><small>de 0 a 100</small></div>
        <div class="kpi"><span>Percentil 75</span><strong>{{ r.riesgo_p75 | number: '1.1-1' }}</strong></div>
        <div class="kpi"><span>Definición de fuga</span><strong>{{ r.umbral_dias }} días</strong><small>sin comprar</small></div>
      </div>

      <section class="tarjeta mb">
        <h2>Clientes por nivel de riesgo</h2>
        <cdp-barras [barras]="barras()" />
        <p class="tenue">
          El índice de riesgo ubica a cada cliente frente a toda la base (percentil): no es una probabilidad. El nivel de un cliente
          es el mismo en todas las pantallas, sin importar los filtros.
        </p>
      </section>
    }

    <h2>Recomendación por nivel</h2>
    <div class="rejilla rejilla-2">
      @for (r of recomendaciones(); track r.nivel) {
        <section class="tarjeta campana-tarjeta" [class]="'borde-' + claseNivel(r.nivel)">
          <div class="fila">
            <span class="chip" [class]="claseNivel(r.nivel)">{{ r.nivel }}</span>
            <strong>{{ r.clientes | number }} clientes</strong>
            <span class="espacio"></span>
            <span class="chip">Prioridad {{ r.prioridad }}</span>
          </div>
          <h3>{{ r.accion }}</h3>
          <dl class="datos">
            <dt>Canal</dt><dd>{{ r.canal }}</dd>
            <dt>Incentivo</dt><dd>{{ r.incentivo }}</dd>
          </dl>
          <div class="mensaje">{{ r.mensaje }}</div>
          <div class="fila">
            <button class="primario pequeno" [disabled]="!r.clientes || creando() === r.nivel" (click)="crear(r)">
              {{ creando() === r.nivel ? 'Creando…' : 'Crear campaña' }}
            </button>
            @if (creadas()[r.nivel]; as id) {
              <a routerLink="/campanas">Campaña #{{ id }} creada →</a>
            }
          </div>
        </section>
      }
    </div>
  `,
})
export class Fuga {
  private api = inject(FugaService);
  private avisos = inject(Avisos);
  protected claseNivel = claseNivel;

  resumen = toSignal(this.api.resumen());
  recomendaciones = toSignal(this.api.recomendaciones(), { initialValue: [] as Recomendacion[] });
  creando = signal<Nivel | null>(null);
  creadas = signal<Partial<Record<Nivel, number>>>({});

  barras = computed(() =>
    (this.resumen()?.distribucion ?? []).map((d) => ({ etiqueta: d.nivel, valor: d.clientes, color: COLOR_NIVEL[d.nivel], detalle: `${d.porcentaje}%` })),
  );

  crear(r: Recomendacion) {
    this.creando.set(r.nivel);
    this.api.crearCampana(r.nivel).subscribe({
      next: (c) => {
        this.creadas.update((m) => ({ ...m, [r.nivel]: c.id }));
        this.avisos.ok(`Campaña activa creada para ${c.alcance.toLocaleString('es-CO')} clientes ${r.nivel}`);
        this.creando.set(null);
      },
      error: () => this.creando.set(null),
    });
  }
}
