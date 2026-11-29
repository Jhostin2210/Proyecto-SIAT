// Pantalla de ingreso. Si la base es de práctica, ofrece las cuentas de demostración (nunca con datos reales).
import { useState, type FormEvent } from "react";
import { Loader2, LogIn, ShieldCheck } from "lucide-react";
import { api, type CuentaDemo, type Usuario } from "../api";
import { ROL_TEXTO } from "../sesion";
import { Aviso, Boton, BotonTema, Logo, Tarjeta, useDatos } from "../ui";

const entrada = "mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm font-normal text-slate-900 outline-none focus:border-pf-enlace focus:ring-2 focus:ring-pf-suave";

export default function Ingreso({ alIngresar, aviso }: { alIngresar: (u: Usuario) => void; aviso?: string | null }) {
  const estado = useDatos(api.estadoPublico);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [ingresando, setIngresando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const entrar = async (correo: string, clave: string) => {
    setIngresando(true);
    setError(null);
    try {
      alIngresar(await api.ingresar(correo, clave));
    } catch (e) {
      setError((e as Error).message || "No se pudo conectar con el servidor.");
      setIngresando(false);
    }
  };
  const enviar = (ev: FormEvent) => {
    ev.preventDefault();
    if (email.trim() && password) entrar(email.trim(), password);
  };
  const demo: CuentaDemo[] = estado.datos?.demo ? estado.datos.cuentas_demo : [];

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800">
      <div className="h-1 bg-[linear-gradient(90deg,var(--color-pf-acento)_0_33%,#fff_33%_66%,var(--color-pf-acento)_66%)]" />
      <div className="flex justify-end px-4 pt-3">
        <BotonTema sobreClaro conTexto />
      </div>
      <main className="mx-auto flex max-w-md flex-col px-4 pb-10 pt-4 sm:pt-10">
        <div className="mb-6 flex flex-col items-center text-center">
          <Logo />
          <h1 className="mt-3 text-2xl font-semibold tracking-tight text-slate-900">SIA-T</h1>
          <p className="text-sm text-slate-500">Sistema de alerta temprana · I.E.P. Peruano Francés</p>
        </div>

        <Tarjeta className="p-6">
          <h2 className="text-[15px] font-semibold text-slate-900">Iniciar sesión</h2>
          <p className="mt-0.5 text-[13px] text-slate-500">Ingrese con la cuenta que le entregó el colegio.</p>
          {aviso && (
            <div className="mt-4">
              <Aviso>{aviso}</Aviso>
            </div>
          )}
          <form onSubmit={enviar} className="mt-4 space-y-4">
            <label className="block text-[13px] font-medium text-slate-700">
              Correo
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" autoFocus required className={entrada} />
            </label>
            <label className="block text-[13px] font-medium text-slate-700">
              Contraseña
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required className={entrada} />
            </label>
            {error && (
              <div role="alert">
                <Aviso tono="error">{error}</Aviso>
              </div>
            )}
            <Boton tipo="submit" deshabilitado={ingresando || !email.trim() || !password}>
              {ingresando ? <Loader2 className="h-4 w-4 animate-spin" /> : <LogIn className="h-4 w-4" />}
              {ingresando ? "Ingresando…" : "Ingresar"}
            </Boton>
          </form>
        </Tarjeta>

        {estado.cargando && !estado.datos && <p className="mt-4 text-center text-xs text-slate-400">Conectando con el servidor… si estaba en reposo, puede tardar cerca de un minuto.</p>}
        {estado.error && !estado.datos && <p className="mt-4 text-center text-xs text-red-700">No se pudo conectar con el servidor. Intente de nuevo en un momento.</p>}

        {demo.length > 0 && (
          <Tarjeta className="mt-5 p-6">
            <h2 className="flex items-center gap-2 text-[15px] font-semibold text-slate-900">
              <ShieldCheck className="h-4 w-4 text-pf-enlace" /> Cuentas de demostración
            </h2>
            <p className="mt-0.5 text-[13px] text-slate-500">Esta copia usa datos de práctica (ficticios). Entre con un rol para ver qué puede hacer.</p>
            <div className="mt-4 grid gap-2 sm:grid-cols-2">
              {demo.map((c) => (
                <Boton key={c.rol} variante="secundario" deshabilitado={ingresando} onClick={() => entrar(c.email, c.password)}>
                  Entrar como {ROL_TEXTO[c.rol]}
                </Boton>
              ))}
            </div>
          </Tarjeta>
        )}
      </main>
    </div>
  );
}
