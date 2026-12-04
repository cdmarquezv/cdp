// Tipos de la API. En la versión de producción conviene generarlos desde el OpenAPI de FastAPI (/openapi.json).

export type Nivel = 'CRÍTICO' | 'ALTO' | 'MEDIO' | 'BAJO';
export type Canal = 'Email' | 'SMS' | 'Ambos' | 'WhatsApp';
export type Fuente = 'gemini' | 'demo';

export interface Conteo { valor: string; clientes: number; }

export interface Resumen {
  total_clientes: number;
  por_producto: { producto: string; clientes: number }[];
  campanas: number;
  campanas_activas: number;
  top_ciudades: Conteo[];
}

export interface Catalogos {
  productos: string[];
  canales: Canal[];
  incentivos: string[];
  prioridades: string[];
  niveles: Nivel[];
  estados: string[];
}

export interface Rango { min: number; max: number; }
export type Filtros = Record<string, string[] | Rango>;

export interface Variable {
  campo: string;
  etiqueta: string;
  tipo: 'numerica' | 'categorica';
  min?: number;
  max?: number;
  opciones?: string[];
}

export interface FiltroAudiencia { producto: string; canal?: Canal | null; filtros: Filtros; }

export interface VistaPrevia {
  total: number;
  porcentaje_base: number;
  por_producto: Conteo[];
  top_ciudades: Conteo[];
}

export interface Resultado { tasa_apertura: number; tasa_conversion: number; notas: string; registrado_en?: string; }

export interface Campana {
  id: number;
  nombre: string;
  producto: string;
  estado: 'borrador' | 'activa' | 'pausada' | 'finalizada';
  canal: Canal;
  alcance: number;
  enviados: number;
  abiertos: number;
  conversiones: number;
  fecha_inicio: string;
  fecha_fin: string;
  filtros: Filtros;
  variables_elegidas: string[];
  mensaje: string;
  asunto: string;
  descripcion: string;
  prioridad: string;
  incentivo: string;
  origen: 'manual' | 'fuga' | 'ia';
  creado_en: string;
  lanzado_en: string | null;
  resultado: Resultado | null;
}

export interface CampanaNueva {
  nombre: string;
  producto: string;
  canal: Canal;
  descripcion: string;
  fecha_inicio: string;
  fecha_fin: string;
  filtros: Filtros;
  variables_elegidas: string[];
  mensaje: string;
  asunto: string;
  prioridad: string;
  incentivo: string;
  estado: 'borrador' | 'activa';
}

export interface ClienteFila {
  id_cliente: string;
  producto: string;
  ciudad: string;
  segmento_monto: string;
  nro_compras: number;
  compra_promedio: number;
  dias_ultima_compra: number;
  riesgo: number | null;
  nivel_riesgo: Nivel | null;
}

export interface PaginaClientes {
  total: number;
  pagina: number;
  tamano: number;
  items: ClienteFila[];
  por_nivel: { nivel: Nivel; clientes: number }[];
}

export interface FugaResumen {
  analizados: number;
  en_riesgo: number;
  riesgo_promedio: number;
  riesgo_p75: number;
  distribucion: { nivel: Nivel; clientes: number; porcentaje: number }[];
  umbral_dias: number;
  id_modelo: number;
  fecha_corte: string;
}

export interface Recomendacion {
  nivel: Nivel;
  clientes: number;
  accion: string;
  canal: Canal;
  incentivo: string;
  prioridad: string;
  mensaje: string;
}

export interface SegmentoStats {
  nivel: Nivel;
  clientes: number;
  porcentaje: number;
  compra_promedio: number;
  nro_compras_promedio: number;
  dias_inactivo_promedio: number;
  top_ciudades: string[];
  top_segmento_monto: string[];
}

export interface SegmentoEstrategia {
  nivel: Nivel;
  accion: string;
  canal: Canal;
  timing: string;
  incentivo: string;
  asunto_email: string;
  copy_sms: string;
  copy_email: string;
  razon: string;
}

export interface MensajeChat { rol: 'user' | 'assistant'; texto: string; fuente?: Fuente; }

export interface Perfil {
  nombre_empresa: string;
  sector: string;
  descripcion: string;
  cliente_tipico: string;
  objetivos: string;
  canales_preferidos: string;
}

export interface FilaAprendizaje {
  grupo: string;
  campanas: number;
  enviados: number;
  abiertos: number;
  conversiones: number;
  tasa_apertura: number;
  tasa_conversion: number;
}

export interface Aprendizaje {
  totales: Omit<FilaAprendizaje, 'grupo'>;
  por_canal: FilaAprendizaje[];
  por_incentivo: FilaAprendizaje[];
  por_origen: FilaAprendizaje[];
  por_mes: FilaAprendizaje[];
  segmentos_ganadores: { id: number; nombre: string; canal: string; incentivo: string; segmento: string; tasa_conversion: number }[];
}

export interface Modelo {
  id: number;
  entrenado_en: string;
  fecha_corte: string;
  umbral_dias: number;
  c_index_entrenamiento: number;
  c_index_validacion: number;
  n_clientes: number;
  tasa_fuga: number;
  razones_de_riesgo: Record<string, number>;
  cortes: Record<Nivel, number>;
}

export interface Job {
  id: string;
  estado: 'en_cola' | 'corriendo' | 'terminado' | 'error';
  umbral_dias: number;
  inicio: string;
  fin: string | null;
  log: string;
  id_modelo: number | null;
}
