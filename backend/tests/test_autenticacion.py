import base64
import json
import time

import pytest
from sqlalchemy import create_engine, insert, select

import backend_api
from etl import seguridad
from etl.cuentas import CUENTAS_DEMO, crear_usuario, es_base_de_practica, restablecer_password, sembrar_cuentas_demo
from etl.modelo_datos import cargas, crear_tablas, estudiantes, matriculas, usuarios

DOCENTE = next(c for c in CUENTAS_DEMO if c["rol"] == "docente")


def login(cliente, email, password):
    return cliente.post("/api/auth/login", json={"email": email, "password": password})


def test_login_correcto_devuelve_token_y_usuario(cliente):
    r = login(cliente, DOCENTE["email"], DOCENTE["password"])
    assert r.status_code == 200
    d = r.json()
    assert d["token"] and d["usuario"]["rol"] == "docente" and d["usuario"]["email"] == DOCENTE["email"]
    assert 1 <= len(d["usuario"]["grados"]) <= 2
    assert "password_hash" not in str(d)
    assert 7.9 * 3600 < d["vence"] - time.time() <= 8 * 3600


def test_login_no_distingue_correo_inexistente_de_clave_mala(cliente):
    mala = login(cliente, DOCENTE["email"], "otra-clave-equivocada")
    inexistente = login(cliente, "nadie@demo.sia-t", "otra-clave-equivocada")
    assert mala.status_code == inexistente.status_code == 401
    assert mala.json() == inexistente.json() == {"detail": "Correo o contraseña incorrectos"}


def test_yo_y_salir(cliente, cabeceras):
    r = cliente.get("/api/auth/yo", headers=cabeceras["direccion"])
    assert r.status_code == 200 and r.json()["rol"] == "direccion"
    assert cliente.post("/api/auth/salir", headers=cabeceras["direccion"]).status_code == 200


def test_rutas_exigen_token(cliente):
    rutas = ["/api/estudiantes", "/api/estudiantes/X", "/api/estudiantes/X/reporte.pdf", "/api/aulas", "/api/modelo", "/api/cargas", "/api/calidad", "/api/calidad/historial", "/api/clasificaciones", "/api/evolucion", "/api/formulario", "/api/exportar-csv", "/api/estado/detalle", "/api/auth/yo", "/api/aulas/exportar.csv"]
    for ruta in rutas:
        assert cliente.get(ruta).status_code == 401, ruta
    assert cliente.post("/api/aulas/evaluar").status_code == 401
    assert cliente.post("/api/evaluar", json={"nota_actual": 10}).status_code == 401
    assert cliente.post("/api/calidad/ejecutar").status_code == 401
    assert cliente.post("/api/auth/salir").status_code == 401


def test_rutas_publicas(cliente):
    assert cliente.get("/").status_code == 200
    r = cliente.get("/api/estado")
    assert r.status_code == 200
    d = r.json()
    assert d["demo"] is True and len(d["cuentas_demo"]) == 5
    assert "estudiantes" not in d and "notas" not in d  # nada de datos de estudiantes


def test_token_alterado_o_mal_formado(cliente, cabeceras):
    token = cabeceras["docente"]["Authorization"].split()[1]
    cuerpo, firma = token.split(".")
    for malo in (f"{cuerpo}.{firma[:-2]}xx", f"{cuerpo}x.{firma}", "basura", "a.b", "x"):
        r = cliente.get("/api/auth/yo", headers={"Authorization": f"Bearer {malo}"})
        assert r.status_code == 401, malo
    # Cambiar el usuario dentro del cuerpo sin la clave invalida la firma.
    datos = json.loads(base64.urlsafe_b64decode(cuerpo + "=" * (-len(cuerpo) % 4)))
    datos["sub"] = 1
    falso = base64.urlsafe_b64encode(json.dumps(datos).encode()).rstrip(b"=").decode()
    assert cliente.get("/api/auth/yo", headers={"Authorization": f"Bearer {falso}.{firma}"}).status_code == 401


def test_token_vencido(cliente):
    with backend_api.engine.connect() as cx:
        u = cx.execute(select(usuarios).where(usuarios.c.email == DOCENTE["email"])).mappings().first()
    vencido, _ = seguridad.crear_token(u["id"], u["password_hash"], vence=time.time() - 5)
    assert cliente.get("/api/auth/yo", headers={"Authorization": f"Bearer {vencido}"}).status_code == 401
    vigente, _ = seguridad.crear_token(u["id"], u["password_hash"])
    assert cliente.get("/api/auth/yo", headers={"Authorization": f"Bearer {vigente}"}).status_code == 200


def test_token_firmado_con_otra_clave_no_vale(cliente, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "otra-clave-distinta-9876543210")
    con_otra, _ = seguridad.crear_token(1, "x")
    monkeypatch.setenv("SECRET_KEY", "clave-solo-para-pruebas-0123456789")
    assert cliente.get("/api/auth/yo", headers={"Authorization": f"Bearer {con_otra}"}).status_code == 401


def test_limite_de_intentos(cliente):
    for _ in range(5):
        assert login(cliente, DOCENTE["email"], "clave-incorrecta-1").status_code == 401
    r = login(cliente, DOCENTE["email"], "clave-incorrecta-1")
    assert r.status_code == 429 and "retry-after" in r.headers
    # Aun con la clave correcta, mientras dure el bloqueo no entra.
    assert login(cliente, DOCENTE["email"], DOCENTE["password"]).status_code == 429
    # Otro correo desde la misma IP no está bloqueado.
    otra = next(c for c in CUENTAS_DEMO if c["rol"] == "direccion")
    assert login(cliente, otra["email"], otra["password"]).status_code == 200


def test_un_acierto_borra_los_fallos(cliente):
    for _ in range(4):
        login(cliente, DOCENTE["email"], "clave-incorrecta-1")
    assert login(cliente, DOCENTE["email"], DOCENTE["password"]).status_code == 200
    for _ in range(4):
        assert login(cliente, DOCENTE["email"], "clave-incorrecta-1").status_code == 401


def test_cambiar_la_clave_invalida_los_tokens(cliente):
    crear_usuario(backend_api.engine, "temporal@escuela.test", "Persona de prueba", "direccion", "clave-larga-0001")
    token = login(cliente, "temporal@escuela.test", "clave-larga-0001").json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    assert cliente.get("/api/auth/yo", headers=h).status_code == 200
    restablecer_password(backend_api.engine, "temporal@escuela.test", "clave-larga-0002")
    assert cliente.get("/api/auth/yo", headers=h).status_code == 401
    assert login(cliente, "temporal@escuela.test", "clave-larga-0002").status_code == 200


def test_hash_con_sal_y_minimo_de_largo():
    a, b = seguridad.hashear_password("una-clave-larga-1"), seguridad.hashear_password("una-clave-larga-1")
    assert a != b and a.startswith("scrypt$")
    assert seguridad.verificar_password("una-clave-larga-1", a) and not seguridad.verificar_password("otra", a)
    assert not seguridad.verificar_password("x", "formato-roto")
    with pytest.raises(ValueError):
        seguridad.validar_password("corta")
    with pytest.raises(ValueError):
        crear_usuario(backend_api.engine, "corta@escuela.test", "Persona", "docente", "corta", ["3° Primaria"])


def test_cors_no_es_abierto(cliente):
    r = cliente.options("/api/aulas", headers={"Origin": "https://sitio-malo.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in r.headers
    r = cliente.options("/api/aulas", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-credentials" not in r.headers


# ───── Cuentas de demostración: solo con base de práctica ─────
def _base_nueva(carpeta, tipos):
    motor = create_engine(f"sqlite:///{carpeta / 'x.db'}")
    crear_tablas(motor)
    with motor.begin() as cx:
        e = cx.execute(insert(estudiantes).values(codigo="P-0001", nombres="Ficticio")).inserted_primary_key[0]
        cx.execute(insert(matriculas).values(estudiante_id=e, anio=2026, nivel_educativo="primaria", grado="3° Primaria"))
        for t in tipos:
            cx.execute(insert(cargas).values(archivo="x.csv", tipo_datos=t, filas_origen=1, notas_leidas=1, notas_cargadas=1, notas_repetidas=0, notas_rechazadas=0))
    return motor


def test_demo_se_crean_con_base_de_practica(tmp_path):
    motor = _base_nueva(tmp_path, ["practica"])
    assert es_base_de_practica(motor)
    assert sembrar_cuentas_demo(motor) == 5
    assert sembrar_cuentas_demo(motor) == 0  # idempotente


@pytest.mark.parametrize("tipos", [["reales"], ["practica", "reales"], ["reales", "practica"], []])
def test_demo_no_se_crean_con_base_real_o_vacia(tmp_path, tipos):
    motor = _base_nueva(tmp_path, tipos)
    assert not es_base_de_practica(motor)
    assert sembrar_cuentas_demo(motor) == 0
    with motor.connect() as cx:
        assert cx.execute(select(usuarios)).first() is None


def test_demo_se_borran_si_la_base_deja_de_ser_de_practica(tmp_path):
    motor = _base_nueva(tmp_path, ["practica"])
    sembrar_cuentas_demo(motor)
    with motor.begin() as cx:
        cx.execute(insert(cargas).values(archivo="real.xlsx", tipo_datos="reales", filas_origen=1, notas_leidas=1, notas_cargadas=1, notas_repetidas=0, notas_rechazadas=0))
    assert sembrar_cuentas_demo(motor) == 0
    with motor.connect() as cx:
        assert cx.execute(select(usuarios)).first() is None


def test_demo_no_inicia_sesion_si_la_base_ya_no_es_de_practica(cliente, monkeypatch):
    monkeypatch.setattr(backend_api, "es_base_de_practica", lambda _e: False)
    assert login(cliente, DOCENTE["email"], DOCENTE["password"]).status_code == 401
    assert cliente.get("/api/estado").json()["demo"] is False
