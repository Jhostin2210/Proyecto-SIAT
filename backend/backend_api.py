"""
SIA-T: API del Sistema Inteligente de Alerta Temprana.

Lee los datos de la base (PostgreSQL en producción, SQLite en pruebas y demostración).
No devuelve datos de relleno: si la base está vacía, lo dice. El endpoint /api/estado
informa siempre qué datos se están mostrando y de dónde sale el nivel de riesgo.
"""

import asyncio
import csv
import io
import json
import os
import time
from contextlib import asynccontextmanager
from datetime import date
from typing import Literal, Optional

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import func, insert, select

from etl.cargar_notas import cargar_archivo
from etl.cuentas import CUENTAS_DEMO, buscar_por_email, es_base_de_practica, es_cuenta_demo, grados_de, sembrar_cuentas_demo
from etl.database import engine
from etl.informe import ALTO, BAJO, MEDIO, nivel_de
from etl.alertas import generar_alertas, generar_alertas_sin_romper, modo_correo
from etl.modelo_datos import ESTADOS_ALERTA, NIVELES_RIESGO, alertas_riesgo, avisos_correo, calidad_datos, seguimientos, cargas, clasificaciones, crear_tablas, cursos, estudiantes, matriculas, notas, perfiles, periodos, predicciones, usuarios
from etl.perfil import COLUMNAS, DESCRIPCION, leer_base_publica, para_el_modelo
from etl.reporte_pdf import reporte_estudiante
from etl.seguridad import clave_de_firma, crear_token, gastar_tiempo_de_verificacion, huella_de, leer_token, limite_de_ingresos, verificar_password
from etl.riesgo import RUTA_UMBRALES, calcular_riesgo, cargar_modelo, evaluar_cursos, informes, resumen_por_periodo, ultima_clasificacion
from ml.clasificar_semanal import DIAS as DIAS_CLASIFICACION, clasificar_si_toca
from etl.validar_datos import REGLAS_CRITICAS, validar
from etl.variables import NOTA_APROBATORIA
from etl.hora import ahora

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTA_REPORTE = os.path.join(BASE_DIR, "data", "red_neuronal_report.json")
RUTA_APLICACION = os.path.join(BASE_DIR, "data", "aplicacion_colegio.json")
DATOS_PRACTICA = os.path.join(BASE_DIR, "data", "notas_practica.csv")
ORDEN_NIVEL = {ALTO: 0, MEDIO: 1, BAJO: 2}


def preparar_base():
    """Prepara los datos y las cuentas. Las cuentas de demostración solo se crean si la base es de práctica."""
    _preparar_datos()
    creadas = sembrar_cuentas_demo(engine)
    # Las alertas se generan siempre (idempotente). Si acaban de nacer las cuentas de demostración, sus avisos
    # por correo aún no existían: se redactan ahora para que la bandeja de la demostración no quede vacía.
    generar_alertas_sin_romper(engine, avisar_todas_las_nuevas=bool(creadas))


def _preparar_datos():
    """Crea las tablas. Si la base está vacía y hay datos de práctica, los carga para la demostración."""
    crear_tablas(engine)
    with engine.connect() as cx:
        vacia = (cx.execute(select(func.count()).select_from(estudiantes)).scalar() or 0) == 0
    if vacia and os.path.exists(DATOS_PRACTICA) and os.getenv("CARGAR_DATOS_PRACTICA", "true").lower() == "true":
        cargar_archivo(DATOS_PRACTICA, engine)
        validar(engine)
        return
    # Si el modelo cambió desde el último cálculo, se recalcula el nivel de riesgo.
    modelo = cargar_modelo()
    with engine.connect() as cx:
        version = cx.execute(select(predicciones.c.version).limit(1)).scalar()
    # La versión guardada puede llevar «+cortes_…» (cortes del colegio): se compara solo la del modelo.
    if not vacia and (version or "").split("+")[0] != (modelo["version"] if modelo else None):
        calcular_riesgo(engine, "cambio del modelo")
    elif not vacia:
        clasificar_si_toca(engine)


async def vigilar_clasificacion_semanal():
    """Cada hora revisa si ya pasaron 7 días desde la última clasificación y, si es así, clasifica (REQ-04)."""
    while True:
        await asyncio.sleep(3600)
        try:
            if await asyncio.to_thread(clasificar_si_toca, engine):
                _memoria["clave"] = None
        except Exception as e:
            print(f"[SIA-T] Clasificación semanal no realizada: {e}")


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    clave_de_firma()  # avisa en el log si SECRET_KEY no está definida
    try:
        preparar_base()
    except Exception as e:  # la API debe poder arrancar y explicar el problema en /api/estado
        print(f"[SIA-T] No se pudo preparar la base de datos: {e}")
    tarea = asyncio.create_task(vigilar_clasificacion_semanal())
    yield
    tarea.cancel()


app = FastAPI(
    title="SIA-T Backend API",
    description="API del Sistema Inteligente de Alerta Temprana del bajo rendimiento académico",
    version="4.0.0",
    lifespan=ciclo_de_vida,
)

ORIGENES_POR_DEFECTO = "https://proyecto-siat.vercel.app,http://localhost:5173,http://localhost:4173"
ORIGENES = [o.strip() for o in os.getenv("CORS_ORIGINS", ORIGENES_POR_DEFECTO).split(",") if o.strip()]
# El token viaja en la cabecera Authorization, no en cookies: por eso allow_credentials=False.
app.add_middleware(CORSMiddleware, allow_origins=ORIGENES, allow_credentials=False, allow_methods=["*"], allow_headers=["*"], expose_headers=["Content-Disposition"])


def _json(ruta):
    if not os.path.exists(ruta):
        return None
    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)


# ───────────────────────── Roles y acceso (paquete 1.4.3) ─────────────────────────
# La API aplica la matriz de acceso; la página solo oculta lo que la API ya niega. Detalle en docs/seguridad-y-roles.md.
TODOS = ("docente", "coordinacion", "psicologia", "direccion", "administrador")
VEN_FICHAS = ("docente", "coordinacion", "psicologia", "direccion")  # listas de estudiantes y fichas (el administrador no)
EVALUAN = ("docente", "coordinacion", "psicologia")  # formulario «Evaluar estudiante»
GESTIONAN_AULA = ("docente", "coordinacion")  # reevaluar un aula y exportarla en CSV
VEN_DATOS = ("coordinacion", "direccion", "administrador")  # cargas, calidad, historial, clasificaciones (solo lectura)
ADMINISTRAN = ("administrador",)  # ejecutar la validación y exportar las notas
SEGUIMIENTO = ("docente", "coordinacion", "psicologia")  # registran seguimientos y cierran alertas (el docente, solo las de sus aulas)
VEN_AVISOS = ("administrador", "coordinacion")  # bandeja de avisos por correo
GENERAN_ALERTAS = ("coordinacion", "administrador")
SIN_ACCESO = "Su rol no tiene acceso a esta información."

_bearer = HTTPBearer(auto_error=False)


def _no_autenticado(detalle: str = "Debe iniciar sesión.") -> HTTPException:
    return HTTPException(status_code=401, detail=detalle, headers={"WWW-Authenticate": "Bearer"})


def usuario_actual(credenciales: Optional[HTTPAuthorizationCredentials] = Depends(_bearer)) -> dict:
    """Usuario del token. Se vuelve a leer de la base en cada pedido: si se borra la cuenta o cambia su rol o su clave, vale de inmediato."""
    if credenciales is None:
        raise _no_autenticado()
    datos = leer_token(credenciales.credentials)
    if not datos:
        raise _no_autenticado("La sesión venció o no es válida. Inicie sesión de nuevo.")
    with engine.connect() as cx:
        u = cx.execute(select(usuarios).where(usuarios.c.id == datos["sub"])).mappings().first()
        if not u or huella_de(u["password_hash"]) != datos["h"]:
            raise _no_autenticado("La sesión venció o no es válida. Inicie sesión de nuevo.")
        grados = grados_de(cx, u["id"])
    if es_cuenta_demo(u["email"]) and not es_base_de_practica(engine):
        raise _no_autenticado("Las cuentas de demostración solo existen con datos de práctica.")
    return {"id": u["id"], "nombre": u["nombre"], "email": u["email"], "rol": u["rol"], "grados": grados}


def exigir(*roles: str):
    def dependencia(u: dict = Depends(usuario_actual)) -> dict:
        if u["rol"] not in roles:
            raise HTTPException(status_code=403, detail=SIN_ACCESO)
        return u

    return dependencia


def _ver(lista: list, u: dict) -> list:
    """Recorta una lista de estudiantes a las aulas del docente. Se aplica después de la caché global."""
    return [e for e in lista if e["grado"] in u["grados"]] if u["rol"] == "docente" else lista


def _exigir_aula(grado: Optional[str], u: dict) -> None:
    if grado and u["rol"] == "docente" and grado not in u["grados"]:
        raise HTTPException(status_code=403, detail="Esa aula no está entre las que usted atiende.")


class Credenciales(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=200)


def _perfil_publico(u: dict) -> dict:
    return {"nombre": u["nombre"], "email": u["email"], "rol": u["rol"], "grados": u["grados"]}


@app.post("/api/auth/login", summary="Inicia sesión y devuelve un token de 8 horas")
def iniciar_sesion(c: Credenciales, request: Request):
    email = c.email.strip().lower()
    llave = (request.client.host if request.client else "?", email)
    espera = limite_de_ingresos.segundos_de_espera(llave)
    if espera:
        return JSONResponse(status_code=429, content={"detail": "Demasiados intentos fallidos. Espere unos minutos antes de volver a intentar."}, headers={"Retry-After": str(espera)})
    with engine.connect() as cx:
        u = buscar_por_email(cx, email)
        grados = grados_de(cx, u["id"]) if u else []
    valido = False
    if u:
        valido = verificar_password(c.password, u["password_hash"])
        if valido and es_cuenta_demo(u["email"]) and not es_base_de_practica(engine):
            valido = False
    else:
        gastar_tiempo_de_verificacion(c.password)
    if not valido:
        limite_de_ingresos.fallo(llave)
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    limite_de_ingresos.acierto(llave)
    token, vence = crear_token(u["id"], u["password_hash"])
    return {"token": token, "vence": vence, "usuario": _perfil_publico({**u, "grados": grados})}


@app.get("/api/auth/yo", summary="Usuario de la sesión")
def quien_soy(u: dict = Depends(usuario_actual)):
    return _perfil_publico(u)


@app.post("/api/auth/salir", summary="Cierra la sesión (el cliente descarta el token)")
def salir(_: dict = Depends(usuario_actual)):
    return {"ok": True}


# ───────────────────────── Resultados en memoria ─────────────────────────
# Los informes se calculan con el modelo sobre toda la base; se guardan mientras la base no cambie.
_memoria = {"clave": None}


def _nombre(fila) -> str:
    return f"{fila['nombres']} {fila['apellido']}" if fila["apellido"] else fila["nombres"]


def _resultados() -> dict:
    """{'estudiantes': [...], 'informes': {id: informe}, 'origen': {...}, 'casos': DataFrame}"""
    with engine.connect() as cx:
        clave = (
            cx.execute(select(func.count()).select_from(notas)).scalar(),
            cx.execute(select(func.count()).select_from(perfiles)).scalar(),
            str(cx.execute(select(func.max(predicciones.c.fecha))).scalar()),
            os.path.getmtime(RUTA_REPORTE) if os.path.exists(RUTA_REPORTE) else 0,
        )
        if _memoria["clave"] == clave:
            return _memoria["valor"]
        personas = {f["id"]: dict(f) for f in cx.execute(select(estudiantes)).mappings()}
    nombres = {i: _nombre(p) for i, p in personas.items()}
    por_estudiante, origen = informes(engine, nombres)
    casos, _ = evaluar_cursos(engine)
    lista = []
    for est, inf in por_estudiante.items():
        p = personas[est]
        notas_curso = [c["nota"] for c in inf["cursos"]]
        lista.append(
            {
                "id": est,
                "codigo": p["codigo"],
                "nombre": nombres[est],
                "nombres": p["nombres"],
                "apellido": p["apellido"],
                "grado": inf["grado"],
                "nivel_educativo": inf["nivel_educativo"],
                "periodo": inf["periodo"],
                "periodo_nombre": inf["periodo_nombre"],
                "promedio": round(sum(notas_curso) / len(notas_curso), 1),
                "nivel": inf["nivel"],
                "probabilidad": inf["probabilidad"],
                "resumen": inf["resumen"],
                "cursos": len(inf["cursos"]),
                "cursos_alto": sum(1 for c in inf["cursos"] if c["nivel"] == ALTO),
                "cursos_medio": sum(1 for c in inf["cursos"] if c["nivel"] == MEDIO),
            }
        )
    lista.sort(key=lambda e: (ORDEN_NIVEL[e["nivel"]], -e["probabilidad"]))
    _memoria.update(clave=clave, valor={"estudiantes": lista, "informes": por_estudiante, "origen": origen, "casos": casos, "personas": personas})
    return _memoria["valor"]


def _conteo(lista) -> dict:
    return {"alto": sum(1 for e in lista if e["nivel"] == ALTO), "medio": sum(1 for e in lista if e["nivel"] == MEDIO), "bajo": sum(1 for e in lista if e["nivel"] == BAJO)}


def _orden_grado(grado: str) -> tuple:
    return (0 if "Primaria" in grado else 1 if "Secundaria" in grado else -1, grado)


# ───────────────────────── Estado ─────────────────────────
@app.get("/")
def raiz():
    return {"app": "SIA-T - Sistema Inteligente de Alerta Temprana", "estado": "Servidor funcionando", "version": app.version, "fecha_servidor": ahora().isoformat(), "documentacion": "/docs"}


@app.get("/api/estado", summary="Estado reducido y público: conexión, tipo de datos y si hay cuentas de demostración")
def estado_publico():
    """Sin datos de estudiantes. Con datos de práctica ofrece las cuentas de demostración (sus contraseñas son públicas a propósito)."""
    try:
        with engine.connect() as cx:
            ultima = cx.execute(select(cargas.c.tipo_datos).order_by(cargas.c.id.desc()).limit(1)).scalar()
            hay_demo = cx.execute(select(func.count()).select_from(usuarios).where(func.lower(usuarios.c.email).like("%@demo.sia-t"))).scalar() or 0
        demo = bool(hay_demo) and es_base_de_practica(engine)
        conectada = True
    except Exception:
        ultima, demo, conectada = None, False, False
    return {
        "base_de_datos": {"conectada": conectada},
        "tipo_datos": ultima,
        "demo": demo,
        "cuentas_demo": [{"rol": c["rol"], "nombre": c["nombre"], "email": c["email"], "password": c["password"]} for c in CUENTAS_DEMO] if demo else [],
    }


@app.get("/api/estado/detalle", summary="Qué datos se muestran y de dónde sale el nivel de riesgo")
def obtener_estado(_: dict = Depends(usuario_actual)):
    try:
        with engine.connect() as cx:
            n_est = cx.execute(select(func.count()).select_from(estudiantes)).scalar() or 0
            n_notas = cx.execute(select(func.count()).select_from(notas)).scalar() or 0
            lista_periodos = [{"codigo": c, "nombre": n} for c, n in cx.execute(select(periodos.c.codigo, periodos.c.nombre).order_by(periodos.c.orden))]
            ultima = cx.execute(select(cargas).order_by(cargas.c.id.desc())).mappings().first()
            prediccion = cx.execute(select(predicciones.c.origen, predicciones.c.version, predicciones.c.fecha).limit(1)).first()
        base = {"conectada": True}
    except Exception as e:
        n_est = n_notas = 0
        lista_periodos, ultima, prediccion = [], None, None
        base = {"conectada": False, "error": str(e)}
    reporte = _json(RUTA_REPORTE)
    con_modelo = bool(prediccion and prediccion.origen == "modelo")
    return {
        "base_de_datos": base,
        "tipo_datos": ultima["tipo_datos"] if ultima else None,
        "estudiantes": n_est,
        "notas": n_notas,
        "periodos": lista_periodos,
        "periodo_actual": lista_periodos[-1] if lista_periodos else None,
        "ultima_carga": {"fecha": str(ultima["fecha"]), "archivo": ultima["archivo"], "notas_cargadas": ultima["notas_cargadas"]} if ultima else None,
        "nivel_de_riesgo": {
            "origen": prediccion.origen if prediccion else None,
            "version": prediccion.version if prediccion else None,
            "fecha": str(prediccion.fecha) if prediccion else None,
            "explicacion": "Red neuronal que estima, para cada curso, la probabilidad de que al estudiante le vaya mal." if con_modelo else "Regla por nota. Se usa cuando no hay un modelo entrenado.",
        },
        "modelo": {"nombre": reporte["nombre"], "arquitectura": reporte["red"]["arquitectura"], "base": reporte["base"]["nombre"], "exactitud": reporte["prueba"]["exactitud"], "fecha_entrenamiento": reporte["fecha_entrenamiento"]} if reporte else None,
        "niveles_riesgo": list(NIVELES_RIESGO),
    }


# ───────────────────────── Estudiantes y aulas ─────────────────────────
@app.get("/api/estudiantes", summary="Estudiantes con su nivel de riesgo general en su último periodo")
def listar_estudiantes(grado: Optional[str] = None, nivel: Optional[str] = None, u: dict = Depends(exigir(*VEN_FICHAS))):
    lista = _ver(_resultados()["estudiantes"], u)
    if grado:
        lista = [e for e in lista if e["grado"] == grado]
    if nivel:
        lista = [e for e in lista if e["nivel"] == nivel]
    return lista


def _est_por_codigo(codigo: str, u: dict):
    r = _resultados()
    est = next((e for e in r["estudiantes"] if e["codigo"] == codigo), None)
    if u["rol"] == "docente" and (not est or est["grado"] not in u["grados"]):
        # Mismo error si no existe o es de otra aula: el docente no puede averiguar qué códigos hay.
        raise HTTPException(status_code=403, detail="Este estudiante no es de un aula que usted atiende.")
    if not est:
        raise HTTPException(status_code=404, detail="No existe un estudiante con ese código o no tiene notas.")
    return r, est


@app.get("/api/estudiantes/{codigo}", summary="Ficha del estudiante: informe, cursos, historial y perfil")
def ficha_estudiante(codigo: str, u: dict = Depends(exigir(*VEN_FICHAS))):
    r, est = _est_por_codigo(codigo, u)
    casos = r["casos"]
    propios = casos[casos["est"] == est["id"]].sort_values(["orden", "curso"])
    historial = [
        {"periodo": f.periodo, "periodo_nombre": f.periodo_nombre, "curso": f.curso, "nota": round(float(f.nota), 1), "examen": None if pd.isna(f.examen) else round(float(f.examen), 1), "trabajos": None if pd.isna(f.trabajos) else round(float(f.trabajos), 1), "nivel": f.nivel, "probabilidad": round(float(f.probabilidad), 3), "por_validar": bool(f.por_validar)}
        for f in propios.itertuples()
    ]
    with engine.connect() as cx:
        perfil = cx.execute(select(perfiles).where(perfiles.c.estudiante_id == est["id"])).mappings().first()
        anios = [dict(m) for m in cx.execute(select(matriculas.c.anio, matriculas.c.nivel_educativo, matriculas.c.grado).where(matriculas.c.estudiante_id == est["id"]).order_by(matriculas.c.anio)).mappings()]
    datos_perfil = []
    if perfil:
        for clave, d in DESCRIPCION.items():
            valor = perfil[clave]
            datos_perfil.append({"clave": clave, "etiqueta": d["etiqueta"], "grupo": d["grupo"], "valor": valor, "texto": d["opciones"].get(valor, str(valor)) if "opciones" in d else str(valor)})
    return {**est, "matriculas": anios, "informe": r["informes"][est["id"]], "historial": historial, "perfil": datos_perfil, "alertas": _alertas_de(u, estudiante_id=est["id"], con_seguimientos=True)}


@app.get("/api/estudiantes/{codigo}/reporte.pdf", summary="Reporte del estudiante en PDF")
def reporte_pdf(codigo: str, u: dict = Depends(exigir(*VEN_FICHAS))):
    r, est = _est_por_codigo(codigo, u)
    modelo = _json(RUTA_REPORTE)
    with engine.connect() as cx:
        ultima = cx.execute(select(cargas.c.tipo_datos).order_by(cargas.c.id.desc())).scalar()
    contenido = reporte_estudiante(est, r["informes"][est["id"]], f"red neuronal {modelo['red']['arquitectura']}" if modelo and r["origen"]["origen"] == "modelo" else "regla por nota", ultima == "practica")
    return Response(content=contenido, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="reporte_{codigo}_{ahora():%Y%m%d}.pdf"'})


def _aulas(lista) -> list:
    grados = {}
    for e in lista:
        grados.setdefault(e["grado"], []).append(e)
    return [
        {"grado": g, "nivel_educativo": grupo[0]["nivel_educativo"], "estudiantes": len(grupo), **_conteo(grupo), "promedio": round(sum(e["promedio"] for e in grupo) / len(grupo), 1)}
        for g, grupo in sorted(grados.items(), key=lambda x: _orden_grado(x[0]))
    ]


@app.get("/api/aulas", summary="Resumen por aula: estudiantes y niveles de riesgo")
def listar_aulas(u: dict = Depends(exigir(*TODOS))):
    return _aulas(_ver(_resultados()["estudiantes"], u))


@app.post("/api/aulas/evaluar", summary="Vuelve a evaluar con el modelo a todos los estudiantes, o a un aula")
def evaluar_aula(grado: Optional[str] = None, u: dict = Depends(exigir(*GESTIONAN_AULA))):
    _exigir_aula(grado, u)
    inicio = time.perf_counter()
    resumen = calcular_riesgo(engine, "a pedido")
    _memoria["clave"] = None
    lista = _ver(_resultados()["estudiantes"], u)
    if grado:
        lista = [e for e in lista if e["grado"] == grado]
    return {"grado": grado, "evaluados": len(lista), "niveles": _conteo(lista), "origen": resumen.get("origen"), "version": resumen.get("version"), "fecha": ahora().strftime("%Y-%m-%d %H:%M:%S"), "milisegundos": round((time.perf_counter() - inicio) * 1000), "estudiantes": lista}


@app.get("/api/aulas/exportar.csv", summary="Exporta el resultado de un aula, o de todas")
def exportar_aula(grado: Optional[str] = None, u: dict = Depends(exigir(*GESTIONAN_AULA))):
    _exigir_aula(grado, u)
    lista = [e for e in _ver(_resultados()["estudiantes"], u) if not grado or e["grado"] == grado]
    salida = io.StringIO()
    w = csv.writer(salida)
    w.writerow(["codigo", "estudiante", "grado", "periodo", "promedio", "nivel_de_riesgo", "probabilidad", "cursos_en_riesgo_alto", "cursos_en_riesgo_medio", "resumen"])
    w.writerows([[e["codigo"], e["nombre"], e["grado"], e["periodo_nombre"], e["promedio"], e["nivel"], e["probabilidad"], e["cursos_alto"], e["cursos_medio"], e["resumen"]] for e in lista])
    return Response(content="﻿" + salida.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="riesgo_por_aula.csv"'})


# ───────────────────────── Alertas y seguimiento (paquete 1.4.1) ─────────────────────────
ORDEN_ESTADO = {"nueva": 0, "en_seguimiento": 1, "cerrada": 2}
MENSAJE_ALERTA_AJENA = "Esta alerta no es de un aula que usted atiende."


def _alertas_de(u: dict, estudiante_id: Optional[int] = None, estado: Optional[str] = None, grado: Optional[str] = None, alerta_id: Optional[int] = None, con_seguimientos: bool = False) -> list:
    """Alertas que el usuario puede ver, ya serializadas. El docente solo recibe las de sus aulas."""
    consulta = select(alertas_riesgo, estudiantes.c.codigo, periodos.c.nombre.label("periodo_nombre")).select_from(
        alertas_riesgo.join(estudiantes, estudiantes.c.id == alertas_riesgo.c.estudiante_id).outerjoin(periodos, periodos.c.codigo == alertas_riesgo.c.periodo)
    )
    if estudiante_id is not None:
        consulta = consulta.where(alertas_riesgo.c.estudiante_id == estudiante_id)
    if alerta_id is not None:
        consulta = consulta.where(alertas_riesgo.c.id == alerta_id)
    if estado:
        consulta = consulta.where(alertas_riesgo.c.estado == estado)
    if grado:
        consulta = consulta.where(alertas_riesgo.c.grado == grado)
    if u["rol"] == "docente":
        consulta = consulta.where(alertas_riesgo.c.grado.in_(u["grados"] or [""]))
    with engine.connect() as cx:
        filas = [dict(f) for f in cx.execute(consulta).mappings()]
        ids = [f["id"] for f in filas]
        por_alerta = {}
        if ids:
            q = (
                select(seguimientos, usuarios.c.nombre.label("usuario"), usuarios.c.rol.label("usuario_rol"))
                .select_from(seguimientos.outerjoin(usuarios, usuarios.c.id == seguimientos.c.usuario_id))
                .where(seguimientos.c.alerta_id.in_(ids))
                .order_by(seguimientos.c.fecha, seguimientos.c.id)
            )
            for sg in cx.execute(q).mappings():
                por_alerta.setdefault(sg["alerta_id"], []).append(
                    {"id": sg["id"], "fecha": sg["fecha"], "tipo": sg["tipo"], "detalle": sg["detalle"], "proxima_revision": sg["proxima_revision"], "usuario": sg["usuario"] or "Usuario eliminado", "usuario_rol": sg["usuario_rol"]}
                )
        quienes = [f["cerrada_por"] for f in filas if f["cerrada_por"]]
        cerradores = {i: n for i, n in cx.execute(select(usuarios.c.id, usuarios.c.nombre).where(usuarios.c.id.in_(quienes or [0])))}
    r = _resultados()
    actuales = {e["id"]: e for e in r["estudiantes"]}
    ahora_ = ahora()
    salida = []
    for f in filas:
        sgs = por_alerta.get(f["id"], [])
        actual = actuales.get(f["estudiante_id"])
        abierta = f["estado"] != "cerrada"
        fin = f["cerrada_en"] if (not abierta and f["cerrada_en"]) else ahora_
        persona = r["personas"].get(f["estudiante_id"])
        item = {
            "id": f["id"],
            "codigo": f["codigo"],
            "nombre": _nombre(persona) if persona else None,
            "grado": f["grado"],
            "periodo": f["periodo"],
            "periodo_nombre": f["periodo_nombre"] or f["periodo"],
            "nivel": f["nivel"],
            "motivo": f["motivo"],
            "creada": f["creada"],
            "estado": f["estado"],
            "dias_abierta": max(0, (fin - f["creada"]).days),
            # La alerta no se cierra sola: si el estudiante ya no está en riesgo alto, se avisa para que una persona la cierre.
            "ya_no_en_riesgo_alto": bool(abierta and (not actual or actual["nivel"] != ALTO)),
            "nivel_actual": actual["nivel"] if actual else None,
            "n_seguimientos": len(sgs),
            "ultimo_seguimiento": {"fecha": sgs[-1]["fecha"], "tipo": sgs[-1]["tipo"]} if sgs else None,
            "proxima_revision": next((x["proxima_revision"] for x in reversed(sgs) if x["proxima_revision"]), None) if abierta else None,
            "cerrada_en": f["cerrada_en"],
            "cerrada_por": cerradores.get(f["cerrada_por"]),
            "cierre_motivo": f["cierre_motivo"],
        }
        if con_seguimientos:
            item["seguimientos"] = sgs
        salida.append(item)
    salida.sort(key=lambda a: (ORDEN_ESTADO[a["estado"]], -a["creada"].timestamp(), a["codigo"]))
    return salida


def _alerta_del_usuario(alerta_id: int, u: dict) -> dict:
    """Alerta con sus seguimientos, o 404/403. Un docente recibe el mismo 403 si no existe o es de otra aula."""
    lista = _alertas_de(u, alerta_id=alerta_id, con_seguimientos=True)
    if not lista:
        with engine.connect() as cx:
            existe = cx.execute(select(alertas_riesgo.c.id).where(alertas_riesgo.c.id == alerta_id)).first()
        if u["rol"] == "docente" or existe:
            raise HTTPException(status_code=403, detail=MENSAJE_ALERTA_AJENA)
        raise HTTPException(status_code=404, detail="No existe esa alerta.")
    return lista[0]


@app.get("/api/alertas/resumen", summary="Conteo de alertas por estado (sin datos de estudiantes; el docente, solo sus aulas)")
def resumen_alertas(u: dict = Depends(exigir(*TODOS))):
    consulta = select(alertas_riesgo.c.estado, func.count()).group_by(alertas_riesgo.c.estado)
    if u["rol"] == "docente":
        consulta = consulta.where(alertas_riesgo.c.grado.in_(u["grados"] or [""]))
    with engine.connect() as cx:
        conteo = {estado: n for estado, n in cx.execute(consulta)}
    por_estado = {e: conteo.get(e, 0) for e in ESTADOS_ALERTA}
    resumen = {**por_estado, "abiertas": por_estado["nueva"] + por_estado["en_seguimiento"], "total": sum(por_estado.values())}
    if u["rol"] in VEN_FICHAS:
        resumen["ya_no_en_riesgo_alto"] = sum(1 for a in _alertas_de(u) if a["ya_no_en_riesgo_alto"])
    return resumen


@app.get("/api/alertas", summary="Lista de alertas de riesgo alto (el docente, solo las de sus aulas)")
def listar_alertas(estado: Optional[str] = None, grado: Optional[str] = None, u: dict = Depends(exigir(*VEN_FICHAS))):
    if estado and estado not in ESTADOS_ALERTA:
        raise HTTPException(status_code=422, detail=f"Estado no válido. Use uno de: {', '.join(ESTADOS_ALERTA)}.")
    return _alertas_de(u, estado=estado, grado=grado)


@app.post("/api/alertas/generar", summary="Genera las alertas que falten a partir del nivel de riesgo actual (idempotente)")
def generar_alertas_ahora(_: dict = Depends(exigir(*GENERAN_ALERTAS))):
    return generar_alertas(engine)


@app.get("/api/alertas/{alerta_id}", summary="Detalle de una alerta con su línea de tiempo de seguimientos")
def detalle_alerta(alerta_id: int, u: dict = Depends(exigir(*VEN_FICHAS))):
    return _alerta_del_usuario(alerta_id, u)


class EntradaSeguimiento(BaseModel):
    tipo: Literal["entrevista_estudiante", "comunicacion_apoderado", "derivacion_psicologia", "reforzamiento", "reunion_coordinacion", "otro"]
    detalle: str = Field(..., min_length=1, max_length=1000)
    proxima_revision: Optional[date] = None


class EntradaCierre(BaseModel):
    motivo: str = Field(..., min_length=1, max_length=500)


@app.post("/api/alertas/{alerta_id}/seguimientos", summary="Registra un seguimiento; una alerta nueva pasa a «en seguimiento»")
def registrar_seguimiento(alerta_id: int, entrada: EntradaSeguimiento, u: dict = Depends(exigir(*SEGUIMIENTO))):
    alerta = _alerta_del_usuario(alerta_id, u)
    detalle = entrada.detalle.strip()
    if not detalle:
        raise HTTPException(status_code=422, detail="Escriba el detalle del seguimiento.")
    if alerta["estado"] == "cerrada":
        raise HTTPException(status_code=409, detail="La alerta ya está cerrada.")
    with engine.begin() as cx:
        cx.execute(insert(seguimientos).values(alerta_id=alerta_id, usuario_id=u["id"], fecha=ahora(), tipo=entrada.tipo, detalle=detalle, proxima_revision=entrada.proxima_revision))
        if alerta["estado"] == "nueva":
            cx.execute(alertas_riesgo.update().where(alertas_riesgo.c.id == alerta_id).values(estado="en_seguimiento"))
    return _alerta_del_usuario(alerta_id, u)


@app.post("/api/alertas/{alerta_id}/cerrar", summary="Cierra una alerta con un motivo (nunca se cierra sola)")
def cerrar_alerta(alerta_id: int, entrada: EntradaCierre, u: dict = Depends(exigir(*SEGUIMIENTO))):
    alerta = _alerta_del_usuario(alerta_id, u)
    motivo = entrada.motivo.strip()
    if len(motivo) < 3:
        raise HTTPException(status_code=422, detail="Escriba el motivo del cierre.")
    if alerta["estado"] == "cerrada":
        raise HTTPException(status_code=409, detail="La alerta ya está cerrada.")
    with engine.begin() as cx:
        cx.execute(alertas_riesgo.update().where(alertas_riesgo.c.id == alerta_id).values(estado="cerrada", cerrada_por=u["id"], cerrada_en=ahora(), cierre_motivo=motivo))
    return _alerta_del_usuario(alerta_id, u)


@app.get("/api/avisos-correo", summary="Bandeja de los avisos por correo a los tutores (sin nombres de estudiantes)")
def listar_avisos_correo(limite: int = 100, _: dict = Depends(exigir(*VEN_AVISOS))):
    with engine.connect() as cx:
        filas = [dict(f) for f in cx.execute(select(avisos_correo).order_by(avisos_correo.c.id.desc()).limit(max(1, min(limite, 500)))).mappings()]
    return {"modo_actual": modo_correo(), "avisos": filas}


# ───────────────────────── Modelo ─────────────────────────
@app.get("/api/modelo", summary="Cómo se entrenó y probó el modelo, y qué pasó al aplicarlo en el colegio")
def obtener_modelo(_: dict = Depends(exigir(*TODOS))):
    reporte = _json(RUTA_REPORTE)
    if not reporte:
        return {"disponible": False, "mensaje": "Todavía no hay un modelo entrenado. El nivel de riesgo sale de una regla por nota."}
    return {"disponible": True, **reporte, "aplicacion_colegio": _json(RUTA_APLICACION), "cortes_colegio": _json(RUTA_UMBRALES)}


# ───────────────────────── Clasificación semanal y evolución ─────────────────────────
@app.get("/api/clasificaciones", summary="Bitácora de las clasificaciones del riesgo y fecha de la próxima semanal")
def listar_clasificaciones(_: dict = Depends(exigir(*VEN_DATOS))):
    crear_tablas(engine)
    with engine.connect() as cx:
        filas = [dict(f) for f in cx.execute(select(clasificaciones).order_by(clasificaciones.c.id.desc()).limit(20)).mappings()]
    ultima = filas[0]["fecha"] if filas else None
    return {
        "frecuencia_dias": DIAS_CLASIFICACION,
        "ultima": ultima,
        "proxima": ultima + pd.Timedelta(days=DIAS_CLASIFICACION) if ultima else None,
        "historial": filas,
    }


def _evolucion_visible(lista: list, u: dict) -> list:
    """Al docente se le muestran solo sus aulas y los totales se recalculan con ellas."""
    if u["rol"] != "docente":
        return lista
    salida = []
    for p in lista:
        aulas = [a for a in p["aulas"] if a["grado"] in u["grados"]]
        if not aulas:
            continue
        n = sum(a["estudiantes"] for a in aulas)
        con_promedio = [a for a in aulas if a["promedio"] is not None]
        promedio = round(sum(a["promedio"] * a["estudiantes"] for a in con_promedio) / sum(a["estudiantes"] for a in con_promedio), 1) if con_promedio else None
        salida.append({**{k: v for k, v in p.items() if k != "anterior"}, "estudiantes": n, "alto": sum(a["alto"] for a in aulas), "medio": sum(a["medio"] for a in aulas), "bajo": sum(a["bajo"] for a in aulas), "promedio": promedio, "aulas": aulas})
    for anterior, actual in zip(salida, salida[1:]):
        actual["anterior"] = anterior["periodo"]
    return salida


@app.get("/api/evolucion", summary="Niveles de riesgo y promedio por mes, en total y por aula, con el mes anterior")
def evolucion(periodo: Optional[str] = None, u: dict = Depends(exigir(*TODOS))):
    r = _resultados()
    if "evolucion" not in r:  # se calcula una vez por cada versión de los datos (cuesta cerca de 1 s); se descarta con r
        r["evolucion"] = resumen_por_periodo(engine)
    lista = _evolucion_visible(r["evolucion"], u)
    if periodo:
        lista = [p for p in lista if p["periodo"] == periodo or p["periodo"] == next((x.get("anterior") for x in lista if x["periodo"] == periodo), None)]
    return lista


_tipico = {}


def _valores_tipicos() -> dict:
    """Valor más frecuente de cada dato del perfil en la base de entrenamiento: punto de partida del formulario."""
    if not _tipico:
        publica = leer_base_publica()
        for clave, columna in COLUMNAS.items():
            serie = publica[columna]
            valor = int(serie.median()) if clave in ("edad", "inasistencias") else serie.mode().iloc[0]
            _tipico[clave] = valor.item() if hasattr(valor, "item") else valor
    return _tipico


@app.get("/api/formulario", summary="Campos del formulario «Evaluar estudiante» con sus opciones y valores de partida")
def formulario(_: dict = Depends(exigir(*EVALUAN))):
    tipicos = _valores_tipicos()
    campos = []
    for clave, d in DESCRIPCION.items():
        campo = {"clave": clave, "etiqueta": d["etiqueta"], "grupo": d["grupo"], "valor": tipicos[clave]}
        if "opciones" in d:
            campo["opciones"] = [{"valor": v, "texto": t} for v, t in d["opciones"].items()]
        else:
            campo.update(minimo=d["minimo"], maximo=d["maximo"])
        campos.append(campo)
    return {"nota_aprobatoria": NOTA_APROBATORIA, "campos": campos}


class EntradaEvaluacion(BaseModel):
    nota_actual: float = Field(..., ge=0, le=20, description="Nota del curso en el periodo actual")
    nota_anterior: Optional[float] = Field(None, ge=0, le=20, description="Nota del curso en el periodo anterior, si se conoce")
    perfil: dict = Field(default_factory=dict, description="Datos del perfil; los que falten toman el valor más frecuente")


@app.post("/api/evaluar", summary="Evalúa un caso con el modelo. No guarda nada.")
def evaluar(entrada: EntradaEvaluacion, _: dict = Depends(exigir(*EVALUAN))):
    modelo = cargar_modelo()
    if not modelo:
        raise HTTPException(status_code=503, detail="No hay un modelo entrenado.")
    perfil = {**_valores_tipicos(), **{k: v for k, v in entrada.perfil.items() if k in COLUMNAS and v not in (None, "")}}
    for clave, d in DESCRIPCION.items():
        if "opciones" in d:
            opciones = {str(k): k for k in d["opciones"]}
            if str(perfil[clave]) not in opciones:
                raise HTTPException(status_code=422, detail=f"Valor no válido en «{d['etiqueta']}».")
            perfil[clave] = opciones[str(perfil[clave])]
        else:
            try:
                perfil[clave] = min(d["maximo"], max(d["minimo"], int(perfil[clave])))
            except (TypeError, ValueError):
                raise HTTPException(status_code=422, detail=f"Valor no válido en «{d['etiqueta']}».")
    ajuste = NOTA_APROBATORIA - modelo["aprobatoria"]
    fila = {COLUMNAS[k]: v for k, v in perfil.items()}
    fila["G2"] = min(20, max(0, entrada.nota_actual - ajuste))
    fila["G1"] = min(20, max(0, (entrada.nota_anterior if entrada.nota_anterior is not None else entrada.nota_actual) - ajuste))
    X = para_el_modelo(pd.DataFrame([fila]))[modelo["variables"]]
    probabilidad = float(modelo["pipeline"].predict_proba(X)[0, 1])
    nivel = nivel_de(probabilidad, modelo["umbrales"])
    mensajes = {
        ALTO: "Riesgo alto de que le vaya mal en el curso. Conviene que el tutor intervenga esta semana.",
        MEDIO: "Riesgo medio. Conviene hacerle seguimiento en el próximo periodo.",
        BAJO: "Riesgo bajo. Continuar con el seguimiento regular.",
    }
    return {"probabilidad": round(probabilidad, 3), "nivel": nivel, "mensaje": mensajes[nivel], "umbrales": {k: round(v, 3) for k, v in modelo["umbrales"].items()}, "modelo": modelo["version"]}


# ───────────────────────── Datos: cargas, calidad y exportación ─────────────────────────
@app.get("/api/cargas", summary="Bitácora de cargas de datos")
def listar_cargas(_: dict = Depends(exigir(*VEN_DATOS))):
    with engine.connect() as cx:
        return [{**fila, "fecha": str(fila["fecha"])} for fila in cx.execute(select(cargas).order_by(cargas.c.id.desc())).mappings()]


@app.get("/api/calidad", summary="Resultado de la última validación automática de los datos")
def ultima_validacion(_: dict = Depends(exigir(*VEN_DATOS))):
    with engine.connect() as cx:
        ultima = cx.execute(select(func.max(calidad_datos.c.fecha))).scalar()
        if ultima is None:
            return {"disponible": False, "mensaje": "Todavía no se ha ejecutado la validación."}
        reglas = [{**dict(f), "tipo": "critica" if f["regla"] in REGLAS_CRITICAS else "aviso"} for f in cx.execute(select(calidad_datos.c.regla, calidad_datos.c.severidad, calidad_datos.c.cantidad, calidad_datos.c.detalle).where(calidad_datos.c.fecha == ultima)).mappings()]
        ejecuciones = cx.execute(select(func.count(func.distinct(calidad_datos.c.fecha)))).scalar()
    return {
        "disponible": True,
        "fecha": str(ultima),
        "ejecuciones": ejecuciones,
        "criticas": sum(1 for r in reglas if r["severidad"] == "critica"),
        "avisos": sum(1 for r in reglas if r["severidad"] == "aviso"),
        "reglas": reglas,
    }


@app.get("/api/calidad/historial", summary="Ejecuciones de la validación guardadas en esta base, de la más reciente a la más antigua")
def historial_validaciones(limite: int = 30, _: dict = Depends(exigir(*VEN_DATOS))):
    with engine.connect() as cx:
        filas = cx.execute(select(calidad_datos.c.fecha, calidad_datos.c.severidad, func.count()).group_by(calidad_datos.c.fecha, calidad_datos.c.severidad)).all()
    por_fecha = {}
    for fecha, severidad, n in filas:
        fila = por_fecha.setdefault(str(fecha), {"fecha": str(fecha), "criticas": 0, "avisos": 0, "correctas": 0})
        fila[{"critica": "criticas", "aviso": "avisos"}.get(severidad, "correctas")] += n
    return sorted(por_fecha.values(), key=lambda f: f["fecha"], reverse=True)[:limite]


@app.post("/api/calidad/ejecutar", summary="Ejecuta ahora la validación de los datos")
def ejecutar_validacion(_: dict = Depends(exigir(*ADMINISTRAN))):
    return validar(engine)


@app.get("/api/exportar-csv", summary="Exporta las notas de la base por código de estudiante, sin nombres")
def exportar_csv(_: dict = Depends(exigir(*ADMINISTRAN))):
    salida = io.StringIO()
    w = csv.writer(salida)
    w.writerow(["codigo", "curso", "area", "periodo", "tipo_evaluacion", "componente", "nota", "validada"])
    with engine.connect() as cx:
        consulta = (
            select(estudiantes.c.codigo, cursos.c.nombre, cursos.c.area, periodos.c.codigo, notas.c.tipo_evaluacion, notas.c.componente, notas.c.nota, notas.c.validada)
            .select_from(notas.join(estudiantes).join(cursos).join(periodos))
            .order_by(estudiantes.c.codigo, periodos.c.orden, cursos.c.nombre)
        )
        w.writerows(cx.execute(consulta).all())
    respuesta = StreamingResponse(io.BytesIO(salida.getvalue().encode("utf-8")), media_type="text/csv")
    respuesta.headers["Content-Disposition"] = "attachment; filename=notas_sia_t.csv"
    return respuesta
