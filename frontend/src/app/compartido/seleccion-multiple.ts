import { Component, computed, input, model, signal } from '@angular/core';

/** Selección múltiple con buscador. */
@Component({
  selector: 'cdp-seleccion-multiple',
  template: `
    @if (opciones().length > 8) {
      <input class="buscador" placeholder="Buscar…" [value]="busqueda()" (input)="busqueda.set($any($event.target).value)" />
    }
    <div class="opciones">
      @for (o of visibles(); track o) {
        <label class="opcion">
          <input type="checkbox" [checked]="seleccion().includes(o)" (change)="alternar(o)" />
          {{ o }}
        </label>
      }
    </div>
    <div class="fila-acciones">
      <button type="button" class="enlace" (click)="seleccion.set(opciones())">Todas</button>
      <button type="button" class="enlace" (click)="seleccion.set([])">Ninguna</button>
      <span class="tenue">{{ seleccion().length }} de {{ opciones().length }}</span>
    </div>
  `,
})
export class SeleccionMultiple {
  opciones = input.required<string[]>();
  seleccion = model<string[]>([]);
  busqueda = signal('');
  visibles = computed(() => {
    const b = this.busqueda().toLowerCase();
    return b ? this.opciones().filter((o) => o.toLowerCase().includes(b)) : this.opciones();
  });

  alternar(o: string) {
    this.seleccion.update((s) => (s.includes(o) ? s.filter((x) => x !== o) : [...s, o]));
  }
}
