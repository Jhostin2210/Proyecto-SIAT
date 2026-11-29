"""Alertas de riesgo alto, seguimiento y avisos por correo (paquete 1.4.1; pruebas del paquete 1.6.1).
Todo corre con bases de práctica temporales: nunca con la base local del equipo ni con backend/data/privado."""

import os
import re
import smtplib
import tempfile

import pytest
from sqlalchemy import create_engine, delete, func, insert, select

import backend_api
from etl.alertas import generar_alertas
from etl.cargar_notas import cargar_archivo
from etl.cuentas import sembrar_cuentas_demo
from etl.hora import ahora
from etl.modelo_datos import alertas_riesgo, avisos_correo, estudiantes, retiros, seguimientos

ROLES = ["docente", "coordinacion", "psicologia", "direccion", "administrador"]
VEN_FICHAS = {"docente", "coordinacion", "psicologia", "direccion"}
SEGUIMIENTO = {"docente", "coordinacion", "psicologia"}
VEN_AVISOS = {"administrador", "coordinacion"}
GENERAN = {"coordinacion", "administrador"}
MOTIVO = "Se resolvió con el apoderado"


def _contar(engine, tabla):
    with engine.connect() as cx:
        return cx.execute(select(func.count()).select_from(tabla)).scalar()


def _alertas(cliente, cabeceras, rol="coordinacion", **params):
    r = cliente.get("/api/alertas", params=params, headers=cabeceras[rol])
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def mundo(cliente, cabeceras):
    """Alertas propias y ajenas del docente de demostración (solo las abiertas)."""
    grados = cliente.get("/api/auth/yo", headers=cabeceras["docente"]).json()["grados"]
    todas = _alertas(cliente, cabeceras)
    abiertas = [a for a in todas if a["estado"] != "cerrada"]
    propias = [a for a in abiertas if a["grado"] in grados]
    ajenas = [a for a in abiertas if a["grado"] not in grados]
    assert len(propias) >= 3 and len(ajenas) >= 6, "la base de práctica debe tener alertas en varias aulas"
    return {"grados": grados, "todas": todas, "propias": propias, "ajenas": ajenas}


@pytest.fixture()
def base_aislada():
    """Base de práctica nueva, solo para esta prueba, con las cuentas de demostración."""
    carpeta = tempfile.mkdtemp(prefix="siat-alertas-")
    motor = create_engine("sqlite:///" + os.path.join(carpeta, "practica.db"), connect_args={"check_same_thread": False})
    cargar_archivo(backend_api.DATOS_PRACTICA, motor)
    sembrar_cuentas_demo(motor)
    yield motor
    motor.dispose()


def _regenerar(motor):
    """Borra las alertas y los avisos y las vuelve a generar (como si el estudiante acabara de entrar en riesgo alto)."""
    with motor.begin() as cx:
        cx.execute(delete(avisos_correo))
        cx.execute(delete(alertas_riesgo))
    return generar_alertas(motor)


# ───────────────────────── Generación ─────────────────────────
def test_generacion_idempotente(cliente):
    antes = _contar(backend_api.engine, alertas_riesgo)
    assert antes > 0
    assert generar_alertas(backend_api.engine)["creadas"] == 0
    assert generar_alertas(backend_api.engine)["creadas"] == 0
    assert _contar(backend_api.engine, alertas_riesgo) == antes


def test_solo_riesgo_alto_y_uno_por_estudiante(cliente, cabeceras, mundo):
    alumnos = cliente.get("/api/estudiantes", headers=cabeceras["coordinacion"]).json()
    altos = {e["codigo"] for e in alumnos if e["nivel"] == "Riesgo alto"}
    de_alertas = [a["codigo"] for a in mundo["todas"]]
    assert altos and set(de_alertas) == altos
    assert len(de_alertas) == len(set(de_alertas))  # una sola alerta por estudiante en el periodo actual
    assert {a["nivel"] for a in mundo["todas"]} == {"Riesgo alto"}
    assert {a["estado"] for a in mundo["todas"]} <= {"nueva", "en_seguimiento", "cerrada"}


def test_respeta_retirados(base_aislada):
    motor = base_aislada
    with motor.connect() as cx:
        ids = list(cx.execute(select(alertas_riesgo.c.estudiante_id)).scalars())
    assert len(ids) >= 2
    retirado = ids[0]
    with motor.begin() as cx:
        cx.execute(insert(retiros).values(estudiante_id=retirado, motivo="traslado", confirmado_por="Prueba", fecha=ahora()))
    resumen = _regenerar(motor)
    with motor.connect() as cx:
        despues = set(cx.execute(select(alertas_riesgo.c.estudiante_id)).scalars())
    assert retirado not in despues and despues == set(ids) - {retirado}
    assert resumen["creadas"] == len(ids) - 1


def test_alerta_abierta_que_ya_no_esta_en_riesgo_alto_no_se_cierra_sola(cliente, cabeceras):
    alumnos = cliente.get("/api/estudiantes", headers=cabeceras["coordinacion"]).json()
    no_alto = next(e for e in alumnos if e["nivel"] != "Riesgo alto")
    with backend_api.engine.begin() as cx:
        est_id = cx.execute(select(estudiantes.c.id).where(estudiantes.c.codigo == no_alto["codigo"])).scalar()
        alerta_id = cx.execute(insert(alertas_riesgo).values(estudiante_id=est_id, periodo="1999-01", grado=no_alto["grado"], nivel="Riesgo alto", motivo="Prueba", creada=ahora(), estado="nueva")).inserted_primary_key[0]
    try:
        generar_alertas(backend_api.engine)  # volver a generar no la cierra
        a = next(x for x in _alertas(cliente, cabeceras) if x["id"] == alerta_id)
        assert a["estado"] == "nueva" and a["ya_no_en_riesgo_alto"] is True
        propias_altas = [x for x in _alertas(cliente, cabeceras) if x["id"] != alerta_id and x["estado"] != "cerrada"]
        assert propias_altas and not any(x["ya_no_en_riesgo_alto"] for x in propias_altas)
    finally:
        with backend_api.engine.begin() as cx:
            cx.execute(delete(alertas_riesgo).where(alertas_riesgo.c.id == alerta_id))


# ───────────────────────── Matriz de acceso ─────────────────────────
def test_matriz_de_lectura(cliente, cabeceras, mundo):
    propia = mundo["propias"][0]["id"]
    casos = [
        ("/api/alertas", VEN_FICHAS),
        ("/api/alertas?estado=nueva", VEN_FICHAS),
        ("/api/alertas/resumen", set(ROLES)),
        (f"/api/alertas/{propia}", VEN_FICHAS),
        ("/api/avisos-correo", VEN_AVISOS),
    ]
    fallos = []
    for ruta, permitidos in casos:
        for rol in ROLES:
            r = cliente.get(ruta, headers=cabeceras[rol])
            esperado = 200 if rol in permitidos else 403
            if r.status_code != esperado:
                fallos.append(f"{rol} GET {ruta}: {r.status_code} (esperado {esperado})")
    assert not fallos, "\n".join(fallos)
    for ruta in ("/api/alertas", "/api/alertas/resumen", f"/api/alertas/{propia}", "/api/avisos-correo"):
        assert cliente.get(ruta).status_code == 401  # sin sesión


def test_matriz_de_escritura(cliente, cabeceras, mundo):
    ajena = mundo["ajenas"]
    cuerpo = {"tipo": "otro", "detalle": "Prueba de acceso"}
    fallos = []
    # Seguimiento: docente (propia), coordinación y psicología; dirección y administrador, no.
    for rol in ROLES:
        alerta = mundo["propias"][0]["id"] if rol == "docente" else ajena[0]["id"]
        r = cliente.post(f"/api/alertas/{alerta}/seguimientos", json=cuerpo, headers=cabeceras[rol])
        esperado = 200 if rol in SEGUIMIENTO else 403
        if r.status_code != esperado:
            fallos.append(f"{rol} POST seguimientos: {r.status_code} (esperado {esperado})")
    # Cerrar: cada rol permitido con una alerta distinta, para no cerrar dos veces la misma.
    gastadas = iter([ajena[-2], ajena[-3]])
    for rol in ROLES:
        alerta = mundo["propias"][1]["id"] if rol == "docente" else (next(gastadas) if rol in SEGUIMIENTO else ajena[0])["id"]
        r = cliente.post(f"/api/alertas/{alerta}/cerrar", json={"motivo": MOTIVO}, headers=cabeceras[rol])
        esperado = 200 if rol in SEGUIMIENTO else 403
        if r.status_code != esperado:
            fallos.append(f"{rol} POST cerrar: {r.status_code} (esperado {esperado})")
    # Generar: coordinación y administrador.
    for rol in ROLES:
        r = cliente.post("/api/alertas/generar", headers=cabeceras[rol])
        esperado = 200 if rol in GENERAN else 403
        if r.status_code != esperado:
            fallos.append(f"{rol} POST generar: {r.status_code} (esperado {esperado})")
    assert not fallos, "\n".join(fallos)
    assert cliente.post("/api/alertas/generar").status_code == 401


def test_docente_solo_ve_las_alertas_de_sus_aulas(cliente, cabeceras):
    mias = _alertas(cliente, cabeceras, "docente")
    todas = _alertas(cliente, cabeceras)
    grados = cliente.get("/api/auth/yo", headers=cabeceras["docente"]).json()["grados"]
    assert mias and {a["grado"] for a in mias} <= set(grados) and len(mias) < len(todas)
    assert {a["id"] for a in mias} == {a["id"] for a in todas if a["grado"] in grados}
    ajeno = next(a for a in todas if a["grado"] not in grados)
    assert _alertas(cliente, cabeceras, "docente", grado=ajeno["grado"]) == []  # pedir otra aula por el filtro no abre nada
    h = cabeceras["docente"]
    assert cliente.get(f"/api/alertas/{ajeno['id']}", headers=h).status_code == 403
    assert cliente.get("/api/alertas/999999", headers=h).status_code == 403  # no revela qué números existen
    assert cliente.get("/api/alertas/999999", headers=cabeceras["coordinacion"]).status_code == 404
    assert cliente.post(f"/api/alertas/{ajeno['id']}/seguimientos", json={"tipo": "otro", "detalle": "x"}, headers=h).status_code == 403
    assert cliente.post(f"/api/alertas/{ajeno['id']}/cerrar", json={"motivo": MOTIVO}, headers=h).status_code == 403
    resumen_doc = cliente.get("/api/alertas/resumen", headers=h).json()
    resumen_coo = cliente.get("/api/alertas/resumen", headers=cabeceras["coordinacion"]).json()
    assert resumen_doc["total"] == len(mias) < resumen_coo["total"] == len(todas)


def test_administrador_solo_recibe_conteos(cliente, cabeceras):
    r = cliente.get("/api/alertas/resumen", headers=cabeceras["administrador"]).json()
    assert set(r) >= {"nueva", "en_seguimiento", "cerrada", "abiertas", "total"}
    assert "codigo" not in str(r) and "nombre" not in str(r)
    assert cliente.get("/api/alertas", headers=cabeceras["administrador"]).status_code == 403


def test_ficha_incluye_alertas_con_las_reglas_de_acceso_de_la_ficha(cliente, cabeceras, mundo):
    a = mundo["propias"][-1]
    ficha = cliente.get(f"/api/estudiantes/{a['codigo']}", headers=cabeceras["docente"]).json()
    assert [x["id"] for x in ficha["alertas"]] == [a["id"]] and "seguimientos" in ficha["alertas"][0]
    ajeno = mundo["ajenas"][-1]
    assert cliente.get(f"/api/estudiantes/{ajeno['codigo']}", headers=cabeceras["docente"]).status_code == 403
    assert cliente.get(f"/api/estudiantes/{ajeno['codigo']}", headers=cabeceras["administrador"]).status_code == 403
    assert cliente.get(f"/api/estudiantes/{ajeno['codigo']}", headers=cabeceras["psicologia"]).json()["alertas"][0]["id"] == ajeno["id"]


# ───────────────────────── Seguimiento y cierre ─────────────────────────
def test_seguimiento_pasa_la_alerta_a_en_seguimiento(cliente, cabeceras, mundo):
    nueva = mundo["ajenas"][1]
    assert nueva["estado"] == "nueva" and nueva["n_seguimientos"] == 0
    h = cabeceras["psicologia"]
    r = cliente.post(f"/api/alertas/{nueva['id']}/seguimientos", json={"tipo": "entrevista_estudiante", "detalle": "  Conversación con el estudiante  ", "proxima_revision": "2026-12-05"}, headers=h)
    assert r.status_code == 200
    d = r.json()
    assert d["estado"] == "en_seguimiento" and d["n_seguimientos"] == 1 and d["proxima_revision"] == "2026-12-05"
    s = d["seguimientos"][0]
    assert s["tipo"] == "entrevista_estudiante" and s["detalle"] == "Conversación con el estudiante" and s["usuario_rol"] == "psicologia"
    # Un segundo seguimiento no cambia el estado y se suma a la línea de tiempo.
    d2 = cliente.post(f"/api/alertas/{nueva['id']}/seguimientos", json={"tipo": "reforzamiento", "detalle": "Reforzamiento semanal"}, headers=cabeceras["coordinacion"]).json()
    assert d2["estado"] == "en_seguimiento" and [x["tipo"] for x in d2["seguimientos"]] == ["entrevista_estudiante", "reforzamiento"]
    assert cliente.get(f"/api/alertas/{nueva['id']}", headers=cabeceras["direccion"]).json()["n_seguimientos"] == 2  # dirección lo ve, sin editar


def test_seguimiento_valida_los_datos(cliente, cabeceras, mundo):
    alerta = mundo["ajenas"][2]["id"]
    h = cabeceras["coordinacion"]
    url = f"/api/alertas/{alerta}/seguimientos"
    assert cliente.post(url, json={"tipo": "inventado", "detalle": "x"}, headers=h).status_code == 422
    assert cliente.post(url, json={"tipo": "otro", "detalle": ""}, headers=h).status_code == 422
    assert cliente.post(url, json={"tipo": "otro", "detalle": "   "}, headers=h).status_code == 422
    assert cliente.post(url, json={"tipo": "otro", "detalle": "x" * 1001}, headers=h).status_code == 422
    assert cliente.post(url, json={"tipo": "otro", "detalle": "x", "proxima_revision": "mañana"}, headers=h).status_code == 422
    assert cliente.post(url, json={"tipo": "otro", "detalle": "x" * 1000}, headers=h).status_code == 200


def test_cerrar_exige_motivo_y_cierra_una_sola_vez(cliente, cabeceras, mundo):
    alerta = mundo["ajenas"][3]["id"]
    h = cabeceras["coordinacion"]
    url = f"/api/alertas/{alerta}/cerrar"
    assert cliente.post(url, json={}, headers=h).status_code == 422
    assert cliente.post(url, json={"motivo": ""}, headers=h).status_code == 422
    assert cliente.post(url, json={"motivo": "   "}, headers=h).status_code == 422
    assert cliente.get(f"/api/alertas/{alerta}", headers=h).json()["estado"] != "cerrada"
    r = cliente.post(url, json={"motivo": MOTIVO}, headers=h)
    assert r.status_code == 200
    d = r.json()
    assert d["estado"] == "cerrada" and d["cierre_motivo"] == MOTIVO and d["cerrada_por"] == "Coordinación de demostración" and d["cerrada_en"]
    assert cliente.post(url, json={"motivo": MOTIVO}, headers=h).status_code == 409
    assert cliente.post(f"/api/alertas/{alerta}/seguimientos", json={"tipo": "otro", "detalle": "x"}, headers=h).status_code == 409
    assert alerta in {a["id"] for a in _alertas(cliente, cabeceras, estado="cerrada")}
    assert alerta not in {a["id"] for a in _alertas(cliente, cabeceras, estado="nueva")}
    assert cliente.get("/api/alertas", params={"estado": "otro"}, headers=h).status_code == 422


def test_docente_cierra_las_de_sus_aulas(cliente, cabeceras, mundo):
    h = cabeceras["docente"]
    abiertas = [a for a in _alertas(cliente, cabeceras, "docente") if a["estado"] != "cerrada"]
    alerta = abiertas[-1]["id"]
    assert cliente.post(f"/api/alertas/{alerta}/cerrar", json={"motivo": MOTIVO}, headers=h).json()["estado"] == "cerrada"
    resumen = cliente.get("/api/alertas/resumen", headers=h).json()
    assert resumen["cerrada"] >= 1 and resumen["abiertas"] == resumen["nueva"] + resumen["en_seguimiento"]


# ───────────────────────── Avisos por correo ─────────────────────────
def test_aviso_en_modo_prueba_sin_nombres(base_aislada, monkeypatch):
    monkeypatch.delenv("CORREO_MODO", raising=False)
    monkeypatch.delenv("URL_PAGINA", raising=False)
    motor = base_aislada
    resumen = _regenerar(motor)
    assert resumen["creadas"] > 0 and resumen["avisos"] == 1  # el único docente de demostración
    with motor.connect() as cx:
        avisos = [dict(f) for f in cx.execute(select(avisos_correo)).mappings()]
        nombres = [(n, a) for n, a in cx.execute(select(estudiantes.c.nombres, estudiantes.c.apellido))]
        codigos = list(cx.execute(select(estudiantes.c.codigo).select_from(estudiantes.join(alertas_riesgo, estudiantes.c.id == alertas_riesgo.c.estudiante_id))).scalars())
    a = avisos[0]
    assert a["modo"] == "prueba" and a["enviado"] is False and a["error"] is None and a["para"] == "docente@demo.sia-t"
    assert re.fullmatch(r"SIA-T: \d+ alertas? nuevas? de riesgo alto", a["asunto"])
    assert "https://proyecto-siat.vercel.app" in a["cuerpo"] and "Revise el sistema" in a["cuerpo"]
    assert re.search(r"Hay \d+ alertas? nuevas? de riesgo alto en \d+° (Primaria|Secundaria) \(códigos? [A-Z]-\d{4}", a["cuerpo"])
    for codigo in re.findall(r"[A-Z]-\d{4}", a["cuerpo"]):
        assert codigo in codigos
    # Privacidad: ningún nombre ni apellido de estudiante aparece en el correo.
    texto = (a["asunto"] + " " + a["cuerpo"]).lower()
    for nombres_, apellido in nombres:
        for palabra in (nombres_ + " " + (apellido or "")).split():
            assert not re.search(rf"\b{re.escape(palabra.lower())}\b", texto), palabra
    # Volver a generar no repite el aviso.
    assert generar_alertas(motor) == {"candidatas": resumen["candidatas"], "creadas": 0, "avisos": 0}
    assert _contar(motor, avisos_correo) == 1


def test_url_de_la_pagina_configurable(base_aislada, monkeypatch):
    monkeypatch.setenv("URL_PAGINA", "https://ejemplo.invalid/siat")
    _regenerar(base_aislada)
    with base_aislada.connect() as cx:
        assert "https://ejemplo.invalid/siat" in cx.execute(select(avisos_correo.c.cuerpo)).scalar()


class _SmtpSimulado:
    """Reemplaza a smtplib.SMTP: guarda lo que se enviaría y puede fallar a pedido."""

    enviados = []
    fallar = False

    def __init__(self, host, port, timeout=None):
        self.destino = (host, port)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self):
        pass

    def login(self, usuario, clave):
        if _SmtpSimulado.fallar:
            raise smtplib.SMTPAuthenticationError(535, b"Credenciales rechazadas")

    def send_message(self, mensaje):
        _SmtpSimulado.enviados.append((self.destino, mensaje["To"], mensaje["From"], mensaje["Subject"], mensaje.get_content()))


@pytest.fixture()
def smtp_real(monkeypatch):
    _SmtpSimulado.enviados, _SmtpSimulado.fallar = [], False
    monkeypatch.setenv("CORREO_MODO", "real")
    for variable, valor in {"SMTP_HOST": "smtp.invalid", "SMTP_PORT": "587", "SMTP_USUARIO": "usuario", "SMTP_CLAVE": "clave", "SMTP_REMITENTE": "siat@invalid"}.items():
        monkeypatch.setenv(variable, valor)
    monkeypatch.setattr(smtplib, "SMTP", _SmtpSimulado)
    return _SmtpSimulado


def test_modo_real_envia_por_smtp_y_lo_registra(base_aislada, smtp_real):
    _regenerar(base_aislada)
    assert len(smtp_real.enviados) == 1
    destino, para, remitente, asunto, cuerpo = smtp_real.enviados[0]
    assert destino == ("smtp.invalid", 587) and para == "docente@demo.sia-t" and remitente == "siat@invalid" and asunto.startswith("SIA-T:") and "Revise el sistema" in cuerpo
    with base_aislada.connect() as cx:
        fila = cx.execute(select(avisos_correo)).mappings().first()
    assert fila["modo"] == "real" and fila["enviado"] is True and fila["error"] is None


def test_modo_real_registra_el_error_si_falla_sin_romper_la_generacion(base_aislada, smtp_real):
    smtp_real.fallar = True
    resumen = _regenerar(base_aislada)
    assert resumen["creadas"] > 0 and resumen["avisos"] == 1  # las alertas se crearon igual
    with base_aislada.connect() as cx:
        fila = cx.execute(select(avisos_correo)).mappings().first()
    assert fila["modo"] == "real" and fila["enviado"] is False and "SMTPAuthenticationError" in fila["error"]
    assert smtp_real.enviados == []


def test_modo_real_sin_variables_smtp_registra_el_error(base_aislada, smtp_real, monkeypatch):
    monkeypatch.delenv("SMTP_HOST")
    _regenerar(base_aislada)
    with base_aislada.connect() as cx:
        fila = cx.execute(select(avisos_correo)).mappings().first()
    assert fila["enviado"] is False and "SMTP_HOST" in fila["error"] and smtp_real.enviados == []


def test_bandeja_de_avisos_en_la_api(cliente, cabeceras):
    for rol in ("administrador", "coordinacion"):
        r = cliente.get("/api/avisos-correo", headers=cabeceras[rol]).json()
        assert r["modo_actual"] == "prueba" and r["avisos"], "la demostración debe traer avisos de práctica"
        a = r["avisos"][0]
        assert {"para", "asunto", "creado", "modo", "enviado", "error"} <= set(a)
        assert all(x["modo"] == "prueba" and x["enviado"] is False for x in r["avisos"])
    # Ningún nombre de estudiante en la bandeja de la base de la demostración.
    nombres = {e["nombre"] for e in cliente.get("/api/estudiantes", headers=cabeceras["coordinacion"]).json()}
    cuerpos = " ".join(x["cuerpo"] + x["asunto"] for x in cliente.get("/api/avisos-correo", headers=cabeceras["administrador"]).json()["avisos"])
    assert not any(n in cuerpos for n in nombres)


def test_falla_al_generar_no_interrumpe_la_clasificacion(base_aislada, monkeypatch):
    import etl.alertas as alertas
    import etl.riesgo as riesgo

    def romper(*a, **k):
        raise RuntimeError("falla simulada")

    monkeypatch.setattr(alertas, "generar_alertas", romper)
    resumen = riesgo.calcular_riesgo(base_aislada, "prueba")
    assert resumen["estudiantes"] > 0  # la clasificación terminó y quedó guardada
    assert _contar(base_aislada, seguimientos) == 0
