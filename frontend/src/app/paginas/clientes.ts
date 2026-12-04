import { DecimalPipe } from '@angular/common';
import { Component, computed, effect, inject, signal, untracked } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { map } from 'rxjs';

import { AudienciaService, ClientesService, FiltroClientes, ResumenService } from '../api/servicios';
import { Nivel, PaginaClientes } from '../api/tipos';
import { COLOR_NIVEL, claseNivel } from '../compartido/util';

@Component({
  selector: 'cdp-clientes',
  imports: [DecimalPipe, FormsModule],
  template: `
    <div class="encabezado">
      <div>
        <h1>Clientes</h1>
        <p>Cada cliente con su índice y nivel de riesgo de fuga. La tabla no muestra datos de contacto.</p>
      </div>
      <button (click)="exportar()" [disabled]="exportando()">{{ exportando() ? 'Generando…' : 'Descargar Excel' }}</button>
    </div>

    <div class="kpis">
      @for (n of pagina()?.por_nivel ?? []; track n.nivel) {
        <button class="kpi" style="text-align: left" [style.outline]="nivel() === n.nivel ? '2px solid ' + color(n.nivel) : 'none'"
                (click)="alternarNivel(n.nivel)" [title]="'Filtrar por ' + n.nivel">
          <span><span class="punto" [style.background]="color(n.nivel)"></span>{{ n.nivel }}</span>
          <strong>{{ n.clientes | number }}</strong>
        </button>
      }
    </div>

    <section class="tarjeta mb">
      <div class="form-rejilla">
        <label class="campo">Producto
          <select [ngModel]="producto()" (ngModelChange)="producto.set($event); irA(1)">
            <option value="Todos">Todos</option>
            @for (p of catalogos()?.productos ?? []; track p) { <option [value]="p">{{ p }}</option> }
          </select>
        </label>
        <label class="campo">Ciudad
          <select [ngModel]="ciudad()" (ngModelChange)="ciudad.set($event); irA(1)">
            <option value="">Todas</option>
            @for (c of ciudades(); track c) { <option [value]="c">{{ c }}</option> }
          </select>
        </label>
        <label class="campo">Segmento de monto
          <select [ngModel]="segmento()" (ngModelChange)="segmento.set($event); irA(1)">
            <option value="">Todos</option>
            @for (s of ['ALTO', 'MEDIO', 'BAJO']; track s) { <option [value]="s">{{ s }}</option> }
          </select>
        </label>
        <label class="campo">Nivel de riesgo
          <select [ngModel]="nivel()" (ngModelChange)="nivel.set($event); irA(1)">
            <option value="">Todos</option>
            @for (n of catalogos()?.niveles ?? []; track n) { <option [value]="n">{{ n }}</option> }
          </select>
        </label>
        <label class="campo">Ordenar por
          <select [ngModel]="orden()" (ngModelChange)="orden.set($event); irA(1)">
            <option value="riesgo_desc">Mayor riesgo</option>
            <option value="riesgo_asc">Menor riesgo</option>
            <option value="compra_desc">Mayor compra promedio</option>
            <option value="inactividad_desc">Más días sin comprar</option>
          </select>
        </label>
      </div>
    </section>

    <section class="tarjeta">
      <div class="tabla-contenedor">
        <table>
          <thead>
            <tr>
              <th>Cliente</th><th>Producto</th><th>Ciudad</th><th>Segmento de monto</th>
              <th class="num">Compras</th><th class="num">Compra promedio</th><th class="num">Días sin comprar</th>
              <th>Índice de riesgo</th><th>Nivel</th>
            </tr>
          </thead>
          <tbody>
            @for (c of pagina()?.items ?? []; track c.id_cliente) {
              <tr>
                <td>{{ c.id_cliente }}</td>
                <td>{{ c.producto }}</td>
                <td>{{ c.ciudad }}</td>
                <td>{{ c.segmento_monto }}</td>
                <td class="num">{{ c.nro_compras }}</td>
                <td class="num">$ {{ c.compra_promedio | number: '1.0-0' }}</td>
                <td class="num">{{ c.dias_ultima_compra | number }}</td>
                <td>
                  @if (c.riesgo !== null) {
                    <div class="riesgo">
                      <span class="riesgo-pista"><span class="riesgo-relleno" [style.width.%]="c.riesgo" [style.background]="color(c.nivel_riesgo)"></span></span>
                      <span>{{ c.riesgo | number: '1.0-0' }}</span>
                    </div>
                  }
                </td>
                <td><span class="chip" [class]="claseNivel(c.nivel_riesgo)">{{ c.nivel_riesgo ?? 'Sin calificar' }}</span></td>
              </tr>
            } @empty {
              <tr><td colspan="9" class="vacio">{{ cargando() ? 'Cargando…' : 'No hay clientes con esos filtros' }}</td></tr>
            }
          </tbody>
        </table>
      </div>
      @if (pagina(); as p) {
        <div class="paginador">
          <span>{{ desde() | number }}–{{ hasta() | number }} de {{ p.total | number }}</span>
          <select [ngModel]="tamano()" (ngModelChange)="tamano.set(+$event); irA(1)">
            @for (t of [25, 50, 100]; track t) { <option [value]="t">{{ t }} por página</option> }
          </select>
          <button class="pequeno" [disabled]="numPagina() === 1" (click)="irA(numPagina() - 1)">‹ Anterior</button>
          <button class="pequeno" [disabled]="hasta() >= p.total" (click)="irA(numPagina() + 1)">Siguiente ›</button>
        </div>
      }
    </section>
  `,
})
export class Clientes {
  private api = inject(ClientesService);
  protected claseNivel = claseNivel;

  catalogos = toSignal(inject(ResumenService).catalogos());
  ciudades = toSignal(
    inject(AudienciaService).variables('Todos').pipe(map((vs) => vs.find((v) => v.campo === 'ciudad')?.opciones ?? [])),
    { initialValue: [] as string[] },
  );

  producto = signal('Todos');
  ciudad = signal('');
  segmento = signal('');
  nivel = signal('');
  orden = signal('riesgo_desc');
  numPagina = signal(1);
  tamano = signal(25);

  pagina = signal<PaginaClientes | null>(null);
  cargando = signal(false);
  exportando = signal(false);

  filtro = computed<FiltroClientes>(() => ({
    producto: this.producto(),
    ciudad: this.ciudad() ? [this.ciudad()] : [],
    segmento_monto: this.segmento() ? [this.segmento()] : [],
    nivel_riesgo: this.nivel() ? [this.nivel()] : [],
    orden: this.orden(),
    pagina: this.numPagina(),
    tamano: this.tamano(),
  }));
  desde = computed(() => (this.pagina()?.total ? (this.numPagina() - 1) * this.tamano() + 1 : 0));
  hasta = computed(() => Math.min(this.numPagina() * this.tamano(), this.pagina()?.total ?? 0));

  constructor() {
    effect((onCleanup) => {
      const f = this.filtro();
      untracked(() => this.cargando.set(true));
      const sub = this.api.pagina(f).subscribe({
        next: (p) => { this.pagina.set(p); this.cargando.set(false); },
        error: () => this.cargando.set(false),
      });
      onCleanup(() => sub.unsubscribe());
    });
  }

  color(nivel: Nivel | null | undefined) { return nivel ? COLOR_NIVEL[nivel] : 'var(--tenue)'; }
  irA(p: number) { this.numPagina.set(p); }
  alternarNivel(n: Nivel) { this.nivel.set(this.nivel() === n ? '' : n); this.irA(1); }

  exportar() {
    this.exportando.set(true);
    this.api.exportar(this.filtro()).subscribe({ next: () => this.exportando.set(false), error: () => this.exportando.set(false) });
  }
}
