import { DecimalPipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { IaService } from '../api/servicios';
import { ClienteFila, Fuente, Nivel, SegmentoEstrategia, SegmentoStats } from '../api/tipos';
import { Avisos } from '../compartido/avisos';
import { claseNivel } from '../compartido/util';

type Muestra = Omit<ClienteFila, 'segmento_monto' | 'nivel_riesgo'>;

@Component({
  selector: 'cdp-generar',
  imports: [DecimalPipe, FormsModule, RouterLink],
  template: `
    <div class="encabezado">
      <div>
        <h1>Generar con IA</h1>
        <p>Gemini propone una estrategia por nivel de riesgo. Solo recibe agregados por segmento: ningún dato de un cliente.</p>
      </div>
      @if (estadoIa(); as e) {
        <span class="chip" [class.insignia-demo]="!e.gemini">{{ e.gemini ? 'Gemini · ' + e.modelo : 'Modo demostración (sin clave de Gemini)' }}</span>
      }
    </div>

    <div class="pasos">
      @for (p of ['Segmentación', 'Contexto', 'Estrategia']; track p; let i = $index) {
        <button class="paso" [class.actual]="paso() === i + 1" [disabled]="i + 1 === 3 && !estrategia().length" (click)="paso.set(i + 1)">
          <b>{{ i + 1 }}</b>{{ p }}
        </button>
      }
    </div>

    @switch (paso()) {
      @case (1) {
        <section class="tarjeta">
          <h2>Distribución de la base por nivel de riesgo</h2>
          <p class="tenue">Esto es exactamente lo que va al prompt.</p>
          <div class="tabla-contenedor">
            <table>
              <thead><tr><th>Nivel</th><th class="num">Clientes</th><th class="num">% base</th><th class="num">Compra promedio</th>
                <th class="num">Compras promedio</th><th class="num">Días inactivo</th><th>Ciudades top</th><th>Segmento de monto</th></tr></thead>
              <tbody>
                @for (s of segmentos(); track s.nivel) {
                  <tr>
                    <td><span class="chip" [class]="claseNivel(s.nivel)">{{ s.nivel }}</span></td>
                    <td class="num">{{ s.clientes | number }}</td>
                    <td class="num">{{ s.porcentaje }}%</td>
                    <td class="num">$ {{ s.compra_promedio | number }}</td>
                    <td class="num">{{ s.nro_compras_promedio }}</td>
                    <td class="num">{{ s.dias_inactivo_promedio | number }}</td>
                    <td>{{ s.top_ciudades.join(', ') }}</td>
                    <td>{{ s.top_segmento_monto.join(', ') }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
          <div class="fila" style="margin-top: 14px"><span class="espacio"></span><button class="primario" (click)="paso.set(2)">Siguiente: contexto →</button></div>
        </section>
      }
      @case (2) {
        <section class="tarjeta">
          <h2>Contexto de la campaña</h2>
          <div class="form-rejilla">
            <label class="campo ancho-completo">Objetivo
              <textarea [(ngModel)]="objetivo" rows="3" placeholder="Ej.: Reactivar a los clientes que no compran hace meses antes de la temporada de fin de año"></textarea>
            </label>
            <label class="campo">Canal preferido
              <select [(ngModel)]="canal">
                @for (c of ['SMS', 'Email', 'Ambos (SMS + Email)', 'WhatsApp']; track c) { <option [value]="c">{{ c }}</option> }
              </select>
            </label>
            <label class="campo">Tono
              <select [(ngModel)]="tono">
                @for (t of ['Cercano y amigable', 'Profesional y directo', 'Urgente y persuasivo', 'Exclusivo y premium']; track t) { <option [value]="t">{{ t }}</option> }
              </select>
            </label>
            <label class="campo ancho-completo">Restricciones
              <input [(ngModel)]="restricciones" placeholder="Ej.: descuento máximo 20%, no mencionar crédito" />
            </label>
          </div>
          <div class="fila" style="margin-top: 14px">
            <button (click)="paso.set(1)">← Atrás</button>
            <span class="espacio"></span>
            <button class="primario" [disabled]="!objetivo.trim() || generando()" (click)="generar()">
              {{ generando() ? 'Generando estrategia…' : 'Generar estrategia ✦' }}
            </button>
          </div>
        </section>
      }
      @case (3) {
        <div class="fila mb">
          @if (fuente() === 'demo') { <span class="chip insignia-demo">Estrategia de ejemplo: configura GEMINI_API_KEY para generarla con Gemini</span> }
          <span class="espacio"></span>
          <button (click)="paso.set(2)">← Ajustar contexto</button>
          <button class="primario" (click)="crear()" [disabled]="creando()">Crear todas las campañas</button>
        </div>
        <div class="rejilla rejilla-2">
          @for (s of estrategia(); track s.nivel) {
            <section class="tarjeta campana-tarjeta" [class]="'borde-' + claseNivel(s.nivel)">
              <div class="fila">
                <span class="chip" [class]="claseNivel(s.nivel)">{{ s.nivel }}</span>
                <strong>{{ s.accion }}</strong>
              </div>
              <dl class="datos">
                <dt>Canal</dt><dd>{{ s.canal }}</dd>
                <dt>Cuándo</dt><dd>{{ s.timing }}</dd>
                <dt>Incentivo</dt><dd>{{ s.incentivo }}</dd>
                <dt>Asunto</dt><dd>{{ s.asunto_email }}</dd>
              </dl>
              <div class="mensaje"><small>SMS · {{ s.copy_sms.length }}/130</small><br />{{ s.copy_sms }}</div>
              <div class="mensaje"><small>Apertura del correo</small><br />{{ s.copy_email }}</div>
              <p class="tenue" style="margin: 0">Por qué: {{ s.razon }}</p>
              <div class="fila">
                @if (creadas()[s.nivel]; as id) {
                  <a routerLink="/campanas">Campaña #{{ id }} creada →</a>
                } @else {
                  <button class="primario pequeno" (click)="crear([s.nivel])" [disabled]="creando()">Crear campaña</button>
                }
                <span class="espacio"></span>
                <button class="enlace" (click)="verClientes(s.nivel)">{{ muestraNivel() === s.nivel ? 'Ocultar clientes' : 'Ver clientes' }}</button>
              </div>
              @if (muestraNivel() === s.nivel) {
                <div class="tabla-contenedor" style="max-height: 260px; overflow-y: auto">
                  <table>
                    <thead><tr><th>Cliente</th><th>Ciudad</th><th class="num">Compras</th><th class="num">Días sin comprar</th><th class="num">Riesgo</th></tr></thead>
                    <tbody>
                      @for (c of muestra(); track c.id_cliente) {
                        <tr><td>{{ c.id_cliente }}</td><td>{{ c.ciudad }}</td><td class="num">{{ c.nro_compras }}</td>
                          <td class="num">{{ c.dias_ultima_compra | number }}</td><td class="num">{{ c.riesgo | number: '1.0-0' }}</td></tr>
                      }
                    </tbody>
                  </table>
                </div>
                <small>Hasta 200 clientes, de mayor a menor riesgo.</small>
              }
            </section>
          }
        </div>
      }
    }
  `,
})
export class Generar {
  private api = inject(IaService);
  private avisos = inject(Avisos);
  protected claseNivel = claseNivel;

  estadoIa = toSignal(this.api.estado());
  segmentos = toSignal(this.api.segmentos(), { initialValue: [] as SegmentoStats[] });
  paso = signal(1);

  objetivo = '';
  canal = 'SMS';
  tono = 'Cercano y amigable';
  restricciones = '';

  generando = signal(false);
  estrategia = signal<SegmentoEstrategia[]>([]);
  fuente = signal<Fuente | null>(null);
  creando = signal(false);
  creadas = signal<Partial<Record<Nivel, number>>>({});
  muestraNivel = signal<Nivel | null>(null);
  muestra = signal<Muestra[]>([]);

  generar() {
    this.generando.set(true);
    this.api.estrategia({ objetivo: this.objetivo, canal: this.canal, tono: this.tono, restricciones: this.restricciones }).subscribe({
      next: (r) => {
        this.estrategia.set(r.segmentos);
        this.fuente.set(r.fuente);
        this.creadas.set({});
        this.generando.set(false);
        this.paso.set(3);
      },
      error: () => this.generando.set(false),
    });
  }

  crear(niveles?: Nivel[]) {
    this.creando.set(true);
    this.api.crearCampanas(this.estrategia(), niveles).subscribe({
      next: (cs) => {
        const nuevas = { ...this.creadas() };
        for (const c of cs) nuevas[(c.filtros['nivel_riesgo'] as string[])[0] as Nivel] = c.id;
        this.creadas.set(nuevas);
        this.creando.set(false);
        this.avisos.ok(cs.length ? `${cs.length} campaña(s) activa(s) creada(s)` : 'Esas campañas ya existían hoy: no se duplicaron');
      },
      error: () => this.creando.set(false),
    });
  }

  verClientes(nivel: Nivel) {
    if (this.muestraNivel() === nivel) {
      this.muestraNivel.set(null);
      return;
    }
    this.muestra.set([]);
    this.muestraNivel.set(nivel);
    this.api.muestra(nivel).subscribe((m) => this.muestra.set(m));
  }
}
