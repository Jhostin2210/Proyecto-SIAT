"""Matriz de acceso: cada rol contra cada endpoint, y el recorte por aula del docente."""

import csv
import io

import pytest

ROLES = ["docente", "coordinacion", "psicologia", "direccion", "administrador"]
TODOS = set(ROLES)
VEN_FICHAS = {"docente", "coordinacion", "psicologia", "direccion"}
EVALUAN = {"docente", "coordinacion", "psicologia"}
GESTIONAN_AULA = {"docente", "coordinacion"}
VEN_DATOS = {"coordinacion", "direccion", "administrador"}
ADMIN = {"administrador"}

EVALUACION = {"nota_actual": 12, "nota_anterior": 14, "perfil": {}}


@pytest.fixture(scope="module")
def mundo(cliente, cabeceras):
    """Estudiantes propios y ajenos del docente de demostración."""
    todos = cliente.get("/api/estudiantes", headers=cabeceras["coordinacion"]).json()
    grados = cliente.get("/api/auth/yo", headers=cabeceras["docente"]).json()["grados"]
    propios = [e for e in todos if e["grado"] in grados]
    ajenos = [e for e in todos if e["grado"] not in grados]
    assert propios and ajenos
    return {"todos": todos, "grados": grados, "propio": propios[0], "ajeno": ajenos[0], "propios": propios, "ajenos": ajenos}


def casos(mundo):
    p, a = mundo["propio"]["codigo"], mundo["ajeno"]["codigo"]
    g = mundo["grados"][0]
    return [
        # (método, ruta, cuerpo, roles que reciben 200)
        ("GET", "/api/estado/detalle", None, TODOS),
        ("GET", "/api/estudiantes", None, VEN_FICHAS),
        ("GET", f"/api/estudiantes/{p}", None, VEN_FICHAS),
        ("GET", f"/api/estudiantes/{p}/reporte.pdf", None, VEN_FICHAS),
        ("GET", f"/api/estudiantes/{a}", None, VEN_FICHAS - {"docente"}),
        ("GET", f"/api/estudiantes/{a}/reporte.pdf", None, VEN_FICHAS - {"docente"}),
        ("GET", "/api/aulas", None, TODOS),
        ("GET", "/api/evolucion", None, TODOS),
        ("POST", "/api/aulas/evaluar", None, GESTIONAN_AULA),
        ("POST", f"/api/aulas/evaluar?grado={g}", None, GESTIONAN_AULA),
        ("GET", "/api/aulas/exportar.csv", None, GESTIONAN_AULA),
        ("GET", f"/api/aulas/exportar.csv?grado={g}", None, GESTIONAN_AULA),
        ("GET", "/api/formulario", None, EVALUAN),
        ("POST", "/api/evaluar", EVALUACION, EVALUAN),
        ("GET", "/api/modelo", None, TODOS),
        ("GET", "/api/cargas", None, VEN_DATOS),
        ("GET", "/api/calidad", None, VEN_DATOS),
        ("GET", "/api/calidad/historial", None, VEN_DATOS),
        ("GET", "/api/clasificaciones", None, VEN_DATOS),
        ("POST", "/api/calidad/ejecutar", None, ADMIN),
        ("GET", "/api/exportar-csv", None, ADMIN),
    ]


def test_matriz_completa(cliente, cabeceras, mundo):
    fallos = []
    for metodo, ruta, cuerpo, permitidos in casos(mundo):
        for rol in ROLES:
            r = cliente.request(metodo, ruta, json=cuerpo, headers=cabeceras[rol])
            esperado = 200 if rol in permitidos else 403
            if r.status_code != esperado:
                fallos.append(f"{rol} {metodo} {ruta}: {r.status_code} (esperado {esperado})")
    assert not fallos, "\n".join(fallos)


def test_docente_ve_solo_sus_grados_en_listas(cliente, cabeceras, mundo):
    h = cabeceras["docente"]
    lista = cliente.get("/api/estudiantes", headers=h).json()
    assert lista and {e["grado"] for e in lista} <= set(mundo["grados"])
    assert len(lista) == len(mundo["propios"]) < len(mundo["todos"])
    # Pedir otro grado por el filtro no abre nada.
    assert cliente.get("/api/estudiantes", params={"grado": mundo["ajeno"]["grado"]}, headers=h).json() == []
    aulas = cliente.get("/api/aulas", headers=h).json()
    assert {a["grado"] for a in aulas} == set(mundo["grados"])
    evo = cliente.get("/api/evolucion", headers=h).json()
    assert evo and all({a["grado"] for a in p["aulas"]} <= set(mundo["grados"]) for p in evo)
    for p in evo:
        assert p["estudiantes"] == sum(a["estudiantes"] for a in p["aulas"])


def test_docente_ficha_y_pdf_ajenos_son_403_y_propios_200(cliente, cabeceras, mundo):
    h = cabeceras["docente"]
    a, p = mundo["ajeno"]["codigo"], mundo["propio"]["codigo"]
    assert cliente.get(f"/api/estudiantes/{a}", headers=h).status_code == 403
    assert cliente.get(f"/api/estudiantes/{a}/reporte.pdf", headers=h).status_code == 403
    assert cliente.get(f"/api/estudiantes/NO-EXISTE", headers=h).status_code == 403  # no revela qué códigos hay
    r = cliente.get(f"/api/estudiantes/{p}/reporte.pdf", headers=h)
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert cliente.get(f"/api/estudiantes/{p}", headers=h).json()["perfil"]  # su propia ficha trae el perfil
    assert cliente.get("/api/estudiantes/NO-EXISTE", headers=cabeceras["coordinacion"]).status_code == 404


def test_docente_csv_y_evaluar_aula_solo_con_sus_aulas(cliente, cabeceras, mundo):
    h = cabeceras["docente"]
    ajeno = mundo["ajeno"]["grado"]
    assert cliente.get("/api/aulas/exportar.csv", params={"grado": ajeno}, headers=h).status_code == 403
    assert cliente.post("/api/aulas/evaluar", params={"grado": ajeno}, headers=h).status_code == 403
    filas = list(csv.reader(io.StringIO(cliente.get("/api/aulas/exportar.csv", headers=h).content.decode("utf-8-sig"))))
    assert len(filas) - 1 == len(mundo["propios"])
    assert {f[2] for f in filas[1:]} <= set(mundo["grados"])
    r = cliente.post("/api/aulas/evaluar", headers=h).json()
    assert r["evaluados"] == len(mundo["propios"]) and {e["grado"] for e in r["estudiantes"]} <= set(mundo["grados"])
    # Coordinación sí exporta todo.
    todo = list(csv.reader(io.StringIO(cliente.get("/api/aulas/exportar.csv", headers=cabeceras["coordinacion"]).content.decode("utf-8-sig"))))
    assert len(todo) - 1 == len(mundo["todos"])


def test_administrador_no_ve_fichas_pero_si_resumen(cliente, cabeceras, mundo):
    h = cabeceras["administrador"]
    assert cliente.get("/api/estudiantes", headers=h).status_code == 403
    assert cliente.get(f"/api/estudiantes/{mundo['propio']['codigo']}", headers=h).status_code == 403
    aulas = cliente.get("/api/aulas", headers=h).json()
    assert sum(a["estudiantes"] for a in aulas) == len(mundo["todos"])
    assert "nombre" not in str(aulas) and "codigo" not in str(aulas)
    assert cliente.get("/api/evolucion", headers=h).status_code == 200


def test_roles_sin_datos_no_ven_cargas_ni_clasificaciones(cliente, cabeceras):
    for rol in ("docente", "psicologia"):
        for ruta in ("/api/cargas", "/api/calidad", "/api/calidad/historial", "/api/clasificaciones"):
            assert cliente.get(ruta, headers=cabeceras[rol]).status_code == 403


def test_coordinacion_y_direccion_solo_leen_datos(cliente, cabeceras):
    for rol in ("coordinacion", "direccion"):
        assert cliente.post("/api/calidad/ejecutar", headers=cabeceras[rol]).status_code == 403
        assert cliente.get("/api/exportar-csv", headers=cabeceras[rol]).status_code == 403


def test_estado_detalle_para_cualquier_rol_y_demo_sin_datos_personales(cliente, cabeceras):
    d = cliente.get("/api/estado/detalle", headers=cabeceras["docente"]).json()
    assert d["tipo_datos"] == "practica" and "nivel_de_riesgo" in d
