import { DecimalPipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toObservable, toSignal } from '@angular/core/rxjs-interop';
import { AbstractControl, NonNullableFormBuilder, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { catchError, debounceTime, of, startWith, switchMap } from 'rxjs';

import { AudienciaService, CampanasService, ResumenService } from '../api/servicios';
import { Campana, Canal, FiltroAudiencia, Filtros, Rango, Variable, VistaPrevia } from '../api/tipos';
import { Avisos } from '../compartido/avisos';
import { Barras } from '../compartido/barras';
import { SeleccionMultiple } from '../compartido/seleccion-multiple';
import { esRango, hoyISO } from '../compartido/util';

function fechasValidas(g: AbstractControl): ValidationErrors | null {
  const { fecha_inicio, fecha_fin } = g.value as { fecha_inicio: string; fecha_fin: string };
  return fecha_inicio && fecha_fin && fecha_fin < fecha_inicio ? { fechas: true } : null;
}

@Component({
  selector: 'cdp-nueva-campana',
  imports: [ReactiveFormsModule, DecimalPipe, RouterLink, Barras, SeleccionMultiple],
  template: `
    <div class="encabezado">
      <div>
        <h1>Nueva campaña</h1>
        <p>Define la audiencia con las variables de segmentación y mira cuántos clientes alcanza antes de lanzarla.</p>
      </div>
    </div>

    @if (creada(); as c) {
      <section class="tarjeta mb" style="border-color: var(--bajo)">
        <h2>Campaña #{{ c.id }} {{ c.estado === 'activa' ? 'lanzada' : 'guardada como borrador' }}</h2>
        <p>
          {{ c.nombre }} · {{ c.alcance | number }} clientes por {{ c.canal }}.
          @if (c.estado === 'activa') { Lanzar no envía mensajes: descarga los destinatarios y envíalos desde tu plataforma de envío. }
        </p>
        <div class="fila">
          <button class="primario" (click)="excelCampana(c.id)">Descargar Excel de la campaña</button>
          <a routerLink="/campanas"><button>Ver campañas</button></a>
          <button class="enlace" (click)="reiniciar()">Crear otra</button>
        </div>
      </section>
    }

    <form [formGroup]="form" class="rejilla" style="grid-template-columns: minmax(0, 1fr) 340px; align-items: start">
      <div class="rejilla">
        <section class="tarjeta">
          <h2>1. Datos de la campaña</h2>
          <div class="form-rejilla">
            <label class="campo ancho-completo">Nombre
              <input formControlName="nombre" placeholder="Ej.: Reactivación fin de año" />
              @if (form.controls.nombre.touched && form.controls.nombre.invalid) { <span class="error-campo">El nombre es obligatorio</span> }
            </label>
            <label class="campo">Producto
              <select formControlName="producto">
                <option value="Todos">Todos</option>
                @for (p of catalogos()?.productos ?? []; track p) { <option [value]="p">{{ p }}</option> }
              </select>
            </label>
            <label class="campo">Canal
              <select formControlName="canal">
                @for (c of catalogos()?.canales ?? []; track c) { <option [value]="c">{{ c }}</option> }
              </select>
            </label>
            <label class="campo">Inicio <input type="date" formControlName="fecha_inicio" /></label>
            <label class="campo">Fin <input type="date" formControlName="fecha_fin" />
              @if (form.hasError('fechas')) { <span class="error-campo">El fin no puede ser antes del inicio</span> }
            </label>
            <label class="campo ancho-completo">Descripción <textarea formControlName="descripcion" rows="2"></textarea></label>
          </div>
        </section>

        <section class="tarjeta">
          <div class="fila mb">
            <h2 style="margin: 0">2. Segmentación</h2>
            <span class="espacio"></span>
            <select #agregar (change)="agregarVariable(agregar.value); agregar.value = ''">
              <option value="">＋ Agregar variable…</option>
              @for (v of disponibles(); track v.campo) { <option [value]="v.campo">{{ v.etiqueta }}</option> }
            </select>
          </div>
          @for (v of elegidas(); track v.campo) {
            <div class="tarjeta mb" style="background: var(--tarjeta-2); padding: 12px">
              <div class="fila" style="margin-bottom: 8px">
                <strong>{{ v.etiqueta }}</strong>
                <span class="espacio"></span>
                <button type="button" class="enlace" (click)="quitarVariable(v.campo)">Quitar</button>
              </div>
              @if (v.tipo === 'numerica') {
                <div class="fila">
                  <label class="campo">Desde <input type="number" [min]="v.min!" [max]="v.max!" [value]="rango(v.campo).min" (input)="cambiarRango(v.campo, 'min', $any($event.target).value)" /></label>
                  <label class="campo">Hasta <input type="number" [min]="v.min!" [max]="v.max!" [value]="rango(v.campo).max" (input)="cambiarRango(v.campo, 'max', $any($event.target).value)" /></label>
                  <span class="tenue">Rango en la base: {{ v.min | number: '1.0-0' }} a {{ v.max | number: '1.0-0' }}</span>
                </div>
              } @else {
                <cdp-seleccion-multiple [opciones]="v.opciones ?? []" [seleccion]="lista(v.campo)" (seleccionChange)="cambiarLista(v.campo, $event)" />
              }
            </div>
          } @empty {
            <p class="tenue">Sin variables: la audiencia son todos los clientes contactables del producto y el canal elegidos.</p>
          }
        </section>

        <section class="tarjeta">
          <h2>3. Mensaje</h2>
          <div class="form-rejilla">
            <label class="campo ancho-completo">Asunto (correo) <input formControlName="asunto" maxlength="120" /></label>
            <label class="campo">Prioridad
              <select formControlName="prioridad">
                @for (p of catalogos()?.prioridades ?? []; track p) { <option [value]="p">{{ p }}</option> }
              </select>
            </label>
            <label class="campo">Incentivo
              <select formControlName="incentivo">
                @for (i of incentivos(); track i) { <option [value]="i">{{ i }}</option> }
              </select>
            </label>
            <label class="campo ancho-completo">Mensaje
              <textarea formControlName="mensaje" rows="4"></textarea>
              <span class="tenue">{{ form.controls.mensaje.value.length }} caracteres{{ form.controls.mensaje.value.length > 160 ? ' · más de un SMS' : '' }}</span>
            </label>
          </div>
        </section>
      </div>

      <aside class="tarjeta sticky">
        <h2>Audiencia</h2>
        @if (vista(); as v) {
          <div class="kpi" style="padding: 0; border: 0; margin-bottom: 12px">
            <strong style="font-size: 32px">{{ v.total | number }}</strong>
            <small>clientes · {{ v.porcentaje_base | number: '1.1-1' }}% de la base</small>
          </div>
          <h3>Por producto</h3>
          <cdp-barras [barras]="barras(v.por_producto)" />
          <h3 style="margin-top: 12px">Top 6 ciudades</h3>
          <cdp-barras [barras]="barras(v.top_ciudades)" />
        } @else {
          <p class="cargando">Calculando…</p>
        }
        <div class="rejilla" style="margin-top: 16px; gap: 8px">
          <button type="button" (click)="exportarSegmento()" [disabled]="!vista()?.total">Descargar segmento (Excel)</button>
          <button type="button" (click)="guardar('borrador')" [disabled]="enviando()">Guardar borrador</button>
          <button type="button" class="primario" (click)="guardar('activa')" [disabled]="enviando() || !vista()?.total">Lanzar campaña</button>
        </div>
      </aside>
    </form>
  `,
})
export class NuevaCampana {
  private audiencia = inject(AudienciaService);
  private campanas = inject(CampanasService);
  private avisos = inject(Avisos);

  catalogos = toSignal(inject(ResumenService).catalogos());

  form = inject(NonNullableFormBuilder).group(
    {
      nombre: ['', Validators.required],
      producto: ['Todos'],
      canal: ['Email' as Canal],
      fecha_inicio: [hoyISO()],
      fecha_fin: [hoyISO(15)],
      descripcion: [''],
      asunto: [''],
      prioridad: ['Normal'],
      incentivo: ['Ninguno'],
      mensaje: [''],
    },
    { validators: fechasValidas },
  );

  private producto = toSignal(this.form.controls.producto.valueChanges.pipe(startWith(this.form.controls.producto.value)), { requireSync: true });
  private canal = toSignal(this.form.controls.canal.valueChanges.pipe(startWith(this.form.controls.canal.value)), { requireSync: true });

  variables = signal<Variable[]>([]);
  campos = signal<string[]>([]);
  valores = signal<Filtros>({});
  vista = signal<VistaPrevia | null>(null);
  enviando = signal(false);
  creada = signal<Campana | null>(null);
  incentivoExtra = signal<string | null>(null);

  elegidas = computed(() => this.campos().map((c) => this.variables().find((v) => v.campo === c)).filter((v): v is Variable => !!v));
  disponibles = computed(() => this.variables().filter((v) => !this.campos().includes(v.campo)));
  incentivos = computed(() => {
    const base = this.catalogos()?.incentivos ?? [];
    const extra = this.incentivoExtra();
    return extra && !base.includes(extra) ? [...base, extra] : base;
  });

  /** Las listas vacías no filtran. */
  filtros = computed<Filtros>(() => {
    const salida: Filtros = {};
    for (const campo of this.campos()) {
      const v = this.valores()[campo];
      if (v && (esRango(v) || v.length)) salida[campo] = v;
    }
    return salida;
  });
  filtroAudiencia = computed<FiltroAudiencia>(() => ({ producto: this.producto(), canal: this.canal(), filtros: this.filtros() }));

  constructor() {
    const q = inject(ActivatedRoute).snapshot.queryParamMap;
    let nivelSugerido = q.get('nivel');

    toObservable(this.producto).pipe(switchMap((p) => this.audiencia.variables(p)), takeUntilDestroyed()).subscribe((vs) => {
      this.variables.set(vs);
      this.campos.update((cs) => cs.filter((c) => vs.some((v) => v.campo === c)));
      if (nivelSugerido) {
        this.agregarVariable('nivel_riesgo');
        this.cambiarLista('nivel_riesgo', [nivelSugerido]);
        nivelSugerido = null;
      }
    });

    toObservable(this.filtroAudiencia).pipe(
      debounceTime(400),
      switchMap((f) => this.audiencia.vistaPrevia(f).pipe(catchError(() => of(null)))),
      takeUntilDestroyed(),
    ).subscribe((v) => this.vista.set(v));

    // Prellenado desde el Asistente (campaña sugerida).
    const canal = q.get('canal') as Canal | null;
    this.form.patchValue({
      nombre: q.get('nombre') ?? '',
      mensaje: q.get('mensaje') ?? '',
      descripcion: q.get('descripcion') ?? '',
      ...(canal && ['Email', 'SMS', 'Ambos', 'WhatsApp'].includes(canal) ? { canal } : {}),
    });
    const incentivo = q.get('incentivo');
    if (incentivo) {
      this.incentivoExtra.set(incentivo);
      this.form.patchValue({ incentivo });
    }
  }

  agregarVariable(campo: string) {
    const v = this.variables().find((x) => x.campo === campo);
    if (!v) return;
    this.valores.update((vals) => ({ ...vals, [campo]: v.tipo === 'numerica' ? { min: v.min ?? 0, max: v.max ?? 0 } : [] }));
    this.campos.update((cs) => [...cs, campo]);
  }

  quitarVariable(campo: string) {
    this.campos.update((cs) => cs.filter((c) => c !== campo));
  }

  rango(campo: string): Rango {
    const v = this.valores()[campo];
    return v && esRango(v) ? v : { min: 0, max: 0 };
  }

  lista(campo: string): string[] {
    const v = this.valores()[campo];
    return v && !esRango(v) ? v : [];
  }

  cambiarRango(campo: string, extremo: 'min' | 'max', valor: string) {
    if (valor === '' || isNaN(+valor)) return;
    this.valores.update((vals) => ({ ...vals, [campo]: { ...this.rango(campo), [extremo]: +valor } }));
  }

  cambiarLista(campo: string, seleccion: string[]) {
    this.valores.update((vals) => ({ ...vals, [campo]: seleccion }));
  }

  barras(conteos: { valor: string; clientes: number }[]) {
    return conteos.map((c) => ({ etiqueta: c.valor, valor: c.clientes }));
  }

  exportarSegmento() {
    this.audiencia.exportar(this.filtroAudiencia()).subscribe();
  }

  excelCampana(id: number) {
    this.campanas.excel(id).subscribe();
  }

  guardar(estado: 'borrador' | 'activa') {
    this.form.markAllAsTouched();
    if (this.form.invalid) {
      this.avisos.error('Revisa los datos de la campaña: falta el nombre o las fechas no cuadran.');
      return;
    }
    this.enviando.set(true);
    const datos = this.form.getRawValue();
    this.campanas.crear({
      ...datos,
      filtros: this.filtros(),
      variables_elegidas: this.elegidas().filter((v) => v.campo in this.filtros()).map((v) => v.etiqueta),
      estado,
    }).subscribe({
      next: (c) => {
        this.creada.set(c);
        this.enviando.set(false);
        this.avisos.ok(estado === 'activa' ? 'Campaña lanzada' : 'Borrador guardado');
        window.scrollTo({ top: 0, behavior: 'smooth' });
      },
      error: () => this.enviando.set(false),
    });
  }

  reiniciar() {
    this.creada.set(null);
    this.form.reset();
    this.campos.set([]);
    this.valores.set({});
  }
}
