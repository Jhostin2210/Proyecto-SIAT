// Utilidades compartidas por las pruebas de navegador (carga de la página y prueba de humo).
// Necesitan puppeteer-core, que no es dependencia del proyecto. Instálelo aparte, por ejemplo:
//   mkdir ..\pup ; cd ..\pup ; npm init -y ; npm i puppeteer-core
// y diga dónde está con PUP_DIR (carpeta que contiene node_modules). Ver docs/pruebas-integracion-y-rendimiento.md.
import { createRequire } from "node:module";
import path from "node:path";

const base = process.env.PUP_DIR ? path.join(process.env.PUP_DIR, "x.js") : import.meta.url;
export const puppeteer = createRequire(base)("puppeteer-core");

export const espera = (ms) => new Promise((r) => setTimeout(r, ms));

export const RUTAS_NAVEGADOR = {
  chrome: { browser: "chrome", executablePath: process.env.CHROME_PATH ?? "C:/Program Files/Google/Chrome/Application/chrome.exe" },
  edge: { browser: "chrome", executablePath: process.env.EDGE_PATH ?? "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" },
  firefox: { browser: "firefox", executablePath: process.env.FIREFOX_PATH },
};

export async function lanzar(nombre) {
  const r = RUTAS_NAVEGADOR[nombre];
  if (!r) throw new Error("navegador desconocido: " + nombre);
  const args = nombre === "firefox" ? [] : ["--no-sandbox"];
  return puppeteer.launch({ browser: r.browser, executablePath: r.executablePath, headless: true, args });
}
