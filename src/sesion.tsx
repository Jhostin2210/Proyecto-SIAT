// Sesión del usuario y permisos por rol. La API es quien aplica la matriz de acceso; aquí solo se
// decide qué se muestra, para no ofrecer botones que la API ya niega (docs/seguridad-y-roles.md).
import { createContext, useContext } from "react";
import type { Rol, Usuario } from "./api";

export const ROL_TEXTO: Record<Rol, string> = {
  docente: "Docente (tutor)",
  coordinacion: "Coordinación",
  psicologia: "Psicología",
  direccion: "Dirección",
  administrador: "Administrador de TI",
};

const PERMISOS = {
  fichas: ["docente", "coordinacion", "psicologia", "direccion"], // lista de estudiantes, ficha y su PDF
  evaluar: ["docente", "coordinacion", "psicologia"], // formulario «Evaluar estudiante»
  gestionarAula: ["docente", "coordinacion"], // reevaluar un aula y exportarla en CSV
  verDatos: ["coordinacion", "direccion", "administrador"], // cargas, calidad, historial, clasificaciones
  seguimiento: ["docente", "coordinacion", "psicologia"], // registrar seguimientos y cerrar alertas (el docente, solo las de sus aulas)
  verAvisos: ["coordinacion", "administrador"], // bandeja de avisos por correo
  generarAlertas: ["coordinacion", "administrador"], // forzar la generación de alertas
  administrar: ["administrador"], // ejecutar la validación y exportar las notas
} satisfies Record<string, Rol[]>;

export type Permiso = keyof typeof PERMISOS;

export const puede = (rol: Rol, permiso: Permiso): boolean => (PERMISOS[permiso] as readonly Rol[]).includes(rol);

interface Sesion {
  usuario: Usuario;
  salir: () => void;
}

export const ContextoSesion = createContext<Sesion | null>(null);

export function useSesion(): Sesion {
  const s = useContext(ContextoSesion);
  if (!s) throw new Error("useSesion solo se usa dentro de una sesión iniciada");
  return s;
}
