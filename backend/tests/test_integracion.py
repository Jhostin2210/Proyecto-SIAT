"""Pruebas de integración (paquete 1.6.1): la cadena completa sobre una base de práctica nueva.

Datos de práctica -> carga -> validación de calidad -> riesgo -> alertas -> API (ingreso de cada rol, listas, ficha,
PDF, CSV, evolución, modelo, seguimiento, cierre) -> segunda carga (reconciliación) -> retiro.
Todo con una base temporal y datos ficticios: nunca con la base local del equipo ni con backend/data/privado.
"""

import csv
import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select

import backend_api
from etl import generar_datos_practica
from etl.alertas import generar_alertas
from etl.cargar_notas import cargar_archivo
from etl.cuentas import CUENTAS_DEMO, sembrar_cuentas_demo
from etl.informe import ALTO, BAJO, MEDIO
from etl.modelo_datos import alertas_riesgo, notas
from etl.registrar_retiro import registrar
from etl.riesgo import calcular_riesgo
from etl.seguridad import limite_de_ingresos
from etl.validar_datos import validar

pytestmark = pytest.mark.integracion

VEN_FICHAS = ("docente", "coordinacion", "psicologia", "direccion")
CABECERAS_CSV = ["codigo", "estudiante", "grado", "periodo", "promedio", "nivel_de_riesgo", "probabilidad", "cursos_en_riesgo_alto", "cursos_en_riesgo_medio", "resumen"]
N_FICHAS = 3


@pytest.fixture(scope="module")
def mundo():
    """Cadena de carga sobre una base nueva, y la API apuntando a esa base (no a la de las demás pruebas)."""
    carpeta = tempfile.mkdtemp(prefix="siat-integracion-")
    # 1. Datos de práctica nuevos. Se anula la ruta de las claves reales para no abrir nada privado.
    previa = generar_datos_practica.RUTA_CLAVES
    generar_datos_practica.RUTA_CLAVES = os.path.join(carpeta, "no-existe.csv")
    try:
        filas = generar_datos_practica.generar(semilla=7)
    finally:
        generar_datos_practica.RUTA_CLAVES = previa
    ruta_csv = os.path.join(carpeta, "practica.csv")
    with open(ruta_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    motor = create_engine("sqlite:///" + os.path.join(carpeta, "integracion.db"), connect_args={"check_same_thread": False})
    # 2. Carga (calcula el riesgo y genera las alertas), validación y cuentas de demostración
    carga = cargar_archivo(ruta_csv, motor)
    calidad = validar(motor)
    sembrar_cuentas_demo(motor)
    # 3. La API apunta a esta base
    original = backend_api.engine
    backend_api.engine = motor
    backend_api._memoria["clave"] = None
    limite_de_ingresos.reiniciar()
    cliente = TestClient(backend_api.app)  # sin "with": no corre el arranque, la base ya está lista
    cabeceras = {}
    for c in CUENTAS_DEMO:
        r = cliente.post("/api/auth/login", json={"email": c["email"], "password": c["password"]})
        assert r.status_code == 200, r.text
        cabeceras[c["rol"]] = {"Authorization": f"Bearer {r.json()['token']}"}
    yield {"motor": motor, "ruta_csv": ruta_csv, "filas": filas, "carga": carga, "calidad": calidad, "cliente": cliente, "cab": cabeceras}
    backend_api.engine = original
    backend_api._memoria["clave"] = None
    motor.dispose()


def _get(m, ruta, rol="coordinacion", **params):
    return m["cliente"].get(ruta, params=params, headers=m["cab"][rol])


# ───────────── Carga, validación, riesgo y alertas ─────────────
def test_los_datos_de_practica_se_generan_sin_nombres_reales(mundo):
    filas = mundo["filas"]
    assert len({f["codigo"] for f in filas}) == 135
    assert all(f["codigo"].startswith("P-") for f in filas)
    assert {f["nivel"] for f in filas} == {"primaria", "secundaria"}


def test_la_carga_trae_todas_las_notas_y_reconcilia(mundo):
    carga = mundo["carga"]
    assert carga["leidas"] == len(mundo["filas"]) and carga["cargadas"] == carga["leidas"]
    assert carga["repetidas"] == 0 and carga["diferencias"] == []
    with mundo["motor"].connect() as cx:
        assert cx.execute(select(func.count()).select_from(notas)).scalar() == carga["leidas"]


def test_la_validacion_de_calidad_no_tiene_fallas_criticas(mundo):
    assert mundo["calidad"]["criticas"] == 0
    assert len(mundo["calidad"]["reglas"]) == 10
    assert mundo["calidad"]["resumen"]["estudiantes"] == 135


def test_el_riesgo_clasifica_a_todos_con_tres_niveles(mundo):
    r = mundo["carga"]["riesgo"]
    assert r["origen"] == "modelo"
    assert r["estudiantes"] == 135
    assert sum(r["niveles"].values()) == 135 and r["niveles"][ALTO] > 0


def test_calcular_riesgo_de_nuevo_da_lo_mismo(mundo):
    antes = mundo["carga"]["riesgo"]["niveles"]
    despues = calcular_riesgo(mundo["motor"], "prueba de integración")
    assert despues["niveles"] == antes


def test_una_alerta_por_cada_estudiante_en_riesgo_alto(mundo):
    resumen = generar_alertas(mundo["motor"])
    assert resumen["creadas"] == 0  # la carga ya las creó: idempotente
    with mundo["motor"].connect() as cx:
        total = cx.execute(select(func.count()).select_from(alertas_riesgo)).scalar()
    assert total == mundo["carga"]["riesgo"]["niveles"][ALTO]


# ───────────── API ─────────────
@pytest.mark.parametrize("rol", [c["rol"] for c in CUENTAS_DEMO])
def test_cada_rol_inicia_sesion_y_ve_su_perfil(mundo, rol):
    r = _get(mundo, "/api/auth/yo", rol)
    assert r.status_code == 200 and r.json()["rol"] == rol
    assert _get(mundo, "/api/estado/detalle", rol).json()["estudiantes"] == 135


def test_la_api_responde_con_los_datos_de_la_cadena(mundo):
    estado = mundo["cliente"].get("/api/estado").json()
    assert estado["base_de_datos"]["conectada"] and estado["tipo_datos"] == "practica" and estado["demo"]
    assert len(estado["cuentas_demo"]) == 5


def test_totales_de_inicio_coinciden_con_aulas_y_clasificados(mundo):
    estudiantes = _get(mundo, "/api/estudiantes").json()
    aulas = _get(mundo, "/api/aulas").json()
    clasificados = mundo["carga"]["riesgo"]["estudiantes"]
    assert len(estudiantes) == sum(a["estudiantes"] for a in aulas) == clasificados == 135
    for corto, nivel in (("alto", ALTO), ("medio", MEDIO), ("bajo", BAJO)):
        assert sum(a[corto] for a in aulas) == sum(1 for e in estudiantes if e["nivel"] == nivel) == mundo["carga"]["riesgo"]["niveles"][nivel]
    for a in aulas:
        assert a["alto"] + a["medio"] + a["bajo"] == a["estudiantes"]


def test_evolucion_del_ultimo_periodo_coincide_con_inicio(mundo):
    evolucion = _get(mundo, "/api/evolucion").json()
    assert [p["periodo"] for p in evolucion] == ["2026-03", "2026-04", "2026-05"]
    ultimo = evolucion[-1]
    aulas = _get(mundo, "/api/aulas").json()
    assert ultimo["estudiantes"] == 135
    assert (ultimo["alto"], ultimo["medio"], ultimo["bajo"]) == tuple(sum(a[n] for a in aulas) for n in ("alto", "medio", "bajo"))
    assert sum(a["estudiantes"] for a in ultimo["aulas"]) == 135


def test_alertas_abiertas_son_los_estudiantes_en_riesgo_alto(mundo):
    altos = {e["codigo"] for e in _get(mundo, "/api/estudiantes").json() if e["nivel"] == ALTO}
    abiertas = [a for a in _get(mundo, "/api/alertas").json() if a["estado"] != "cerrada"]
    assert {a["codigo"] for a in abiertas} == altos and len(abiertas) == len(altos)
    resumen = _get(mundo, "/api/alertas/resumen").json()
    assert resumen["abiertas"] == len(altos) and resumen["total"] == len(altos)


@pytest.mark.parametrize("rol", VEN_FICHAS)
def test_listas_y_ficha_por_rol(mundo, rol):
    lista = _get(mundo, "/api/estudiantes", rol).json()
    assert lista and {"codigo", "nivel", "grado"} <= lista[0].keys()
    for e in lista[:N_FICHAS]:
        ficha = _get(mundo, f"/api/estudiantes/{e['codigo']}", rol).json()
        assert ficha["codigo"] == e["codigo"] and ficha["informe"]["nivel"] == e["nivel"] and ficha["historial"]


def test_pdf_valido_para_cada_nivel_de_riesgo(mundo):
    lista = _get(mundo, "/api/estudiantes").json()
    for nivel in (ALTO, MEDIO, BAJO):
        e = next(e for e in lista if e["nivel"] == nivel)
        r = _get(mundo, f"/api/estudiantes/{e['codigo']}/reporte.pdf", "psicologia")
        assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
        assert r.content.startswith(b"%PDF") and b"%%EOF" in r.content[-1024:]
    assert _get(mundo, f"/api/estudiantes/{lista[0]['codigo']}/reporte.pdf", "administrador").status_code == 403


def test_csv_por_aula_tiene_las_cabeceras_esperadas(mundo):
    aula = _get(mundo, "/api/aulas").json()[0]
    r = _get(mundo, "/api/aulas/exportar.csv", "coordinacion", grado=aula["grado"])
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    filas = list(csv.reader(r.content.decode("utf-8-sig").splitlines()))
    assert filas[0] == CABECERAS_CSV and len(filas) - 1 == aula["estudiantes"]
    assert all(f[2] == aula["grado"] for f in filas[1:])
    # El administrador no exporta por aula; sí exporta las notas, y esas van por código, sin nombres
    assert _get(mundo, "/api/aulas/exportar.csv", "administrador").status_code == 403
    notas_csv = _get(mundo, "/api/exportar-csv", "administrador")
    assert notas_csv.status_code == 200
    cabecera = notas_csv.content.decode("utf-8-sig").splitlines()[0].lower()
    assert "nombre" not in cabecera and "apellido" not in cabecera


def test_modelo_y_calidad_por_la_api(mundo):
    m = _get(mundo, "/api/modelo", "docente").json()
    assert m["disponible"] and m["red"]["arquitectura"]
    assert _get(mundo, "/api/calidad", "administrador").status_code == 200
    assert _get(mundo, "/api/calidad", "docente").status_code == 403


def test_seguimiento_y_cierre_de_una_alerta(mundo):
    alerta = _get(mundo, "/api/alertas", estado="nueva").json()[0]
    ruta = f"/api/alertas/{alerta['id']}"
    r = mundo["cliente"].post(ruta + "/seguimientos", headers=mundo["cab"]["psicologia"], json={"tipo": "entrevista_estudiante", "detalle": "Entrevista de prueba"})
    assert r.status_code == 200 and r.json()["estado"] == "en_seguimiento" and len(r.json()["seguimientos"]) == 1
    # el administrador no registra seguimientos
    assert mundo["cliente"].post(ruta + "/seguimientos", headers=mundo["cab"]["administrador"], json={"tipo": "otro", "detalle": "x"}).status_code == 403
    cierre = mundo["cliente"].post(ruta + "/cerrar", headers=mundo["cab"]["coordinacion"], json={"motivo": "Se resolvió en la prueba"})
    assert cierre.status_code == 200 and cierre.json()["estado"] == "cerrada"
    assert _get(mundo, "/api/alertas/resumen").json()["cerrada"] == 1


# ───────────── Segunda carga y retiro ─────────────
def test_una_segunda_carga_no_duplica_notas(mundo):
    with mundo["motor"].connect() as cx:
        antes = cx.execute(select(func.count()).select_from(notas)).scalar()
        alertas_antes = cx.execute(select(func.count()).select_from(alertas_riesgo)).scalar()
    segunda = cargar_archivo(mundo["ruta_csv"], mundo["motor"])
    assert segunda["cargadas"] == 0 and segunda["repetidas"] == segunda["leidas"] == antes
    assert segunda["diferencias"] == []
    with mundo["motor"].connect() as cx:
        assert cx.execute(select(func.count()).select_from(notas)).scalar() == antes
        assert cx.execute(select(func.count()).select_from(alertas_riesgo)).scalar() == alertas_antes
    assert validar(mundo["motor"])["criticas"] == 0


def test_el_retiro_saca_al_estudiante_de_la_clasificacion_actual(mundo):
    lista = _get(mundo, "/api/estudiantes").json()
    n_antes = len(lista)
    retirado = next(e for e in lista if e["nivel"] == MEDIO)
    assert registrar(mundo["motor"], retirado["codigo"], "traslado", "Prueba de integración") is True
    assert registrar(mundo["motor"], retirado["codigo"], "traslado", "Prueba de integración") is False  # ya estaba
    resumen = calcular_riesgo(mundo["motor"], "registro de retiro")
    assert resumen["estudiantes"] == n_antes - 1
    despues = _get(mundo, "/api/estudiantes").json()
    assert len(despues) == n_antes - 1 and retirado["codigo"] not in {e["codigo"] for e in despues}
    assert sum(a["estudiantes"] for a in _get(mundo, "/api/aulas").json()) == n_antes - 1
    assert _get(mundo, f"/api/estudiantes/{retirado['codigo']}").status_code == 404
    assert _get(mundo, "/api/evolucion").json()[-1]["estudiantes"] == n_antes  # los meses pasados siguen contando al retirado (por diseño)
