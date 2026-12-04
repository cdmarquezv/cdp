import { DecimalPipe } from '@angular/common';
import { Component, ElementRef, inject, signal, viewChild } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';

import { AprendizajeService, IaService, NegocioService } from '../api/servicios';
import { MensajeChat, Perfil } from '../api/tipos';
import { Avisos } from '../compartido/avisos';

interface Sugerida { producto: string; canal: string; segmentacion: string; mensaje: string; incentivo: string; }
interface Parte { texto: string; sugerida?: Sugerida; }

const BLOQUE = /---CAMPAÑA SUGERIDA---([\s\S]*?)---FIN CAMPAÑA---/g;

/** Separa el texto y los bloques ---CAMPAÑA SUGERIDA--- para ofrecer "Crear campaña" con los campos ya llenos. */
function partir(texto: string): Parte[] {
  const partes: Parte[] = [];
  let ultimo = 0;
  for (const m of texto.matchAll(BLOQUE)) {
    if (m.index! > ultimo) partes.push({ texto: texto.slice(ultimo, m.index).trim() });
    const campo = (nombre: string) => new RegExp(`${nombre}:\\s*\\[?([^\\n\\]]*)\\]?`, 'i').exec(m[1])?.[1]?.trim() ?? '';
    partes.push({
      texto: '',
      sugerida: { producto: campo('Producto'), canal: campo('Canal'), segmentacion: campo('Segmentación'), mensaje: campo('Mensaje'), incentivo: campo('Incentivo') },
    });
    ultimo = m.index! + m[0].length;
  }
  if (ultimo < texto.length) partes.push({ texto: texto.slice(ultimo).trim() });
  return partes.filter((p) => p.texto || p.sugerida);
}

@Component({
  selector: 'cdp-asistente',
  imports: [FormsModule, DecimalPipe],
  template: `
    <div class="encabezado">
      <div>
        <h1>Asistente</h1>
        <p>Conversa sobre tu base y tus campañas. Conoce el perfil del negocio y lo que funcionó antes.</p>
      </div>
    </div>

    <div class="pestanas">
      @for (t of pestanas; track t) {
        <button [class.actual]="pestana() === t" (click)="pestana.set(t)">{{ t }}</button>
      }
    </div>

    @switch (pestana()) {
      @case ('Chat') {
        <section class="tarjeta chat">
          <div class="chat-mensajes" #lista>
            @if (!mensajes().length) {
              <div class="vacio">
                <p>Prueba con:</p>
                @for (e of ejemplos; track e) {
                  <p><button class="enlace" (click)="borrador = e; enviar()">“{{ e }}”</button></p>
                }
              </div>
            }
            @for (m of mensajes(); track $index) {
              <div class="burbuja" [class]="m.rol">
                @for (p of partes(m); track $index) {
                  @if (p.sugerida; as s) {
                    <div class="sugerida">
                      <strong>Campaña sugerida</strong>
                      <dl>
                        <dt>Producto</dt><dd>{{ s.producto }}</dd>
                        <dt>Canal</dt><dd>{{ s.canal }}</dd>
                        <dt>Segmentación</dt><dd>{{ s.segmentacion }}</dd>
                        <dt>Mensaje</dt><dd>{{ s.mensaje }}</dd>
                        <dt>Incentivo</dt><dd>{{ s.incentivo }}</dd>
                      </dl>
                      <button class="primario pequeno" (click)="crearCampana(s)">Crear campaña con esto</button>
                    </div>
                  } @else {
                    <div>{{ p.texto }}</div>
                  }
                }
              </div>
            }
            @if (pensando()) { <div class="burbuja assistant tenue">Pensando…</div> }
          </div>
          <div class="chat-entrada">
            <textarea [(ngModel)]="borrador" placeholder="Escribe tu pregunta… (Enter envía, Shift+Enter salto de línea)"
                      (keydown.enter)="alPulsarEnter($any($event))"></textarea>
            <button class="primario" (click)="enviar()" [disabled]="pensando() || !borrador.trim()">Enviar</button>
          </div>
        </section>
      }
      @case ('Perfil del negocio') {
        @if (perfil(); as p) {
          <section class="tarjeta">
            <p class="tenue">El asistente y la estrategia por nivel usan este perfil como contexto.</p>
            <div class="form-rejilla">
              <label class="campo">Nombre de la empresa <input [(ngModel)]="p.nombre_empresa" /></label>
              <label class="campo">Sector <input [(ngModel)]="p.sector" /></label>
              <label class="campo">Canales preferidos <input [(ngModel)]="p.canales_preferidos" /></label>
              <label class="campo ancho-completo">Descripción <textarea [(ngModel)]="p.descripcion" rows="3"></textarea></label>
              <label class="campo ancho-completo">Cliente típico <textarea [(ngModel)]="p.cliente_tipico" rows="2"></textarea></label>
              <label class="campo ancho-completo">Objetivos principales <textarea [(ngModel)]="p.objetivos" rows="2"></textarea></label>
            </div>
            <div class="fila" style="margin-top: 14px"><span class="espacio"></span><button class="primario" (click)="guardarPerfil(p)">Guardar perfil</button></div>
          </section>
        }
      }
      @case ('Memoria') {
        @if (aprendizaje(); as a) {
          <div class="kpis">
            <div class="kpi"><span>Campañas medidas</span><strong>{{ a.totales.campanas }}</strong></div>
            <div class="kpi"><span>Enviados</span><strong>{{ a.totales.enviados | number }}</strong></div>
            <div class="kpi"><span>Conversión global</span><strong>{{ a.totales.tasa_conversion | number: '1.1-1' }}%</strong></div>
          </div>
          <section class="tarjeta">
            <h2>Segmentos ganadores (conversión ≥ 8 %)</h2>
            <div class="tabla-contenedor">
              <table>
                <thead><tr><th>Campaña</th><th>Segmento</th><th>Canal</th><th>Incentivo</th><th class="num">Conversión</th></tr></thead>
                <tbody>
                  @for (g of a.segmentos_ganadores; track g.id) {
                    <tr><td>{{ g.nombre }}</td><td>{{ g.segmento }}</td><td>{{ g.canal }}</td><td>{{ g.incentivo }}</td><td class="num">{{ g.tasa_conversion }}%</td></tr>
                  } @empty {
                    <tr><td colspan="5" class="vacio">Todavía no hay campañas con conversión de 8 % o más.</td></tr>
                  }
                </tbody>
              </table>
            </div>
          </section>
        }
      }
    }
  `,
})
export class Asistente {
  private ia = inject(IaService);
  private negocio = inject(NegocioService);
  private avisos = inject(Avisos);
  private router = inject(Router);
  private lista = viewChild<ElementRef<HTMLElement>>('lista');

  pestanas = ['Chat', 'Perfil del negocio', 'Memoria'];
  pestana = signal('Chat');
  ejemplos = [
    '¿Qué hago con los clientes en riesgo crítico?',
    '¿Qué canal me ha funcionado mejor?',
    'Propón una campaña para clientes de alto valor que llevan meses sin comprar',
  ];

  mensajes = signal<MensajeChat[]>([]);
  pensando = signal(false);
  borrador = '';

  perfil = toSignal(this.negocio.perfil());
  aprendizaje = toSignal(inject(AprendizajeService).resumen());

  alPulsarEnter(e: KeyboardEvent) {
    if (e.shiftKey) return;
    e.preventDefault();
    this.enviar();
  }

  partes(m: MensajeChat): Parte[] { return m.rol === 'assistant' ? partir(m.texto) : [{ texto: m.texto }]; }

  enviar() {
    const texto = this.borrador.trim();
    if (!texto || this.pensando()) return;
    this.borrador = '';
    this.mensajes.update((ms) => [...ms, { rol: 'user', texto }]);
    this.pensando.set(true);
    this.bajar();
    this.ia.chat(this.mensajes()).subscribe({
      next: (r) => {
        this.mensajes.update((ms) => [...ms, { rol: 'assistant', texto: r.texto, fuente: r.fuente }]);
        this.pensando.set(false);
        this.bajar();
      },
      error: () => this.pensando.set(false),
    });
  }

  private bajar() {
    setTimeout(() => this.lista()?.nativeElement.scrollTo({ top: 1e9, behavior: 'smooth' }));
  }

  crearCampana(s: Sugerida) {
    const canal = ['WhatsApp', 'SMS', 'Email', 'Ambos'].find((c) => s.canal.includes(c)) ?? 'Email';
    const nivel = ['CRÍTICO', 'ALTO', 'MEDIO', 'BAJO'].find((n) => s.segmentacion.toUpperCase().includes(n));
    this.router.navigate(['/campanas/nueva'], {
      queryParams: { nombre: 'Sugerida por el asistente', canal, nivel, mensaje: s.mensaje, incentivo: s.incentivo, descripcion: `Segmentación sugerida: ${s.segmentacion}` },
    });
  }

  guardarPerfil(p: Perfil) {
    this.negocio.guardar(p).subscribe(() => this.avisos.ok('Perfil guardado'));
  }
}
