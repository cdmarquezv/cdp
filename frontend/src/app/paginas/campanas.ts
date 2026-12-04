import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, effect, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { CampanasService, ResumenService } from '../api/servicios';
import { Campana } from '../api/tipos';
import { Avisos } from '../compartido/avisos';
import { describirFiltros } from '../compartido/util';

const ORIGEN: Record<Campana['origen'], string> = { manual: 'Manual', fuga: 'Prevención de fuga', ia: 'Generada con IA' };

@Component({
  selector: 'cdp-campanas',
  imports: [DecimalPipe, DatePipe, FormsModule, RouterLink],
  template: `
    <div class="encabezado">
      <div>
        <h1>Campañas</h1>
        <p>Lanza, pausa y registra los resultados reales: alimentan el aprendizaje y los próximos prompts de la IA.</p>
      </div>
      <a routerLink="/campanas/nueva"><button class="primario">Nueva campaña</button></a>
    </div>

    <section class="tarjeta mb">
      <div class="form-rejilla">
        <label class="campo">Estado
          <select [ngModel]="estado()" (ngModelChange)="estado.set($event)">
            <option value="">Todos</option>
            @for (e of catalogos()?.estados ?? []; track e) { <option [value]="e">{{ e }}</option> }
          </select>
        </label>
        <label class="campo">Producto
          <select [ngModel]="producto()" (ngModelChange)="producto.set($event)">
            <option value="">Todos</option>
            <option value="Todos">Campañas para todos los productos</option>
            @for (p of catalogos()?.productos ?? []; track p) { <option [value]="p">{{ p }}</option> }
          </select>
        </label>
        <label class="campo">Canal
          <select [ngModel]="canal()" (ngModelChange)="canal.set($event)">
            <option value="">Todos</option>
            @for (c of catalogos()?.canales ?? []; track c) { <option [value]="c">{{ c }}</option> }
          </select>
        </label>
      </div>
    </section>

    <div class="rejilla rejilla-2">
      @for (c of campanas(); track c.id) {
        <section class="tarjeta campana-tarjeta">
          <div class="fila">
            <strong>#{{ c.id }} · {{ c.nombre }}</strong>
            <span class="espacio"></span>
            <span class="chip" [class]="'estado-' + c.estado">{{ c.estado }}</span>
          </div>
          <div class="chips">
            <span class="chip">{{ c.producto }}</span>
            <span class="chip">{{ c.canal }}</span>
            <span class="chip">{{ origen[c.origen] }}</span>
            <span class="chip">Prioridad {{ c.prioridad }}</span>
            @if (c.incentivo && c.incentivo !== 'Ninguno') { <span class="chip">🎁 {{ c.incentivo }}</span> }
          </div>
          <div class="chips">
            @for (f of describir(c); track f) { <span class="chip" style="background: transparent">{{ f }}</span> }
            @empty { <span class="tenue">Sin filtros de segmentación</span> }
          </div>
          @if (c.mensaje) { <div class="mensaje">{{ c.mensaje }}</div> }
          <div class="metricas">
            <div><span>Alcance</span><strong>{{ c.alcance | number }}</strong></div>
            <div><span>Enviados</span><strong>{{ c.enviados | number }}</strong></div>
            <div><span>Abiertos</span><strong>{{ c.abiertos | number }}</strong></div>
            <div><span>Conversiones</span><strong>{{ c.conversiones | number }}</strong></div>
            <div><span>Vigencia</span><strong style="font-size: 13px">{{ c.fecha_inicio | date: 'dd/MM/yy' }} – {{ c.fecha_fin | date: 'dd/MM/yy' }}</strong></div>
          </div>
          @if (c.resultado; as r) {
            <p class="tenue" style="margin: 0">
              Resultado registrado: apertura {{ r.tasa_apertura }}%, conversión {{ r.tasa_conversion }}%{{ r.notas ? ' · ' + r.notas : '' }}
            </p>
          }

          @if (registrando() === c.id) {
            <div class="tarjeta" style="background: var(--tarjeta-2); padding: 12px">
              <div class="form-rejilla">
                <label class="campo">Tasa de apertura (%) <input type="number" min="0" max="100" step="0.1" [(ngModel)]="apertura" /></label>
                <label class="campo">Tasa de conversión (%) <input type="number" min="0" max="100" step="0.1" [(ngModel)]="conversion" /></label>
                <label class="campo ancho-completo">Notas <input [(ngModel)]="notas" /></label>
              </div>
              <div class="fila" style="margin-top: 10px">
                <button class="primario pequeno" (click)="guardarResultado(c)">Guardar resultado</button>
                <button class="enlace" (click)="registrando.set(null)">Cancelar</button>
              </div>
            </div>
          }

          <div class="fila">
            @switch (c.estado) {
              @case ('borrador') { <button class="primario pequeno" (click)="accion(c, 'lanzar')">Lanzar</button> }
              @case ('activa') {
                <button class="pequeno" (click)="accion(c, 'pausar')">Pausar</button>
                <button class="pequeno" (click)="accion(c, 'finalizar')">Finalizar</button>
              }
              @case ('pausada') {
                <button class="pequeno" (click)="accion(c, 'reanudar')">Reanudar</button>
                <button class="pequeno" (click)="accion(c, 'finalizar')">Finalizar</button>
              }
            }
            @if (c.enviados > 0 && registrando() !== c.id) {
              <button class="pequeno" (click)="abrirResultado(c)">{{ c.resultado ? 'Corregir resultado' : 'Registrar resultado' }}</button>
            }
            <span class="espacio"></span>
            <button class="enlace" (click)="excel(c)">Excel</button>
          </div>
        </section>
      } @empty {
        <div class="tarjeta vacio">{{ cargando() ? 'Cargando…' : 'No hay campañas con esos filtros.' }}</div>
      }
    </div>
  `,
})
export class Campanas {
  private api = inject(CampanasService);
  private avisos = inject(Avisos);
  protected origen = ORIGEN;

  catalogos = toSignal(inject(ResumenService).catalogos());
  estado = signal('');
  producto = signal('');
  canal = signal('');
  campanas = signal<Campana[]>([]);
  cargando = signal(true);

  registrando = signal<number | null>(null);
  apertura = 0;
  conversion = 0;
  notas = '';

  constructor() {
    effect((onCleanup) => {
      const filtro = { estado: this.estado(), producto: this.producto(), canal: this.canal() };
      const sub = this.api.listar(filtro).subscribe((cs) => { this.campanas.set(cs); this.cargando.set(false); });
      onCleanup(() => sub.unsubscribe());
    });
  }

  describir(c: Campana) { return describirFiltros(c.filtros); }

  private reemplazar(c: Campana) { this.campanas.update((cs) => cs.map((x) => (x.id === c.id ? c : x))); }

  accion(c: Campana, accion: 'lanzar' | 'pausar' | 'reanudar' | 'finalizar') {
    this.api.accion(c.id, accion).subscribe((nueva) => {
      this.reemplazar(nueva);
      this.avisos.ok(accion === 'lanzar' ? `Campaña lanzada: ${nueva.enviados.toLocaleString('es-CO')} destinatarios` : `Campaña ${nueva.estado}`);
    });
  }

  abrirResultado(c: Campana) {
    this.apertura = c.resultado?.tasa_apertura ?? 0;
    this.conversion = c.resultado?.tasa_conversion ?? 0;
    this.notas = c.resultado?.notas ?? '';
    this.registrando.set(c.id);
  }

  guardarResultado(c: Campana) {
    this.api.registrarResultado(c.id, { tasa_apertura: +this.apertura, tasa_conversion: +this.conversion, notas: this.notas })
      .subscribe((nueva) => {
        this.reemplazar(nueva);
        this.registrando.set(null);
        this.avisos.ok('Resultado registrado');
      });
  }

  excel(c: Campana) { this.api.excel(c.id).subscribe(); }
}
