// SIA-T: estructura de la página (ingreso, menú según el rol, rótulo de datos y vistas).
import { useEffect, useState } from "react";
import { BellRing, BrainCircuit, ClipboardPen, Database, LayoutDashboard, LogOut, Menu, School, Users, X } from "lucide-react";
import { api, borrarToken, EVENTO_SESION_VENCIDA, leerToken, type Estado, type Usuario } from "./api";
import { ContextoSesion, puede, ROL_TEXTO, useSesion, type Permiso } from "./sesion";
import { AccesoDenegado, BotonTema, Cargando, ir, Logo, useDatos } from "./ui";
import Inicio from "./vistas/Inicio";
import Alertas from "./vistas/Alertas";
import Aulas from "./vistas/Aulas";
import Estudiantes from "./vistas/Estudiantes";
import Ficha from "./vistas/Ficha";
import Evaluar from "./vistas/Evaluar";
import Modelo from "./vistas/Modelo";
import Datos from "./vistas/Datos";
import Ingreso from "./vistas/Ingreso";

function useRuta(): string[] {
  const leer = () => window.location.hash.replace(/^#\/?/, "").split("/").filter(Boolean).map(decodeURIComponent);
  const [ruta, setRuta] = useState<string[]>(leer);
  useEffect(() => {
    const alCambiar = () => setRuta(leer());
    window.addEventListener("hashchange", alCambiar);
    return () => window.removeEventListener("hashchange", alCambiar);
  }, []);
  return ruta;
}

// «permiso» es lo que hace falta para ver la sección; sin él, el menú no la muestra (la API igual la niega).
const MENU: { clave: string; texto: string; icono: typeof School; permiso?: Permiso }[] = [
  { clave: "inicio", texto: "Inicio", icono: LayoutDashboard },
  { clave: "aulas", texto: "Aulas", icono: School },
  { clave: "estudiantes", texto: "Estudiantes", icono: Users, permiso: "fichas" },
  { clave: "alertas", texto: "Alertas", icono: BellRing },
  { clave: "evaluar", texto: "Evaluar estudiante", icono: ClipboardPen, permiso: "evaluar" },
  { clave: "modelo", texto: "Modelo", icono: BrainCircuit },
  { clave: "datos", texto: "Datos", icono: Database, permiso: "verDatos" },
];

function Rotulo({ estado }: { estado: Estado | null }) {
  if (!estado || estado.base_de_datos.conectada) return null;
  return <div className="border-b border-red-200 bg-red-50 px-6 py-2 text-[13px] text-red-800">No hay conexión con la base de datos.</div>;
}

function Panel() {
  const { usuario, salir } = useSesion();
  const ruta = useRuta();
  const seccion = ruta[0] ?? "inicio";
  const [menuAbierto, setMenuAbierto] = useState(false);
  const { datos: estado } = useDatos(api.estado);
  useEffect(() => setMenuAbierto(false), [ruta.join("/")]);

  const opciones = MENU.filter((m) => !m.permiso || puede(usuario.rol, m.permiso));

  const vista = () => {
    const permiso = MENU.find((m) => m.clave === seccion)?.permiso;
    if (permiso && !puede(usuario.rol, permiso)) return <AccesoDenegado />;
    if (seccion === "aulas") return ruta[1] && !puede(usuario.rol, "fichas") ? <AccesoDenegado mensaje="Su rol ve el resumen de las aulas, pero no la lista de estudiantes." /> : <Aulas grado={ruta[1]} />;
    if (seccion === "estudiantes") return ruta[1] ? <Ficha codigo={ruta[1]} /> : <Estudiantes />;
    if (seccion === "alertas") return <Alertas ruta={ruta[1]} />;
    if (seccion === "evaluar") return <Evaluar />;
    if (seccion === "modelo") return <Modelo />;
    if (seccion === "datos") return <Datos />;
    return <Inicio estado={estado} />;
  };

  const menu = (
    <nav className="flex flex-1 flex-col gap-1 px-3">
      {opciones.map(({ clave, texto, icono: Icono }) => {
        const activo = seccion === clave;
        return (
          <button
            key={clave}
            onClick={() => ir(`/${clave}`)}
            aria-current={activo ? "page" : undefined}
            className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition ${activo ? "bg-white/10 text-white shadow-[inset_3px_0_0_var(--color-pf-acento)]" : "text-slate-300 hover:bg-white/5 hover:text-white"}`}
          >
            <Icono className={`h-[18px] w-[18px] ${activo ? "text-pf-acento-claro" : "text-slate-400"}`} />
            {texto}
          </button>
        );
      })}
    </nav>
  );

  const marca = (
    <div className="flex items-center gap-3 px-5 py-5">
      <Logo />
      <div>
        <p className="text-sm font-semibold leading-4 text-white">SIA-T</p>
        <p className="text-[11px] leading-4 text-slate-400">Alerta temprana</p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 lg:flex">
      {/* Menú lateral en pantallas grandes */}
      <aside className="isla sticky top-0 hidden h-screen w-60 shrink-0 flex-col bg-pf-lateral lg:flex">
        <div className="h-1 bg-[linear-gradient(90deg,var(--color-pf-acento)_0_33%,#fff_33%_66%,var(--color-pf-acento)_66%)]" />
        {marca}
        {menu}
        <div className="border-t border-white/10 px-5 py-4 text-[11px] leading-4 text-slate-400">
          <p className="font-medium text-slate-300">I.E.P. Peruano Francés</p>
          <p>{estado?.periodo_actual ? `Periodo: ${estado.periodo_actual.nombre}` : "Sin periodo cargado"}</p>
          <div className="mt-3 -ml-2">
            <BotonTema conTexto />
          </div>
        </div>
      </aside>

      {/* Barra superior en pantallas pequeñas */}
      <header className="isla sticky top-0 z-30 flex items-center justify-between border-t-4 border-pf-acento bg-pf-lateral px-4 py-3 lg:hidden">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Logo chico /> SIA-T
        </div>
        <div className="flex items-center gap-1">
          <BotonTema />
          <button onClick={() => setMenuAbierto(!menuAbierto)} aria-label="Abrir el menú" className="rounded-lg p-1.5 text-slate-200 hover:bg-white/10">
            {menuAbierto ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </header>
      {menuAbierto && <div className="isla sticky top-[56px] z-20 bg-pf-lateral pb-3 lg:hidden">{menu}</div>}

      <div className="min-w-0 flex-1">
        <Rotulo estado={estado} />
        {/* Quién tiene la sesión abierta */}
        <div className="mx-auto flex max-w-6xl items-center justify-end gap-3 px-4 pt-4 text-[13px] sm:px-8">
          <p className="min-w-0 truncate text-right text-slate-600">
            <span className="font-semibold text-slate-900">{usuario.nombre}</span>
            <span className="text-slate-400"> · </span>
            {ROL_TEXTO[usuario.rol]}
            {usuario.rol === "docente" && usuario.grados.length > 0 && <span className="hidden text-slate-400 sm:inline"> · {usuario.grados.join(", ")}</span>}
          </p>
          <button onClick={salir} className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100">
            <LogOut className="h-3.5 w-3.5" /> Salir
          </button>
        </div>
        <main className="mx-auto max-w-6xl px-4 py-7 sm:px-8">{vista()}</main>
        {estado?.tipo_datos === "practica" && <footer className="mx-auto max-w-6xl px-4 pb-6 text-[11px] text-slate-400 sm:px-8">SIA-T · Datos de práctica</footer>}
      </div>
    </div>
  );
}

export default function App() {
  // undefined: se está comprobando el token guardado; null: no hay sesión.
  const [usuario, setUsuario] = useState<Usuario | null | undefined>(() => (leerToken() ? undefined : null));
  const [aviso, setAviso] = useState<string | null>(null);

  useEffect(() => {
    if (usuario !== undefined) return;
    api
      .yo()
      .then(setUsuario)
      .catch(() => setUsuario(null));
  }, [usuario]);

  useEffect(() => {
    const vencida = () => {
      setUsuario(null);
      setAviso("Su sesión terminó. Inicie sesión de nuevo.");
    };
    window.addEventListener(EVENTO_SESION_VENCIDA, vencida);
    return () => window.removeEventListener(EVENTO_SESION_VENCIDA, vencida);
  }, []);

  const salir = () => {
    api.salir().finally(() => {
      borrarToken();
      setAviso(null);
      setUsuario(null);
      window.location.hash = "";
    });
  };

  if (usuario === undefined) return <Cargando texto="Verificando la sesión…" />;
  if (usuario === null)
    return (
      <Ingreso
        aviso={aviso}
        alIngresar={(u) => {
          setAviso(null);
          setUsuario(u);
        }}
      />
    );
  return (
    <ContextoSesion.Provider value={{ usuario, salir }}>
      <Panel />
    </ContextoSesion.Provider>
  );
}
