import { HttpClient, HttpParams, HttpResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, tap } from 'rxjs';

import {
  Aprendizaje, Campana, CampanaNueva, Catalogos, FiltroAudiencia, FugaResumen, Job, MensajeChat, Modelo,
  PaginaClientes, Perfil, Recomendacion, Resultado, Resumen, SegmentoEstrategia, SegmentoStats, Variable, VistaPrevia,
  Fuente, Nivel, ClienteFila,
} from './tipos';

const API = '/api';

/** Descarga un archivo generado por el backend. Los datos personales nunca quedan en una URL. */
function guardarArchivo(respuesta: HttpResponse<Blob>, nombrePorDefecto: string): void {
  const disposicion = respuesta.headers.get('Content-Disposition') ?? '';
  const nombre = /filename="?([^"]+)"?/.exec(disposicion)?.[1] ?? nombrePorDefecto;
  const url = URL.createObjectURL(respuesta.body!);
  const enlace = document.createElement('a');
  enlace.href = url;
  enlace.download = nombre;
  enlace.click();
  URL.revokeObjectURL(url);
}

function descarga(obs: Observable<HttpResponse<Blob>>, nombre: string): Observable<HttpResponse<Blob>> {
  return obs.pipe(tap((r) => guardarArchivo(r, nombre)));
}

function params(valores: Record<string, string | number | string[] | null | undefined>): HttpParams {
  let p = new HttpParams();
  for (const [clave, valor] of Object.entries(valores)) {
    if (valor === null || valor === undefined || valor === '') continue;
    for (const v of Array.isArray(valor) ? valor : [valor]) p = p.append(clave, String(v));
  }
  return p;
}

@Injectable({ providedIn: 'root' })
export class ResumenService {
  private http = inject(HttpClient);
  resumen() { return this.http.get<Resumen>(`${API}/resumen`); }
  catalogos() { return this.http.get<Catalogos>(`${API}/catalogos`); }
}

@Injectable({ providedIn: 'root' })
export class AudienciaService {
  private http = inject(HttpClient);
  variables(producto: string) { return this.http.get<Variable[]>(`${API}/segmentacion/variables`, { params: { producto } }); }
  vistaPrevia(f: FiltroAudiencia) { return this.http.post<VistaPrevia>(`${API}/audiencia/vista-previa`, f); }
  exportar(f: FiltroAudiencia) {
    return descarga(this.http.post(`${API}/audiencia/exportar`, f, { responseType: 'blob', observe: 'response' }), 'segmento.xlsx');
  }
}

export interface FiltroClientes {
  producto: string;
  ciudad: string[];
  segmento_monto: string[];
  nivel_riesgo: string[];
  orden: string;
  pagina: number;
  tamano: number;
}

@Injectable({ providedIn: 'root' })
export class ClientesService {
  private http = inject(HttpClient);
  pagina(f: FiltroClientes) { return this.http.get<PaginaClientes>(`${API}/clientes`, { params: params({ ...f }) }); }
  exportar(f: FiltroClientes) {
    const { pagina: _p, tamano: _t, ...resto } = f;
    return descarga(this.http.get(`${API}/clientes/exportar`, { params: params(resto), responseType: 'blob', observe: 'response' }), 'clientes.xlsx');
  }
}

@Injectable({ providedIn: 'root' })
export class CampanasService {
  private http = inject(HttpClient);
  listar(filtro: { estado?: string; producto?: string; canal?: string } = {}) {
    return this.http.get<Campana[]>(`${API}/campanas`, { params: params(filtro) });
  }
  crear(c: CampanaNueva) { return this.http.post<Campana>(`${API}/campanas`, c); }
  accion(id: number, accion: 'lanzar' | 'pausar' | 'reanudar' | 'finalizar') {
    return this.http.post<Campana>(`${API}/campanas/${id}/${accion}`, {});
  }
  registrarResultado(id: number, r: Resultado) { return this.http.post<Campana>(`${API}/campanas/${id}/resultados`, r); }
  excel(id: number) {
    return descarga(this.http.get(`${API}/campanas/${id}/excel`, { responseType: 'blob', observe: 'response' }), `campana_${id}.xlsx`);
  }
}

@Injectable({ providedIn: 'root' })
export class FugaService {
  private http = inject(HttpClient);
  resumen() { return this.http.get<FugaResumen>(`${API}/fuga/resumen`); }
  recomendaciones() { return this.http.get<Recomendacion[]>(`${API}/fuga/recomendaciones`); }
  crearCampana(nivel: Nivel) { return this.http.post<Campana>(`${API}/fuga/recomendaciones/${encodeURIComponent(nivel)}/campana`, {}); }
}

@Injectable({ providedIn: 'root' })
export class IaService {
  private http = inject(HttpClient);
  estado() { return this.http.get<{ gemini: boolean; modelo: string | null }>(`${API}/ia/estado`); }
  segmentos() { return this.http.get<SegmentoStats[]>(`${API}/ia/segmentos`); }
  estrategia(entrada: { objetivo: string; canal: string; tono: string; restricciones: string }) {
    return this.http.post<{ fuente: Fuente; segmentos: SegmentoEstrategia[] }>(`${API}/ia/estrategia`, entrada);
  }
  crearCampanas(segmentos: SegmentoEstrategia[], niveles?: Nivel[]) {
    return this.http.post<Campana[]>(`${API}/ia/estrategia/campanas`, { segmentos, niveles: niveles ?? null });
  }
  muestra(nivel: Nivel, limite = 200) {
    return this.http.get<Omit<ClienteFila, 'segmento_monto' | 'nivel_riesgo'>[]>(
      `${API}/ia/segmentos/${encodeURIComponent(nivel)}/clientes`, { params: { limite } });
  }
  chat(mensajes: MensajeChat[]) {
    return this.http.post<{ texto: string; fuente: Fuente }>(`${API}/ia/chat`, {
      mensajes: mensajes.map(({ rol, texto }) => ({ rol, texto })),
    });
  }
}

@Injectable({ providedIn: 'root' })
export class NegocioService {
  private http = inject(HttpClient);
  perfil() { return this.http.get<Perfil>(`${API}/negocio/perfil`); }
  guardar(p: Perfil) { return this.http.put<Perfil>(`${API}/negocio/perfil`, p); }
}

@Injectable({ providedIn: 'root' })
export class AprendizajeService {
  private http = inject(HttpClient);
  resumen() { return this.http.get<Aprendizaje>(`${API}/aprendizaje`); }
}

@Injectable({ providedIn: 'root' })
export class ModeloService {
  private http = inject(HttpClient);
  vigente() { return this.http.get<Modelo>(`${API}/modelo`); }
  reentrenar(umbral_dias: number) { return this.http.post<{ job_id: string }>(`${API}/modelo/reentrenar`, { umbral_dias }); }
  job(id: string) { return this.http.get<Job>(`${API}/modelo/jobs/${id}`); }
}
