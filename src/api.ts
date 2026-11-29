/// <reference types="vite/client" />
// Acceso a la API de SIA-T y tipos de sus respuestas.

export const API_URL: string = (import.meta.env.VITE_API_URL as string | undefined) ?? "https://proyecto-siat.onrender.com";

export type Nivel = "Riesgo alto" | "Riesgo medio" | "Riesgo bajo";

export type Rol = "docente" | "coordinacion" | "psicologia" | "direccion" | "administrador";

export interface Usuario {
  nombre: string;
  email: string;
  rol: Rol;
  grados: string[];
}

export interface CuentaDemo {
  rol: Rol;
  nombre: string;
  email: string;
  password: string;
}

/** Estado reducido y público: lo único que se pide antes de iniciar sesión. */
export interface EstadoPublico {
  base_de_datos: { conectada: boolean };
  tipo_datos: "practica" | "reales" | null;
  demo: boolean;
  cuentas_demo: CuentaDemo[];
}

export interface Estado {
  base_de_datos: { conectada: boolean; error?: string };
  tipo_datos: "practica" | "reales" | null;
  estudiantes: number;
  notas: number;
  periodos: { codigo: string; nombre: string }[];
  periodo_actual: { codigo: string; nombre: string } | null;
  ultima_carga: { fecha: string; archivo: string; notas_cargadas: number } | null;
  nivel_de_riesgo: { origen: string | null; version: string | null; fecha: string | null; explicacion: string };
  modelo: { nombre: string; arquitectura: string; base: string; exactitud: number; fecha_entrenamiento: string } | null;
}

export interface Estudiante {
  id: number;
  codigo: string;
  nombre: string;
  grado: string;
  nivel_educativo: string;
  periodo: string;
  periodo_nombre: string;
  promedio: number;
  nivel: Nivel;
  probabilidad: number;
  resumen: string;
  cursos: number;
  cursos_alto: number;
  cursos_medio: number;
}

export interface CursoEvaluado {
  curso: string;
  area: string;
  nota: number;
  examen: number | null;
  trabajos: number | null;
  nota_previa: number | null;
  cambio: number | null;
  probabilidad: number;
  nivel: Nivel;
  por_validar: boolean;
}

export interface Informe {
  nivel: Nivel;
  probabilidad: number;
  resumen: string;
  cursos: CursoEvaluado[];
  patrones: { clave: string; texto: string }[];
  acciones: string[];
  comunicado: string | null;
  periodo_nombre: string;
}

export type EstadoAlerta = "nueva" | "en_seguimiento" | "cerrada";
export type TipoSeguimiento = "entrevista_estudiante" | "comunicacion_apoderado" | "derivacion_psicologia" | "reforzamiento" | "reunion_coordinacion" | "otro";

export interface Seguimiento {
  id: number;
  fecha: string;
  tipo: TipoSeguimiento;
  detalle: string;
  proxima_revision: string | null;
  usuario: string;
  usuario_rol: Rol | null;
}

export interface Alerta {
  id: number;
  codigo: string;
  nombre: string | null;
  grado: string;
  periodo: string;
  periodo_nombre: string;
  nivel: Nivel;
  motivo: string;
  creada: string;
  estado: EstadoAlerta;
  dias_abierta: number;
  ya_no_en_riesgo_alto: boolean;
  nivel_actual: Nivel | null;
  n_seguimientos: number;
  ultimo_seguimiento: { fecha: string; tipo: TipoSeguimiento } | null;
  proxima_revision: string | null;
  cerrada_en: string | null;
  cerrada_por: string | null;
  cierre_motivo: string | null;
  seguimientos?: Seguimiento[];
}

export interface ResumenAlertas {
  nueva: number;
  en_seguimiento: number;
  cerrada: number;
  abiertas: number;
  total: number;
  ya_no_en_riesgo_alto?: number;
}

export interface AvisoCorreo {
  id: number;
  alerta_id: number | null;
  para: string;
  asunto: string;
  cuerpo: string;
  creado: string;
  modo: "prueba" | "real";
  enviado: boolean;
  error: string | null;
}

export interface Ficha extends Estudiante {
  alertas: Alerta[];
  matriculas: { anio: number; nivel_educativo: string; grado: string }[];
  informe: Informe;
  historial: { periodo: string; periodo_nombre: string; curso: string; nota: number; examen: number | null; trabajos: number | null; nivel: Nivel; probabilidad: number }[];
  perfil: { clave: string; etiqueta: string; grupo: string; valor: string | number; texto: string }[];
}

export interface Aula {
  grado: string;
  nivel_educativo: string;
  estudiantes: number;
  alto: number;
  medio: number;
  bajo: number;
  promedio: number;
}

export interface Campo {
  clave: string;
  etiqueta: string;
  grupo: "historial" | "familia" | "habitos";
  valor: string | number;
  opciones?: { valor: string | number; texto: string }[];
  minimo?: number;
  maximo?: number;
}

export interface ResultadoEvaluacion {
  probabilidad: number;
  nivel: Nivel;
  mensaje: string;
  umbrales: { medio: number; alto: number };
  modelo: string;
}

interface Medidas {
  matriz: { verdaderos_negativos: number; falsos_positivos: number; falsos_negativos: number; verdaderos_positivos: number };
  exactitud: number;
}

export interface Modelo {
  disponible: boolean;
  mensaje?: string;
  fecha_entrenamiento: string;
  version: string;
  nombre: string;
  base: { nombre: string; autores: string; origen: string; enlace: string; descripcion: string; registros: number; estudiantes: number; con_mal_resultado: number };
  que_predice: string;
  variables: string[];
  no_consideradas: string[];
  red: { arquitectura: string; capas_ocultas: number[]; entradas: number; activacion: string; optimizador: string; escalado: string; epocas: number; perdida_final: number; curva_de_perdida: number[] };
  particion: { entrenamiento: number; prueba: number; metodo: string };
  validacion_cruzada: Record<string, { media: number; desviacion: number }>;
  entrenamiento: Medidas;
  prueba: Medidas & { auc_roc: number; le_va_mal: { precision: number; recall: number; f1: number }; le_va_bien: { precision: number; recall: number; f1: number } };
  exactitud_sin_modelo: number;
  niveles: { alto_desde: number; medio_desde: number; equivalencia: string; curva: { nota: number; probabilidad: number }[] };
  cortes_colegio?: CortesColegio | null;
  aplicacion_colegio: null | {
    fecha: string;
    como: string;
    criterio?: string;
    casos: number;
    estudiantes: number;
    les_fue_mal: number;
    proporcion: number;
    auc_roc: number | null;
    niveles: Record<"alto" | "medio" | "bajo", { casos: number; les_fue_mal: number }>;
    alerta_solo_alto: Medidas & { detecta: number; aciertos: number };
    alerta_medio_y_alto: Medidas & { detecta: number; aciertos: number };
    exactitud_sin_modelo: number;
  };
}

export interface Calidad {
  disponible: boolean;
  fecha?: string;
  ejecuciones?: number;
  criticas?: number;
  avisos?: number;
  reglas?: { regla: string; severidad: string; cantidad: number; detalle: string; tipo: "critica" | "aviso" }[];
}

export interface Carga {
  id: number;
  fecha: string;
  archivo: string;
  tipo_datos: "practica" | "reales";
  filas_origen: number;
  notas_leidas: number;
  notas_cargadas: number;
  notas_repetidas: number;
  notas_rechazadas: number;
}

export interface ResumenMes {
  estudiantes: number;
  alto: number;
  medio: number;
  bajo: number;
  promedio: number | null;
}

export interface Periodo extends ResumenMes {
  periodo: string;
  periodo_nombre: string;
  orden: number;
  anterior?: string;
  aulas: (ResumenMes & { grado: string })[];
}

export interface Clasificaciones {
  frecuencia_dias: number;
  ultima: string | null;
  proxima: string | null;
  historial: { id: number; fecha: string; motivo: string; version: string; estudiantes: number; bajo: number; medio: number; alto: number }[];
}

export interface MedidaAlerta {
  alertas: number;
  detecta: number;
  aciertos: number;
  verdaderos_positivos: number;
  casos_con_dificultad: number;
}

export interface CortesColegio {
  fecha: string;
  umbrales: { medio: number; alto: number };
  umbrales_anteriores: { medio: number; alto: number };
  como: string;
  reglas: { medio: string; alto: string; regla_simple: string };
  prueba: { casos: number; casos_con_dificultad: number; auc_modelo: number; auc_regla_simple: number; modelo_medio_y_alto: MedidaAlerta; modelo_solo_alto: MedidaAlerta | null; regla_simple: MedidaAlerta; cortes_anteriores_medio_y_alto: MedidaAlerta };
}

export interface Ejecucion {
  fecha: string;
  criticas: number;
  avisos: number;
  correctas: number;
}

// ───────── Sesión: el token vive en sessionStorage (se borra al cerrar la pestaña) ─────────
const CLAVE_TOKEN = "sia-t-token";
export const EVENTO_SESION_VENCIDA = "sia-t:sesion-vencida";

export const leerToken = (): string | null => {
  try {
    return sessionStorage.getItem(CLAVE_TOKEN);
  } catch {
    return null;
  }
};
const guardarToken = (token: string) => {
  try {
    sessionStorage.setItem(CLAVE_TOKEN, token);
  } catch {
    /* sin almacenamiento: la sesión dura hasta recargar */
  }
};
export const borrarToken = () => {
  try {
    sessionStorage.removeItem(CLAVE_TOKEN);
  } catch {
    /* nada que borrar */
  }
};

/** Error de la API con su código HTTP (401, 403, 429…). */
export class ErrorApi extends Error {
  estado: number;
  constructor(mensaje: string, estado: number) {
    super(mensaje);
    this.estado = estado;
  }
}

async function enviar(ruta: string, opciones?: RequestInit): Promise<Response> {
  const cabeceras = new Headers(opciones?.headers);
  const token = leerToken();
  if (token) cabeceras.set("Authorization", `Bearer ${token}`);
  const r = await fetch(`${API_URL}${ruta}`, { ...opciones, headers: cabeceras });
  if (!r.ok) {
    let detalle = `Error ${r.status}`;
    try {
      detalle = (await r.json()).detail ?? detalle;
    } catch {
      /* la respuesta no era JSON */
    }
    // Un 401 fuera del ingreso significa que la sesión venció: se limpia y la página vuelve al ingreso.
    if (r.status === 401 && ruta !== "/api/auth/login") {
      borrarToken();
      window.dispatchEvent(new Event(EVENTO_SESION_VENCIDA));
    }
    throw new ErrorApi(detalle, r.status);
  }
  return r;
}

async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  return (await enviar(ruta, opciones)).json();
}

/** Descarga un archivo que la API protege con token: fetch + blob + enlace temporal. */
async function descargar(ruta: string, nombreAlterno: string): Promise<void> {
  const r = await enviar(ruta);
  const nombre = /filename="?([^";]+)"?/.exec(r.headers.get("Content-Disposition") ?? "")?.[1] ?? nombreAlterno;
  const url = URL.createObjectURL(await r.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = nombre;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

const json = (cuerpo: unknown): RequestInit => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });

export const api = {
  estadoPublico: () => pedir<EstadoPublico>("/api/estado"),
  ingresar: async (email: string, password: string): Promise<Usuario> => {
    const r = await pedir<{ token: string; usuario: Usuario }>("/api/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
    guardarToken(r.token);
    return r.usuario;
  },
  yo: () => pedir<Usuario>("/api/auth/yo"),
  salir: async () => {
    try {
      await pedir("/api/auth/salir", { method: "POST" });
    } catch {
      /* si falla, igual se descarta el token en este navegador */
    }
    borrarToken();
  },
  estado: () => pedir<Estado>("/api/estado/detalle"),
  estudiantes: () => pedir<Estudiante[]>("/api/estudiantes"),
  ficha: (codigo: string) => pedir<Ficha>(`/api/estudiantes/${encodeURIComponent(codigo)}`),
  aulas: () => pedir<Aula[]>("/api/aulas"),
  evaluarAula: (grado?: string) =>
    pedir<{ evaluados: number; niveles: { alto: number; medio: number; bajo: number }; milisegundos: number; fecha: string; estudiantes: Estudiante[] }>(
      `/api/aulas/evaluar${grado ? `?grado=${encodeURIComponent(grado)}` : ""}`,
      { method: "POST" },
    ),
  modelo: () => pedir<Modelo>("/api/modelo"),
  evolucion: () => pedir<Periodo[]>("/api/evolucion"),
  clasificaciones: () => pedir<Clasificaciones>("/api/clasificaciones"),
  calidad: () => pedir<Calidad>("/api/calidad"),
  cargas: () => pedir<Carga[]>("/api/cargas"),
  historialCalidad: () => pedir<Ejecucion[]>("/api/calidad/historial"),
  ejecutarValidacion: () => pedir<{ criticas: number; avisos: number; fecha: string }>("/api/calidad/ejecutar", { method: "POST" }),
  descargarNotas: () => descargar("/api/exportar-csv", "notas_sia_t.csv"),
  formulario: () => pedir<{ nota_aprobatoria: number; campos: Campo[] }>("/api/formulario"),
  evaluar: (cuerpo: { nota_actual: number; nota_anterior: number | null; perfil: Record<string, string | number> }) =>
    pedir<ResultadoEvaluacion>("/api/evaluar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) }),
  alertas: (estado?: string, grado?: string) => {
    const q = new URLSearchParams();
    if (estado) q.set("estado", estado);
    if (grado) q.set("grado", grado);
    return pedir<Alerta[]>(`/api/alertas${q.size ? `?${q}` : ""}`);
  },
  resumenAlertas: () => pedir<ResumenAlertas>("/api/alertas/resumen"),
  alerta: (id: number) => pedir<Alerta>(`/api/alertas/${id}`),
  registrarSeguimiento: (id: number, cuerpo: { tipo: TipoSeguimiento; detalle: string; proxima_revision?: string | null }) => pedir<Alerta>(`/api/alertas/${id}/seguimientos`, json(cuerpo)),
  cerrarAlerta: (id: number, motivo: string) => pedir<Alerta>(`/api/alertas/${id}/cerrar`, json({ motivo })),
  generarAlertas: () => pedir<{ candidatas: number; creadas: number; avisos: number }>("/api/alertas/generar", { method: "POST" }),
  avisosCorreo: () => pedir<{ modo_actual: "prueba" | "real"; avisos: AvisoCorreo[] }>("/api/avisos-correo"),
  descargarReporte: (codigo: string) => descargar(`/api/estudiantes/${encodeURIComponent(codigo)}/reporte.pdf`, `reporte_${codigo}.pdf`),
  descargarAula: (grado?: string) => descargar(`/api/aulas/exportar.csv${grado ? `?grado=${encodeURIComponent(grado)}` : ""}`, "riesgo_por_aula.csv"),
};
