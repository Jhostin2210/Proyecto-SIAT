// Alertas y seguimiento (paquete 1.4.1): lista con filtros, detalle con línea de tiempo, registro de seguimientos,
// cierre con motivo y bandeja de avisos por correo. Las alertas nacen del nivel «Riesgo alto» y las cierra una persona.
import { useMemo, useState, type ReactNode } from "react";
import { ArrowLeft, BellRing, CheckCircle2, Clock, Mail, MailCheck, MailWarning, RefreshCw, UserRound } from "lucide-react";
import { api, type Alerta, type AvisoCorreo, type EstadoAlerta, type TipoSeguimiento } from "../api";
import { puede, useSesion } from "../sesion";
import { AccesoDenegado, Aviso, Boton, Cargando, Encabezado, ErrorDeCarga, ir, Tarjeta, TituloTarjeta, useDatos } from "../ui";

export const TIPOS: Record<TipoSeguimiento, string> = {
  entrevista_estudiante: "Entrevista con el estudiante",
  comunicacion_apoderado: "Comunicación con el apoderado",
  derivacion_psicologia: "Derivación a psicología",
  reforzamiento: "Reforzamiento académico",
  reunion_coordinacion: "Reunión con coordinación",
  otro: "Otro",
};

const ESTADOS: Record<EstadoAlerta, { texto: string; clases: string; punto: string }> = {
  nueva: { texto: "Nueva", clases: "border-sky-200 bg-sky-50 text-sky-700", punto: "bg-sky-500" },
  en_seguimiento: { texto: "En seguimiento", clases: "border-amber-200 bg-amber-50 text-amber-700", punto: "bg-amber-500" },
  cerrada: { texto: "Cerrada", clases: "border-emerald-200 bg-emerald-50 text-emerald-700", punto: "bg-emerald-500" },
};
const ORDEN_ESTADOS: EstadoAlerta[] = ["nueva", "en_seguimiento", "cerrada"];

const dos = (n: number) => String(n).padStart(2, "0");
/** «2026-11-28T10:30:00» → «28/11/2026 10:30»; una fecha sin hora → «28/11/2026». */
export const fecha = (iso: string | null | undefined) => {
  if (!iso) return "—";
  const [d, h] = iso.split("T");
  const [a, m, di] = d.split("-");
  return `${di}/${m}/${a}${h ? ` ${h.slice(0, 5)}` : ""}`;
};
const hoy = () => {
  const n = new Date();
  return `${n.getFullYear()}-${dos(n.getMonth() + 1)}-${dos(n.getDate())}`;
};
const dias = (n: number) => (n === 0 ? "hoy" : `${n} día${n === 1 ? "" : "s"}`);

export function InsigniaEstado({ estado }: { estado: EstadoAlerta }) {
  const e = ESTADOS[estado];
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-semibold ${e.clases}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${e.punto}`} />
      {e.texto}
    </span>
  );
}

export function AvisoYaNoEnRiesgo() {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-orange-200 bg-orange-50 px-2.5 py-0.5 text-xs font-semibold text-orange-700" title="El estudiante ya no está en riesgo alto, pero la alerta sigue abierta hasta que una persona la cierre con un motivo.">
      <Clock className="h-3 w-3" /> Ya no está en riesgo alto
    </span>
  );
}

/** Línea de tiempo de los seguimientos de una alerta (la misma en la página de Alertas y en la Ficha). */
export function LineaDeTiempo({ alerta }: { alerta: Alerta }) {
  const lista = alerta.seguimientos ?? [];
  if (lista.length === 0) return <p className="text-[13px] text-slate-500">Todavía no hay seguimientos registrados.</p>;
  return (
    <ol className="relative ml-2 space-y-4 border-l border-slate-200 pl-5">
      {lista.map((s) => (
        <li key={s.id} className="relative">
          <span className="absolute -left-[26px] top-1.5 h-2.5 w-2.5 rounded-full border-2 border-white bg-pf-enlace" />
          <p className="text-sm font-semibold text-slate-900">{TIPOS[s.tipo]}</p>
          <p className="text-xs text-slate-500">
            {fecha(s.fecha)} · {s.usuario}
          </p>
          <p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-slate-700">{s.detalle}</p>
          {s.proxima_revision && <p className="mt-1 text-xs text-slate-500">Próxima revisión: {fecha(s.proxima_revision)}</p>}
        </li>
      ))}
      {alerta.estado === "cerrada" && (
        <li className="relative">
          <span className="absolute -left-[26px] top-1.5 h-2.5 w-2.5 rounded-full border-2 border-white bg-emerald-500" />
          <p className="text-sm font-semibold text-slate-900">Alerta cerrada</p>
          <p className="text-xs text-slate-500">
            {fecha(alerta.cerrada_en)} · {alerta.cerrada_por ?? "Usuario eliminado"}
          </p>
          <p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-slate-700">{alerta.cierre_motivo}</p>
        </li>
      )}
    </ol>
  );
}

const campo = "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-pf-enlace focus:ring-2 focus:ring-pf-suave";

function FormularioSeguimiento({ alerta, alGuardar }: { alerta: Alerta; alGuardar: (a: Alerta) => void }) {
  const [tipo, setTipo] = useState<TipoSeguimiento>("entrevista_estudiante");
  const [detalle, setDetalle] = useState("");
  const [proxima, setProxima] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const guardar = async (e: React.FormEvent) => {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      alGuardar(await api.registrarSeguimiento(alerta.id, { tipo, detalle: detalle.trim(), proxima_revision: proxima || null }));
      setDetalle("");
      setProxima("");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setEnviando(false);
    }
  };
  return (
    <form onSubmit={guardar} className="space-y-3">
      <div className="grid gap-3">
        <label className="block text-[13px] font-medium text-slate-700">
          Qué se hizo
          <select value={tipo} onChange={(e) => setTipo(e.target.value as TipoSeguimiento)} className={`${campo} mt-1.5`}>
            {Object.entries(TIPOS).map(([k, t]) => (
              <option key={k} value={k}>
                {t}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-[13px] font-medium text-slate-700">
          Próxima revisión (opcional)
          <input type="date" value={proxima} min={hoy()} onChange={(e) => setProxima(e.target.value)} className={`${campo} mt-1.5`} />
        </label>
      </div>
      <label className="block text-[13px] font-medium text-slate-700">
        Detalle
        <textarea value={detalle} onChange={(e) => setDetalle(e.target.value)} maxLength={1000} rows={3} placeholder="Qué se conversó o acordó. No escriba datos de salud ni de la familia." className={`${campo} mt-1.5 resize-y`} />
        <span className="mt-1 block text-right text-[11px] font-normal text-slate-400">{detalle.length} / 1000</span>
      </label>
      {error && <Aviso tono="error">{error}</Aviso>}
      <Boton tipo="submit" deshabilitado={enviando || !detalle.trim()}>
        Registrar seguimiento
      </Boton>
    </form>
  );
}

function Cierre({ alerta, alCerrar }: { alerta: Alerta; alCerrar: (a: Alerta) => void }) {
  const [abierto, setAbierto] = useState(false);
  const [motivo, setMotivo] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const cerrar = async (e: React.FormEvent) => {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      alCerrar(await api.cerrarAlerta(alerta.id, motivo.trim()));
    } catch (err) {
      setError((err as Error).message);
      setEnviando(false);
    }
  };
  if (!abierto)
    return (
      <Boton variante="secundario" onClick={() => setAbierto(true)}>
        <CheckCircle2 className="h-4 w-4" /> Cerrar la alerta
      </Boton>
    );
  return (
    <form onSubmit={cerrar} className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
      <label className="block text-[13px] font-medium text-slate-700">
        Motivo del cierre (obligatorio)
        <textarea value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={500} rows={2} placeholder="Ej.: El estudiante recuperó sus notas y el apoderado ya está al tanto." className={`${campo} mt-1.5 resize-y`} />
      </label>
      {error && <Aviso tono="error">{error}</Aviso>}
      <div className="flex flex-wrap gap-2">
        <Boton tipo="submit" variante="verde" deshabilitado={enviando || motivo.trim().length < 3}>
          Confirmar cierre
        </Boton>
        <Boton variante="secundario" onClick={() => setAbierto(false)}>
          Cancelar
        </Boton>
      </div>
    </form>
  );
}

function Detalle({ id }: { id: number }) {
  const { usuario } = useSesion();
  const { datos, cargando, error, codigo, recargar } = useDatos(() => api.alerta(id), [id]);
  const [actual, setActual] = useState<Alerta | null>(null);
  const a = actual?.id === id ? actual : datos;
  if (cargando && !a) return <Cargando texto="Cargando la alerta…" />;
  if (error || !a) return <ErrorDeCarga mensaje={error ?? "Sin respuesta"} codigo={codigo} reintentar={recargar} />;
  const abierta = a.estado !== "cerrada";
  const puedeActuar = puede(usuario.rol, "seguimiento") && abierta;
  return (
    <>
      <button onClick={() => ir("/alertas")} className="mb-3 inline-flex items-center gap-1.5 text-[13px] font-medium text-slate-500 hover:text-slate-900">
        <ArrowLeft className="h-4 w-4" /> Alertas
      </button>
      <Tarjeta className="overflow-hidden">
        <div className="h-1 bg-red-500" />
        <div className="flex flex-wrap items-start justify-between gap-4 p-6">
          <div className="min-w-0">
            <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{a.nombre ?? a.codigo}</h1>
            <p className="mt-1 text-sm text-slate-500">
              {a.grado} · Código {a.codigo} · {a.periodo_nombre}
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <InsigniaEstado estado={a.estado} />
              {a.ya_no_en_riesgo_alto && <AvisoYaNoEnRiesgo />}
              <span className="text-[13px] text-slate-500">
                {abierta ? `Abierta hace ${dias(a.dias_abierta)}` : `Estuvo abierta ${dias(a.dias_abierta)}`} · creada el {fecha(a.creada)}
              </span>
            </div>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-700">{a.motivo}</p>
            {a.proxima_revision && abierta && (
              <p className={`mt-2 text-[13px] ${a.proxima_revision < hoy() ? "font-semibold text-red-700" : "text-slate-500"}`}>
                Próxima revisión: {fecha(a.proxima_revision)}
                {a.proxima_revision < hoy() ? " (vencida)" : ""}
              </p>
            )}
          </div>
          <Boton variante="secundario" onClick={() => ir(`/estudiantes/${a.codigo}`)}>
            <UserRound className="h-4 w-4" /> Ver ficha
          </Boton>
        </div>
        {a.ya_no_en_riesgo_alto && abierta && (
          <div className="border-t border-orange-200 bg-orange-50 px-6 py-3 text-[13px] leading-5 text-orange-800">
            En la última clasificación {a.nivel_actual ? `el estudiante quedó en ${a.nivel_actual.toLowerCase()}` : "el estudiante ya no figura entre los clasificados"}. La alerta no se cierra sola: ciérrela con un motivo cuando el caso esté resuelto.
          </div>
        )}
      </Tarjeta>

      <div className="mt-5 grid gap-5 lg:grid-cols-5">
        <Tarjeta className="lg:col-span-3">
          <TituloTarjeta titulo="Línea de tiempo" detalle={`${a.n_seguimientos} seguimiento${a.n_seguimientos === 1 ? "" : "s"} registrado${a.n_seguimientos === 1 ? "" : "s"}`} />
          <div className="px-6 pb-6 pt-4">
            <LineaDeTiempo alerta={a} />
          </div>
        </Tarjeta>
        <div className="space-y-5 lg:col-span-2">
          {puedeActuar ? (
            <>
              <Tarjeta>
                <TituloTarjeta titulo="Registrar seguimiento" detalle="Deje constancia de lo que se hizo por el estudiante." />
                <div className="px-6 pb-6 pt-4">
                  <FormularioSeguimiento alerta={a} alGuardar={setActual} />
                </div>
              </Tarjeta>
              <Tarjeta>
                <TituloTarjeta titulo="Cerrar la alerta" detalle="Solo cuando el caso esté atendido. Queda el motivo en la línea de tiempo." />
                <div className="px-6 pb-6 pt-4">
                  <Cierre alerta={a} alCerrar={setActual} />
                </div>
              </Tarjeta>
            </>
          ) : (
            <Aviso>{abierta ? "Su rol puede consultar esta alerta, pero no registrar seguimientos." : "Esta alerta está cerrada."}</Aviso>
          )}
        </div>
      </div>
    </>
  );
}

function Conteo({ titulo, valor, estado, activo, alClick }: { titulo: string; valor: number; estado?: EstadoAlerta; activo?: boolean; alClick?: () => void }) {
  const cuerpo = (
    <>
      <p className="flex items-center gap-2 text-[13px] font-medium text-slate-500">
        {estado && <span className={`h-2 w-2 rounded-full ${ESTADOS[estado].punto}`} />}
        {titulo}
      </p>
      <p className="mt-2 text-3xl font-semibold tabular-nums tracking-tight text-slate-900">{valor}</p>
    </>
  );
  return alClick ? (
    <button onClick={alClick} aria-pressed={activo} className={`rounded-2xl border bg-white p-5 text-left shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition hover:border-pf-enlace ${activo ? "border-pf-enlace ring-2 ring-pf-suave" : "border-slate-200"}`}>
      {cuerpo}
    </button>
  ) : (
    <Tarjeta className="p-5">{cuerpo}</Tarjeta>
  );
}

function Pestanas({ activa }: { activa: "alertas" | "avisos" }) {
  const { usuario } = useSesion();
  const pestanas = [{ clave: "alertas", texto: "Alertas", icono: BellRing, ruta: "/alertas" }, ...(puede(usuario.rol, "verAvisos") ? [{ clave: "avisos", texto: "Avisos por correo", icono: Mail, ruta: "/alertas/avisos" }] : [])];
  if (pestanas.length < 2) return null;
  return (
    <div className="mb-5 flex gap-1 border-b border-slate-200" role="tablist">
      {pestanas.map(({ clave, texto, icono: Icono, ruta }) => (
        <button key={clave} role="tab" aria-selected={activa === clave} onClick={() => ir(ruta)} className={`-mb-px inline-flex items-center gap-2 border-b-2 px-4 py-2.5 text-sm font-semibold transition ${activa === clave ? "border-pf-enlace text-pf-enlace" : "border-transparent text-slate-500 hover:text-slate-800"}`}>
          <Icono className="h-4 w-4" /> {texto}
        </button>
      ))}
    </div>
  );
}

function FilaAlerta({ a }: { a: Alerta }) {
  return (
    <li>
      <button onClick={() => ir(`/alertas/${a.id}`)} className="grid w-full gap-x-4 gap-y-1.5 px-6 py-4 text-left transition hover:bg-slate-50 md:grid-cols-[minmax(0,1.1fr)_minmax(0,1.6fr)_auto]">
        <span className="min-w-0">
          <span className="block truncate text-sm font-semibold text-slate-900">{a.nombre ?? a.codigo}</span>
          <span className="block text-xs text-slate-500">
            {a.codigo} · {a.grado} · {a.periodo_nombre}
          </span>
        </span>
        <span className="min-w-0">
          <span className="block text-[13px] leading-5 text-slate-700">{a.motivo}</span>
          <span className="mt-0.5 block text-xs text-slate-500">
            {a.ultimo_seguimiento ? `Último seguimiento: ${TIPOS[a.ultimo_seguimiento.tipo]}, ${fecha(a.ultimo_seguimiento.fecha)}` : a.estado === "cerrada" ? `Cerrada el ${fecha(a.cerrada_en)}` : "Sin seguimientos todavía"}
          </span>
        </span>
        <span className="flex flex-wrap items-start gap-2 md:flex-col md:items-end">
          <InsigniaEstado estado={a.estado} />
          <span className="text-xs tabular-nums text-slate-500">{a.estado === "cerrada" ? `Duró ${dias(a.dias_abierta)}` : `Abierta hace ${dias(a.dias_abierta)}`}</span>
          {a.ya_no_en_riesgo_alto && <AvisoYaNoEnRiesgo />}
        </span>
      </button>
    </li>
  );
}

function Lista() {
  const { usuario } = useSesion();
  const verLista = puede(usuario.rol, "fichas");
  const resumen = useDatos(api.resumenAlertas);
  const alertas = useDatos(verLista ? () => api.alertas() : async () => [] as Alerta[]);
  const [estado, setEstado] = useState<EstadoAlerta | "">("");
  const [grado, setGrado] = useState("");
  const [generando, setGenerando] = useState<string | null>(null);

  const lista = alertas.datos ?? [];
  const grados = useMemo(() => [...new Set(lista.map((a) => a.grado))].sort(), [lista]);
  const filtrada = useMemo(() => lista.filter((a) => (!estado || a.estado === estado) && (!grado || a.grado === grado)), [lista, estado, grado]);

  if (resumen.cargando || alertas.cargando) return <Cargando texto="Cargando las alertas…" />;
  if (resumen.error || alertas.error || !resumen.datos) return <ErrorDeCarga mensaje={resumen.error ?? alertas.error ?? "Sin respuesta"} codigo={resumen.codigo ?? alertas.codigo} reintentar={() => (resumen.recargar(), alertas.recargar())} />;
  const r = resumen.datos;

  const generar = async () => {
    setGenerando("…");
    try {
      const g = await api.generarAlertas();
      setGenerando(g.creadas === 0 ? "No había alertas nuevas que crear." : `Se crearon ${g.creadas} alerta${g.creadas === 1 ? "" : "s"} y ${g.avisos} aviso${g.avisos === 1 ? "" : "s"}.`);
      resumen.recargar();
      alertas.recargar();
    } catch (e) {
      setGenerando((e as Error).message);
    }
  };

  return (
    <>
      <Encabezado
        titulo="Alertas"
        detalle="Un estudiante que queda en riesgo alto genera una alerta. Queda abierta hasta que una persona la cierre con un motivo."
        acciones={
          puede(usuario.rol, "generarAlertas") && (
            <Boton variante="secundario" onClick={generar} deshabilitado={generando === "…"} titulo="Crea las alertas que falten a partir de la clasificación actual. Es seguro repetirlo.">
              <RefreshCw className={`h-4 w-4 ${generando === "…" ? "animate-spin" : ""}`} /> Generar alertas ahora
            </Boton>
          )
        }
      />
      <Pestanas activa="alertas" />
      {generando && generando !== "…" && (
        <div className="mb-4">
          <Aviso>{generando}</Aviso>
        </div>
      )}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {ORDEN_ESTADOS.map((e) => (
          <Conteo key={e} titulo={ESTADOS[e].texto + (e === "nueva" ? "s" : e === "cerrada" ? "s" : "")} valor={r[e]} estado={e} activo={estado === e} alClick={verLista ? () => setEstado(estado === e ? "" : e) : undefined} />
        ))}
        <Conteo titulo="Abiertas en total" valor={r.abiertas} />
      </div>

      {!verLista ? (
        <div className="mt-5">
          <Aviso>Su rol ve solo los conteos. La lista de alertas, con nombres de estudiantes, es para docentes, coordinación, psicología y dirección.</Aviso>
        </div>
      ) : (
        <Tarjeta className="mt-5">
          <div className="flex flex-wrap items-center gap-3 border-b border-slate-100 px-6 py-4">
            <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Filtrar por estado">
              <button onClick={() => setEstado("")} className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${estado === "" ? "bg-pf-boton text-white" : "text-slate-600 hover:bg-slate-100"}`}>
                Todas
              </button>
              {ORDEN_ESTADOS.map((e) => (
                <button key={e} onClick={() => setEstado(estado === e ? "" : e)} className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold transition ${estado === e ? ESTADOS[e].clases : "border-transparent text-slate-600 hover:bg-slate-100"}`}>
                  <span className={`h-1.5 w-1.5 rounded-full ${ESTADOS[e].punto}`} />
                  {ESTADOS[e].texto}
                </button>
              ))}
            </div>
            <select value={grado} onChange={(e) => setGrado(e.target.value)} aria-label="Filtrar por aula" className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 outline-none focus:border-pf-enlace focus:ring-2 focus:ring-pf-suave">
              <option value="">Todas las aulas</option>
              {grados.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>
            <span className="ml-auto text-[13px] text-slate-500">
              {filtrada.length} de {lista.length}
              {r.ya_no_en_riesgo_alto ? ` · ${r.ya_no_en_riesgo_alto} ya no en riesgo alto` : ""}
            </span>
          </div>
          {filtrada.length === 0 ? (
            <p className="px-6 py-10 text-center text-sm text-slate-500">{lista.length === 0 ? "Todavía no hay alertas: ningún estudiante ha quedado en riesgo alto." : "Ninguna alerta coincide con los filtros."}</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {filtrada.map((a) => (
                <FilaAlerta key={a.id} a={a} />
              ))}
            </ul>
          )}
        </Tarjeta>
      )}
    </>
  );
}

function EstadoAviso({ a }: { a: AvisoCorreo }) {
  if (a.error)
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-red-700">
        <MailWarning className="h-3.5 w-3.5" /> Falló el envío
      </span>
    );
  return a.enviado ? (
    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
      <MailCheck className="h-3.5 w-3.5" /> Enviado
    </span>
  ) : (
    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500">
      <Mail className="h-3.5 w-3.5" /> Solo guardado
    </span>
  );
}

function Avisos() {
  const { datos, cargando, error, codigo, recargar } = useDatos(api.avisosCorreo);
  if (cargando) return <Cargando texto="Cargando la bandeja…" />;
  if (error || !datos) return <ErrorDeCarga mensaje={error ?? "Sin respuesta"} codigo={codigo} reintentar={recargar} />;
  const insignia: ReactNode =
    datos.modo_actual === "prueba" ? (
      <span className="inline-flex items-center rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-700">Modo prueba</span>
    ) : (
      <span className="inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">Envío real</span>
    );
  return (
    <>
      <Encabezado titulo="Alertas" detalle="Bandeja de salida: un aviso por tutor con la cantidad de alertas nuevas, el aula y los códigos. Sin nombres ni datos de la familia." acciones={insignia} />
      <Pestanas activa="avisos" />
      {datos.modo_actual === "prueba" && (
        <div className="mb-4">
          <Aviso>En modo prueba los avisos solo se guardan aquí y no salen por correo. El envío real a los correos del colegio depende de la aprobación de la Dirección (solicitud SC-09, riesgo RI-09).</Aviso>
        </div>
      )}
      <Tarjeta>
        {datos.avisos.length === 0 ? (
          <p className="px-6 py-10 text-center text-sm text-slate-500">Todavía no se ha generado ningún aviso.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {datos.avisos.map((a) => (
              <li key={a.id} className="px-6 py-4">
                <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-1">
                  <p className="min-w-0 text-sm font-semibold text-slate-900">{a.asunto}</p>
                  <EstadoAviso a={a} />
                </div>
                <p className="mt-0.5 text-xs text-slate-500">
                  Para {a.para} · {fecha(a.creado)} · {a.modo === "prueba" ? "modo prueba" : "envío real"}
                </p>
                <p className="mt-2 whitespace-pre-wrap break-words rounded-xl bg-slate-50 px-3 py-2 text-[13px] leading-5 text-slate-600">{a.cuerpo}</p>
                {a.error && <p className="mt-2 text-[13px] text-red-700">Error: {a.error}</p>}
              </li>
            ))}
          </ul>
        )}
      </Tarjeta>
    </>
  );
}

export default function Alertas({ ruta }: { ruta?: string }) {
  const { usuario } = useSesion();
  if (ruta === "avisos") return puede(usuario.rol, "verAvisos") ? <Avisos /> : <AccesoDenegado />;
  if (ruta && /^\d+$/.test(ruta)) return puede(usuario.rol, "fichas") ? <Detalle id={Number(ruta)} /> : <AccesoDenegado mensaje="Su rol ve solo los conteos de alertas, no el detalle de cada caso." />;
  return <Lista />;
}
