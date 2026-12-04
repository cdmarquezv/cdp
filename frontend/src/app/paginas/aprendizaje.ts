import { DatePipe, DecimalPipe, KeyValuePipe, PercentPipe } from '@angular/common';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Subscription, filter, interval, switchMap, take } from 'rxjs';

import { AprendizajeService, ModeloService } from '../api/servicios';
import { Aprendizaje as DatosAprendizaje, FilaAprendizaje, Job, Modelo } from '../api/tipos';
import { Avisos } from '../compartido/avisos';
import { Barras } from '../compartido/barras';

const NOMBRES_VARIABLES: Record<string, string> = {
  frecuencia: 'Días con compra',
  ticket_promedio: 'Ticket promedio',
  gasto_total_log: 'Gasto total (log)',
  meses_activo: 'Meses activo',
  frecuencia_mensual: 'Compras por mes',
};

@Component({
  selector: 'cdp-aprendizaje',
  imports: [DecimalPipe, PercentPipe, DatePipe, KeyValuePipe, FormsModule, Barras],
  template: `
    <div class="encabezado">
      <div>
        <h1>Aprendizaje</h1>
        <p>Qué canales e incentivos convierten mejor según los resultados registrados. Las tasas están ponderadas por enviados.</p>
      </div>
    </div>

    @if (datos(); as a) {
      <div class="kpis">
        <div class="kpi"><span>Campañas medidas</span><strong>{{ a.totales.campanas }}</strong></div>
        <div class="kpi"><span>Enviados</span><strong>{{ a.totales.enviados | number }}</strong></div>
        <div class="kpi"><span>Conversiones</span><strong>{{ a.totales.conversiones | number }}</strong></div>
        <div class="kpi"><span>Apertura</span><strong>{{ a.totales.tasa_apertura | number: '1.1-1' }}%</strong></div>
        <div class="kpi"><span>Conversión</span><strong>{{ a.totales.tasa_conversion | number: '1.1-1' }}%</strong></div>
      </div>

      <div class="rejilla rejilla-2 mb">
        <section class="tarjeta">
          <h2>Conversión por canal</h2>
          <cdp-barras [barras]="barras(a.por_canal)" formato="1.1-1" />
          <table style="margin-top: 10px">
            <thead><tr><th>Canal</th><th class="num">Campañas</th><th class="num">Enviados</th><th class="num">Conversiones</th></tr></thead>
            <tbody>@for (f of a.por_canal; track f.grupo) { <tr><td>{{ f.grupo }}</td><td class="num">{{ f.campanas }}</td><td class="num">{{ f.enviados | number }}</td><td class="num">{{ f.conversiones | number }}</td></tr> }</tbody>
          </table>
        </section>
        <section class="tarjeta">
          <h2>Conversión por incentivo</h2>
          <cdp-barras [barras]="barras(a.por_incentivo)" formato="1.1-1" />
          <table style="margin-top: 10px">
            <thead><tr><th>Incentivo</th><th class="num">Campañas</th><th class="num">Enviados</th><th class="num">Conversiones</th></tr></thead>
            <tbody>@for (f of a.por_incentivo; track f.grupo) { <tr><td>{{ f.grupo }}</td><td class="num">{{ f.campanas }}</td><td class="num">{{ f.enviados | number }}</td><td class="num">{{ f.conversiones | number }}</td></tr> }</tbody>
          </table>
        </section>
        <section class="tarjeta">
          <h2>Por mes de inicio</h2>
          <cdp-barras [barras]="barras(a.por_mes)" formato="1.1-1" />
        </section>
        <section class="tarjeta">
          <h2>Por origen de la campaña</h2>
          <cdp-barras [barras]="barras(a.por_origen, origenes)" formato="1.1-1" />
        </section>
      </div>
    }

    @if (modelo(); as m) {
      <section class="tarjeta">
        <div class="fila mb">
          <h2 style="margin: 0">Modelo de riesgo de fuga · v{{ m.id }}</h2>
          <span class="espacio"></span>
          <label class="campo" style="flex-direction: row; align-items: center; gap: 8px">Fuga =
            <input type="number" min="30" max="730" step="10" style="width: 90px" [(ngModel)]="umbral" /> días sin comprar
          </label>
          <button class="primario" (click)="reentrenar()" [disabled]="job()?.estado === 'corriendo' || job()?.estado === 'en_cola'">Reentrenar</button>
        </div>
        <div class="rejilla rejilla-2">
          <dl class="datos">
            <dt>Entrenado</dt><dd>{{ m.entrenado_en | date: 'dd/MM/yyyy HH:mm' }}</dd>
            <dt>Fecha de corte</dt><dd>{{ m.fecha_corte }}</dd>
            <dt>Definición de fuga</dt><dd>{{ m.umbral_dias }} días sin comprar</dd>
            <dt>Clientes</dt><dd>{{ m.n_clientes | number }}</dd>
            <dt>Tasa de fuga</dt><dd>{{ m.tasa_fuga | percent: '1.1-1' }}</dd>
            <dt>C-index entrenamiento</dt><dd>{{ m.c_index_entrenamiento | number: '1.3-3' }}</dd>
            <dt>C-index validación</dt><dd>{{ m.c_index_validacion | number: '1.3-3' }} <small>(20 % de clientes que el modelo no vio)</small></dd>
          </dl>
          <div>
            <h3>Razón de riesgo por variable</h3>
            <p class="tenue">Menor que 1 baja el riesgo; mayor que 1 lo sube.</p>
            <dl class="datos">
              @for (r of m.razones_de_riesgo | keyvalue; track r.key) {
                <dt>{{ nombre(r.key) }}</dt><dd>{{ r.value | number: '1.3-3' }}</dd>
              }
            </dl>
          </div>
        </div>
        @if (job(); as j) {
          <h3 style="margin-top: 14px">Reentrenamiento: {{ j.estado }}</h3>
          <div class="log">{{ j.log || 'En cola…' }}</div>
        }
      </section>
    }
  `,
})
export class Aprendizaje {
  private api = inject(AprendizajeService);
  private modelos = inject(ModeloService);
  private avisos = inject(Avisos);
  private destroyRef = inject(DestroyRef);

  datos = signal<DatosAprendizaje | null>(null);
  modelo = signal<Modelo | null>(null);
  job = signal<Job | null>(null);
  umbral = 270;
  private sondeo?: Subscription;

  constructor() {
    this.api.resumen().subscribe((d) => this.datos.set(d));
    this.cargarModelo();
    this.destroyRef.onDestroy(() => this.sondeo?.unsubscribe());
  }

  private cargarModelo() {
    this.modelos.vigente().subscribe((m) => {
      this.modelo.set(m);
      this.umbral = m.umbral_dias;
    });
  }

  nombre(variable: string) { return NOMBRES_VARIABLES[variable] ?? variable; }

  protected origenes: Record<string, string> = { manual: 'Manual', fuga: 'Prevención de fuga', ia: 'Generada con IA' };

  barras(filas: FilaAprendizaje[], etiquetas: Record<string, string> = {}) {
    return filas.map((f) => ({ etiqueta: etiquetas[f.grupo] ?? f.grupo, valor: f.tasa_conversion, detalle: '%' }));
  }

  reentrenar() {
    if (!confirm(`¿Reentrenar el modelo con fuga = ${this.umbral} días sin comprar? Cambia el nivel de riesgo de los clientes.`)) return;
    this.modelos.reentrenar(this.umbral).subscribe(({ job_id }) => {
      this.job.set({ id: job_id, estado: 'en_cola', umbral_dias: this.umbral, inicio: '', fin: null, log: '', id_modelo: null });
      // Sondeo del job cada segundo hasta que termine.
      this.sondeo?.unsubscribe();
      this.sondeo = interval(1000).pipe(
        switchMap(() => this.modelos.job(job_id)),
        filter((j) => { this.job.set(j); return j.estado === 'terminado' || j.estado === 'error'; }),
        take(1),
      ).subscribe((j) => {
        if (j.estado === 'terminado') {
          this.avisos.ok(`Modelo v${j.id_modelo} publicado`);
          this.cargarModelo();
        } else {
          this.avisos.error('El reentrenamiento falló. Revisa el log.');
        }
      });
    });
  }
}
