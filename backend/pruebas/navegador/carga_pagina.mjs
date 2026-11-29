// Carga de la página en el navegador (criterio del paquete 1.4.2.2 y RNF-02: «el tablero carga en menos de 3 segundos»).
// Mide, con la sesión ya iniciada y sin caché, el tiempo desde que se pide la página hasta que Inicio muestra los
// indicadores («Estudiantes evaluados») y hasta que la red queda quieta. Usa la build de producción (vite preview).
//
// Uso:  node carga_pagina.mjs <urlPagina> <urlApi> <salida.json> [repeticiones]
//   PUP_DIR=<carpeta con node_modules/puppeteer-core>
import fs from "node:fs";
import { puppeteer, lanzar } from "./comun.mjs";

const [, , WEB = "http://localhost:4180/", API = "http://127.0.0.1:8765", SALIDA = "carga-pagina.json", N = "10"] = process.argv;
const REPETICIONES = Number(N);
const CUENTA = { email: "coordinacion@demo.sia-t", password: "demo-coordinacion-2026" };
const UMBRAL_MS = 3000;

const r = await fetch(API + "/api/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(CUENTA) });
if (!r.ok) throw new Error("No se pudo iniciar sesión: " + r.status);
const token = (await r.json()).token;

const percentil = (v, p) => [...v].sort((a, b) => a - b)[Math.min(v.length - 1, Math.max(0, Math.ceil((p / 100) * v.length) - 1))];
const resumen = (v) => ({ n: v.length, minimo_ms: Math.round(Math.min(...v)), media_ms: Math.round(v.reduce((a, b) => a + b, 0) / v.length), p95_ms: Math.round(percentil(v, 95)), maximo_ms: Math.round(Math.max(...v)) });

const CONDICIONES = [
  { nombre: "sin limitar (red local)", red: null },
  // Aproximación a una conexión de colegio modesta: 4 Mbit/s de bajada, 1 Mbit/s de subida y 60 ms de latencia.
  { nombre: "conexión limitada (4 Mbit/s, 60 ms)", red: { download: (4 * 1024 * 1024) / 8, upload: (1024 * 1024) / 8, latency: 60 } },
];

const resultados = [];
const navegador = await lanzar("chrome");
for (const [ancho, alto, disp] of [[1280, 900, "escritorio"], [390, 844, "móvil"]]) {
  for (const cond of CONDICIONES) {
    const tiempos = [], quietos = [];
    for (let i = 0; i < REPETICIONES; i++) {
      const ctx = await navegador.createBrowserContext(); // contexto nuevo: sin caché
      const p = await ctx.newPage();
      await p.setViewport({ width: ancho, height: alto });
      await p.evaluateOnNewDocument((t) => sessionStorage.setItem("sia-t-token", t), token);
      if (cond.red) await p.emulateNetworkConditions(cond.red);
      const inicio = Date.now();
      p.goto(WEB, { waitUntil: "networkidle0", timeout: 60000 }).then(() => quietos.push(Date.now() - inicio)).catch(() => {});
      await p.waitForFunction(() => document.body.innerText.includes("Estudiantes evaluados"), { timeout: 60000, polling: 25 });
      tiempos.push(Date.now() - inicio);
      await new Promise((ok) => setTimeout(ok, 1500)); // deja que termine el networkidle
      await ctx.close();
    }
    const fila = { dispositivo: disp, ancho, red: cond.nombre, inicio_muestra_datos: resumen(tiempos), hasta_red_quieta: quietos.length ? resumen(quietos) : null, cumple_3s: percentil(tiempos, 95) < UMBRAL_MS, muestras_ms: tiempos };
    resultados.push(fila);
    console.log(`${disp} / ${cond.nombre}: datos en pantalla p95 ${fila.inicio_muestra_datos.p95_ms} ms, media ${fila.inicio_muestra_datos.media_ms} ms`);
  }
}
await navegador.close();
fs.writeFileSync(SALIDA, JSON.stringify({ fecha: new Date().toISOString(), pagina: WEB, navegador: "Chrome (headless)", criterio: `Inicio muestra datos en menos de ${UMBRAL_MS} ms (p95)`, repeticiones: REPETICIONES, resultados }, null, 2));
console.log("Guardado en", SALIDA);
