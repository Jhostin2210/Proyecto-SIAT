// Prueba de humo de la página en un navegador (paquete 1.4.2.2, requisito RNF-06: Chrome, Firefox y Edge).
// Recorre: ingreso con cuenta demo, Inicio, Aulas, Estudiantes, Ficha, descarga del PDF, Alertas (registrar un
// seguimiento), modo oscuro y cierre de sesión, en escritorio (1280) y móvil (390). Captura cada paso y registra los
// errores de consola.
//
// Uso:  node prueba_humo.mjs <chrome|edge|firefox> <urlPagina> <urlApi> <carpetaCapturas> <salida.json>
//   PUP_DIR=<carpeta con node_modules/puppeteer-core>   FIREFOX_PATH=<firefox.exe>  (solo para Firefox)
// Solo usa cuentas de demostración y una API local con base de práctica.
import fs from "node:fs";
import path from "node:path";
import { lanzar, espera } from "./comun.mjs";

const [, , NAVEGADOR = "chrome", WEB = "http://localhost:4180/", API = "http://127.0.0.1:8765", CAPTURAS = "capturas", SALIDA = "humo.json"] = process.argv;
const VISTAS = [["escritorio", 1280, 900], ["movil", 390, 844]];
const PLAZO = 30000;

const r = await fetch(API + "/api/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: "coordinacion@demo.sia-t", password: "demo-coordinacion-2026" }) });
const lista = await (await fetch(API + "/api/estudiantes", { headers: { Authorization: `Bearer ${(await r.json()).token}` } })).json();
const CODIGO = lista[0].codigo;

fs.mkdirSync(CAPTURAS, { recursive: true });
const navegador = await lanzar(NAVEGADOR);
const version = await navegador.version();
const informe = { navegador: NAVEGADOR, version, fecha: new Date().toISOString(), vistas: {} };

for (const [vista, ancho, alto] of VISTAS) {
  const ctx = await navegador.createBrowserContext();
  const p = await ctx.newPage();
  await p.setViewport({ width: ancho, height: alto, deviceScaleFactor: 1 });
  const errores = [];
  p.on("pageerror", (e) => errores.push("pageerror: " + e.message));
  p.on("console", (m) => m.type() === "error" && errores.push("console.error: " + m.text()));
  p.on("requestfailed", (q) => errores.push("requestfailed: " + q.url() + " " + (q.failure()?.errorText ?? "")));
  let pdf = null;
  p.on("response", async (resp) => {
    if (resp.url().includes("/reporte.pdf")) {
      try { const b = await resp.buffer(); pdf = { estado: resp.status(), tipo: resp.headers()["content-type"], empieza_con_pdf: b.subarray(0, 4).toString() === "%PDF", bytes: b.length }; } catch (e) { pdf = { error: String(e) }; }
    }
  });

  const pasos = [];
  let n = 0;
  const captura = async (nombre) => p.screenshot({ path: path.join(CAPTURAS, `${vista}-${String(++n).padStart(2, "0")}-${nombre}.png`), fullPage: true });
  const texto = (t) => p.waitForFunction((x) => document.body.innerText.includes(x), { timeout: PLAZO, polling: 100 }, t);
  const clic = async (t, selector = "button,a") => {
    const ok = await p.evaluate((txt, sel) => {
      const visible = (e) => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== "hidden";
      const b = [...document.querySelectorAll(sel)].find((x) => visible(x) && x.textContent.trim().includes(txt));
      if (b) b.click();
      return !!b;
    }, t, selector);
    if (!ok) throw new Error("no hay un elemento visible con el texto: " + t);
  };
  const paso = async (nombre, fn, capt = nombre.toLowerCase().replace(/[^a-z0-9]+/g, "-")) => {
    const antes = errores.length;
    try {
      const obs = await fn();
      await espera(600);
      await captura(capt);
      const ancho_real = await p.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
      if (ancho_real[0] > ancho_real[1] + 1) errores.push(`desborde horizontal de la página (${ancho_real[0]} px en una ventana de ${ancho_real[1]} px)`);
      const nuevos = errores.slice(antes);
      pasos.push({ paso: nombre, resultado: nuevos.length ? "observación" : "OK", observacion: [obs, ...nuevos].filter(Boolean).join(" | ") || undefined });
    } catch (e) {
      try { await captura(capt + "-ERROR"); } catch {}
      pasos.push({ paso: nombre, resultado: "FALLA", observacion: e.message.split("\n")[0] });
    }
    console.log(`${NAVEGADOR} ${vista}: ${nombre} -> ${pasos.at(-1).resultado}${pasos.at(-1).observacion ? " (" + pasos.at(-1).observacion + ")" : ""}`);
  };
  // En el móvil el menú está plegado: se abre antes de elegir la sección. Si el clic falla, se navega por la dirección.
  const irA = async (menu, hash, esperado) => {
    let obs;
    try {
      if (ancho < 1024) await p.click('button[aria-label="Abrir el menú"]');
      await clic(menu, "nav button, nav a");
    } catch {
      await p.evaluate((h) => (location.hash = h), hash);
      obs = "se entró por la dirección porque el menú no respondió";
    }
    await texto(esperado);
    return obs;
  };

  await paso("Ingreso", async () => { await p.goto(WEB, { waitUntil: "networkidle0", timeout: 60000 }); await texto("Entrar como"); });
  await paso("Inicio", async () => { await clic("Entrar como Coordinación"); await texto("Estudiantes evaluados"); await texto("Alertas abiertas"); });
  await paso("Aulas", () => irA("Aulas", "#/aulas", "Elija un aula"));
  await paso("Estudiantes", () => irA("Estudiantes", "#/estudiantes", "Estudiantes"));
  await paso("Ficha", async () => { await p.evaluate((c) => (location.hash = "#/estudiantes/" + c), CODIGO); await texto("Exportar reporte PDF"); });
  await paso("Descarga del PDF", async () => {
    pdf = null;
    await clic("Exportar reporte PDF");
    for (let i = 0; i < 100 && !pdf; i++) await espera(100);
    if (!pdf || !pdf.empieza_con_pdf) throw new Error("el PDF no llegó o no es válido: " + JSON.stringify(pdf));
    return `PDF válido (${pdf.bytes} bytes)`;
  });
  await paso("Alertas y seguimiento", async () => {
    await irA("Alertas", "#/alertas", "Abiertas en total");
    await p.evaluate(() => document.querySelector("ul.divide-y button").click());
    await texto("Línea de tiempo");
    await p.select("select", "entrevista_estudiante");
    const marca = `Prueba de humo ${NAVEGADOR} ${vista}`;
    await p.type("textarea", marca);
    await clic("Registrar seguimiento");
    await texto(marca);
  });
  await paso("Modo oscuro", async () => {
    await p.evaluate(() => (location.hash = "#/"));
    await texto("Estudiantes evaluados");
    await p.evaluate(() => {
      const b = [...document.querySelectorAll('button[aria-label="Cambiar a modo oscuro"]')].find((x) => x.getClientRects().length > 0);
      if (!b) throw new Error("no hay botón de modo oscuro visible");
      b.click();
    });
    await p.waitForFunction(() => document.documentElement.classList.contains("dark"), { timeout: 5000 });
    await espera(1500); // Firefox tarda en terminar la transición de colores
  });
  await paso("Cerrar sesión", async () => { await clic("Salir"); await texto("Entrar como"); });

  informe.vistas[vista] = { ancho, pasos, errores_de_consola: errores };
  await ctx.close();
}
await navegador.close();
fs.writeFileSync(SALIDA, JSON.stringify(informe, null, 2));
console.log("Guardado en", SALIDA);
