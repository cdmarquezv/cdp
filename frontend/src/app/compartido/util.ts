import { Filtros, Nivel, Rango, Variable } from '../api/tipos';

export const COLOR_NIVEL: Record<Nivel, string> = {
  'CRÍTICO': '#f87171',
  'ALTO': '#fb923c',
  'MEDIO': '#facc15',
  'BAJO': '#4ade80',
};

export const PALETA = ['#3b82f6', '#a78bfa', '#22d3ee', '#f472b6', '#34d399', '#fbbf24'];

export function claseNivel(nivel: string | null | undefined): string {
  return 'nivel-' + (nivel ?? 'ninguno').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
}

export function esRango(v: string[] | Rango): v is Rango {
  return !Array.isArray(v);
}

/** "Ciudad: Bogotá, Cali" / "Compra promedio: 50.000 a 200.000" */
export function describirFiltros(filtros: Filtros, variables: Variable[] = []): string[] {
  const etiqueta = (campo: string) => variables.find((v) => v.campo === campo)?.etiqueta ?? ETIQUETAS[campo] ?? campo;
  const numero = (n: number) => n.toLocaleString('es-CO', { maximumFractionDigits: 0 });
  return Object.entries(filtros).map(([campo, valor]) =>
    esRango(valor) ? `${etiqueta(campo)}: ${numero(valor.min)} a ${numero(valor.max)}` : `${etiqueta(campo)}: ${valor.join(', ')}`,
  );
}

const ETIQUETAS: Record<string, string> = {
  compra_promedio: 'Compra promedio',
  nro_compras: 'Número de compras',
  dias_ultima_compra: 'Días desde la última compra',
  recencia_promedio: 'Días promedio entre compras',
  edad: 'Edad',
  ciudad: 'Ciudad',
  departamento: 'Departamento',
  marca_favorita: 'Marca favorita',
  sexo: 'Sexo',
  mes_mas_compra: 'Mes de más compra',
  tienda_favorita: 'Tienda favorita',
  segmento_recencia: 'Segmento de recencia',
  segmento_frecuencia: 'Segmento de frecuencia',
  segmento_monto: 'Segmento de monto',
  nivel_riesgo: 'Nivel de riesgo',
};

export function hoyISO(dias = 0): string {
  const d = new Date();
  d.setDate(d.getDate() + dias);
  return d.toLocaleDateString('en-CA'); // AAAA-MM-DD en hora local
}
