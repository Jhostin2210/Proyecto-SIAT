"""Prueba de rendimiento de la API de SIA-T (paquete 1.6.1; criterio del paquete 1.4.2.2 y requisitos RNF-02 y RNF-07).

Lanza varios usuarios simultáneos (1, 10, 25 y 50) durante unos 30 segundos cada escenario, con una mezcla de pedidos
parecida al uso real, y reporta por endpoint: pedidos, errores, latencia media, p50, p95, p99 y pedidos por segundo.

Qué NO es: es una medición en la máquina de quien la corre, con la API y los usuarios simulados en el mismo equipo.
No representa al plan gratuito de Render (arranque en frío de cerca de un minuto, riesgo RI-02).

Solo usa cuentas de demostración y una base de práctica temporal. Nunca apunta a backend/data/privado.

Uso, desde la carpeta backend:
    python pruebas/rendimiento.py                         # levanta uvicorn (1 worker) con una base de práctica temporal
    python pruebas/rendimiento.py --url http://localhost:8000   # usa una API que ya está corriendo
    python pruebas/rendimiento.py --solo-estado https://proyecto-siat.onrender.com   # 5 pedidos a /api/estado, sin carga
"""

import argparse
import asyncio
import json
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime

import httpx

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados")
UMBRAL_MS = 3000  # RNF-02 y paquete 1.4.2.2: «carga en menos de 3 segundos»
PUERTO = 8765
# Cuentas de demostración (contraseñas públicas, solo con datos de práctica). La de administrador no ve fichas.
CUENTAS = {rol: (f"{rol}@demo.sia-t", f"demo-{rol}-2026") for rol in ("docente", "coordinacion", "psicologia", "direccion")}
INICIO = ["/api/estado/detalle", "/api/aulas", "/api/estudiantes", "/api/evolucion", "/api/alertas/resumen"]


def percentil(valores: list, p: float) -> float:
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    return ordenados[min(len(ordenados) - 1, max(0, round(p / 100 * len(ordenados) + 0.5) - 1))]


def resumir(latencias: list, errores: int, segundos: float) -> dict:
    return {
        "pedidos": len(latencias) + errores,
        "errores": errores,
        "media_ms": round(statistics.fmean(latencias), 1) if latencias else None,
        "p50_ms": round(percentil(latencias, 50), 1),
        "p95_ms": round(percentil(latencias, 95), 1),
        "p99_ms": round(percentil(latencias, 99), 1),
        "max_ms": round(max(latencias), 1) if latencias else None,
        "pedidos_por_segundo": round((len(latencias) + errores) / segundos, 2),
    }


class Medidor:
    def __init__(self):
        self.latencias, self.errores = {}, {}

    def anotar(self, nombre: str, ms: float, ok: bool):
        if ok:
            self.latencias.setdefault(nombre, []).append(ms)
        else:
            self.errores[nombre] = self.errores.get(nombre, 0) + 1

    def nombres(self):
        return sorted(set(self.latencias) | set(self.errores))


async def pedir(cliente: httpx.AsyncClient, medidor: Medidor, nombre: str, ruta: str, cab: dict, pdf: bool = False) -> bool:
    inicio = time.perf_counter()
    try:
        r = await cliente.get(ruta, headers=cab)
        ok = r.status_code == 200 and (not pdf or r.content.startswith(b"%PDF"))
    except httpx.HTTPError:
        ok = False
    medidor.anotar(nombre, (time.perf_counter() - inicio) * 1000, ok)
    return ok


async def usuario(cliente, medidor, fin: float, rol: str, cab: dict, codigos: list, pausa: float, azar: random.Random):
    """Un usuario: abre Inicio (5 pedidos en paralelo, como la página) y luego mira fichas, PDF o alertas."""
    while time.perf_counter() < fin:
        suerte = azar.random()
        if suerte < 0.5:
            inicio = time.perf_counter()
            oks = await asyncio.gather(*[pedir(cliente, medidor, "GET " + r, r, cab) for r in INICIO])
            medidor.anotar("INICIO completo (5 pedidos en paralelo)", (time.perf_counter() - inicio) * 1000, all(oks))
        elif suerte < 0.7 and codigos:
            c = azar.choice(codigos)
            await pedir(cliente, medidor, "GET /api/estudiantes/{codigo}", f"/api/estudiantes/{c}", cab)
        elif suerte < 0.8 and codigos:
            c = azar.choice(codigos)
            await pedir(cliente, medidor, "GET /api/estudiantes/{codigo}/reporte.pdf", f"/api/estudiantes/{c}/reporte.pdf", cab, pdf=True)
        else:
            await pedir(cliente, medidor, "GET /api/alertas", "/api/alertas", cab)
        if pausa:
            await asyncio.sleep(azar.uniform(0.5, 1.5) * pausa)


async def preparar_sesiones(base: str) -> dict:
    sesiones = {}
    async with httpx.AsyncClient(base_url=base, timeout=30) as cx:
        for rol, (email, clave) in CUENTAS.items():
            r = await cx.post("/api/auth/login", json={"email": email, "password": clave})
            if r.status_code != 200:
                raise SystemExit(f"No se pudo iniciar sesión como {rol}: {r.status_code} {r.text[:200]}")
            cab = {"Authorization": f"Bearer {r.json()['token']}"}
            lista = (await cx.get("/api/estudiantes", headers=cab)).json()
            sesiones[rol] = {"cab": cab, "codigos": [e["codigo"] for e in lista]}
    return sesiones


async def escenario(base: str, sesiones: dict, usuarios: int, segundos: float, pausa: float) -> dict:
    medidor = Medidor()
    roles = list(sesiones)
    limites = httpx.Limits(max_connections=usuarios * 6 + 5, max_keepalive_connections=usuarios * 6 + 5)
    async with httpx.AsyncClient(base_url=base, timeout=60, limits=limites) as cliente:
        inicio = time.perf_counter()
        fin = inicio + segundos
        tareas = [usuario(cliente, medidor, fin, roles[i % len(roles)], sesiones[roles[i % len(roles)]]["cab"], sesiones[roles[i % len(roles)]]["codigos"], pausa, random.Random(1000 + i)) for i in range(usuarios)]
        await asyncio.gather(*tareas)
        duracion = time.perf_counter() - inicio
    por_endpoint = {n: resumir(medidor.latencias.get(n, []), medidor.errores.get(n, 0), duracion) for n in medidor.nombres()}
    reales = [n for n in por_endpoint if not n.startswith("INICIO")]  # el compuesto repite los 5 pedidos
    pedidos = sum(por_endpoint[n]["pedidos"] for n in reales)
    errores = sum(por_endpoint[n]["errores"] for n in reales)
    inicio_completo = por_endpoint.get("INICIO completo (5 pedidos en paralelo)", {})
    return {
        "usuarios": usuarios,
        "duracion_s": round(duracion, 1),
        "pedidos": pedidos,
        "errores": errores,
        "pedidos_por_segundo": round(pedidos / duracion, 2),
        "por_endpoint": por_endpoint,
        "cumple_3s": bool(inicio_completo) and inicio_completo["p95_ms"] < UMBRAL_MS and errores == 0 and all(v["p95_ms"] < UMBRAL_MS for v in por_endpoint.values()),
    }


def levantar_api() -> tuple:
    """uvicorn con 1 worker y una base de práctica temporal (la API la carga al arrancar). Devuelve (proceso, carpeta)."""
    carpeta = tempfile.mkdtemp(prefix="siat-rendimiento-", dir=os.getenv("SIAT_PRUEBAS_DIR"))
    entorno = {**os.environ, "SQLITE_PATH": os.path.join(carpeta, "practica.db"), "USE_SQLITE_FALLBACK": "true", "CARGAR_DATOS_PRACTICA": "true", "SECRET_KEY": "clave-solo-para-pruebas-de-rendimiento-0123"}
    proceso = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend_api:app", "--port", str(PUERTO), "--workers", "1", "--log-level", "warning"], cwd=BACKEND, env=entorno)
    return proceso, carpeta


def esperar_api(base: str, intentos: int = 120):
    for _ in range(intentos):
        try:
            if httpx.get(base + "/api/estado", timeout=3).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)
    raise SystemExit("La API no arrancó a tiempo.")


def solo_estado(base: str) -> dict:
    """5 pedidos secuenciales al endpoint público /api/estado: nada más. Sirve para dejar la latencia real."""
    tiempos = []
    with httpx.Client(timeout=120) as cx:
        for _ in range(5):
            inicio = time.perf_counter()
            r = cx.get(base.rstrip("/") + "/api/estado")
            tiempos.append(round((time.perf_counter() - inicio) * 1000, 1))
            assert r.status_code == 200, r.status_code
            time.sleep(1)
    return {"url": base, "endpoint": "/api/estado", "pedidos": 5, "latencias_ms": tiempos, "media_ms": round(statistics.fmean(tiempos), 1), "minimo_ms": min(tiempos), "maximo_ms": max(tiempos)}


def guardar(nombre: str, datos: dict) -> str:
    os.makedirs(RESULTADOS, exist_ok=True)
    ruta = os.path.join(RESULTADOS, nombre)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    return ruta


def mostrar(esc: dict):
    print(f"\n== {esc['usuarios']} usuarios, {esc['duracion_s']} s: {esc['pedidos']} pedidos, {esc['errores']} errores, {esc['pedidos_por_segundo']} pedidos/s")
    print(f"{'endpoint':52} {'n':>6} {'err':>4} {'media':>8} {'p50':>8} {'p95':>8} {'p99':>8} {'req/s':>7}")
    for nombre, v in esc["por_endpoint"].items():
        print(f"{nombre:52} {v['pedidos']:>6} {v['errores']:>4} {v['media_ms']:>8} {v['p50_ms']:>8} {v['p95_ms']:>8} {v['p99_ms']:>8} {v['pedidos_por_segundo']:>7}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Prueba de rendimiento de la API de SIA-T.")
    ap.add_argument("--url", help="API ya levantada (por defecto se levanta una local con base de práctica)")
    ap.add_argument("--usuarios", default="1,10,25,50", help="escenarios de usuarios simultáneos, separados por comas")
    ap.add_argument("--duracion", type=float, default=30, help="segundos por escenario")
    ap.add_argument("--pausa", type=float, default=0.5, help="pausa media entre acciones de un usuario, en segundos (0 = sin pausa, prueba de estrés)")
    ap.add_argument("--etiqueta", default="", help="sufijo del archivo de resultados")
    ap.add_argument("--solo-estado", metavar="URL", help="solo 5 pedidos secuenciales a /api/estado de esa URL (por ejemplo, producción)")
    a = ap.parse_args()

    if a.solo_estado:
        r = solo_estado(a.solo_estado)
        print(json.dumps(r, indent=2))
        print("Guardado en", guardar("produccion-estado.json", {**r, "fecha": datetime.now().isoformat(timespec="seconds"), "nota": "Medido desde la máquina local del equipo, sin carga."}))
        return

    proceso = carpeta = None
    base = a.url
    if not base:
        base = f"http://127.0.0.1:{PUERTO}"
        proceso, carpeta = levantar_api()
    try:
        esperar_api(base)
        sesiones = asyncio.run(preparar_sesiones(base))
        asyncio.run(escenario(base, sesiones, 2, 3, 0))  # calentamiento: llena la memoria de resultados
        escenarios = []
        for n in [int(x) for x in a.usuarios.split(",")]:
            esc = asyncio.run(escenario(base, sesiones, n, a.duracion, a.pausa))
            escenarios.append(esc)
            mostrar(esc)
        salida = {
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "entorno": {"api": base, "workers": 1 if proceso else "desconocido", "base": "datos de práctica (135 estudiantes ficticios)", "maquina": "local; no es el plan gratuito de Render", "python": sys.version.split()[0]},
            "criterio": f"RNF-02 y paquete 1.4.2.2: p95 menor de {UMBRAL_MS} ms en todos los endpoints y sin errores",
            "pausa_media_s": a.pausa,
            "escenarios": escenarios,
        }
        nombre = f"rendimiento{('-' + a.etiqueta) if a.etiqueta else ''}.json"
        print("\nGuardado en", guardar(nombre, salida))
    finally:
        if proceso:
            proceso.terminate()
            try:
                proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proceso.kill()


if __name__ == "__main__":
    main()
