"""Versión del colegio: conexión por DATABASE_URL, migración SQLite -> PostgreSQL y arranque con base real.
Todo con bases de práctica temporales: nunca la base real ni backend/data/privado."""

import os

import pytest
from sqlalchemy import create_engine, func, inspect, insert, select, update

import backend_api
from etl import migrar_a_postgres as mig
from etl.cargar_notas import cargar_archivo
from etl.cuentas import crear_usuario
from etl.database import normalizar_database_url, url_enmascarada
from etl.hora import ahora
from etl.modelo_datos import alertas_riesgo, avisos_correo, cargas, estudiantes, notas, seguimientos, usuarios

# ---------- Conexión por URL (función pura) ----------


def test_postgres_se_normaliza_a_psycopg2():
    assert normalizar_database_url("postgres://u:p@h/db").startswith("postgresql+psycopg2://u:p@h/db")
    assert normalizar_database_url("postgresql://u:p@h/db").startswith("postgresql+psycopg2://")


def test_sslmode_segun_el_host():
    assert normalizar_database_url("postgres://u:p@dpg-abc-a.oregon-postgres.render.com/db").endswith("sslmode=require")
    assert "sslmode" not in normalizar_database_url("postgres://u:p@dpg-abc-a/db")  # URL interna de Render
    assert "sslmode" not in normalizar_database_url("postgresql://u:p@localhost:5432/db")
    assert "sslmode" not in normalizar_database_url("postgresql://u:p@127.0.0.1/db")
    # si la URL ya trae sslmode, se respeta
    assert normalizar_database_url("postgres://u:p@x.render.com/db?sslmode=disable").endswith("sslmode=disable")


def test_la_contrasena_se_enmascara():
    assert "secreta" not in url_enmascarada("postgresql://u:secreta@h.render.com/db")


# ---------- Migración (SQLite de práctica -> SQLite de práctica) ----------


@pytest.fixture()
def origen(tmp_path):
    e = create_engine(f"sqlite:///{tmp_path / 'origen.db'}")
    cargar_archivo(backend_api.DATOS_PRACTICA, e)
    crear_usuario(e, "alguien@ejemplo.invalid", "Cuenta de práctica", "coordinacion", "clave-de-practica-1")
    with e.begin() as cx:
        cx.execute(insert(avisos_correo).values(para="x@ejemplo.invalid", asunto="a", cuerpo="b", creado=ahora(), modo="prueba", enviado=False))
    return e


@pytest.fixture()
def destino(tmp_path):
    return create_engine(f"sqlite:///{tmp_path / 'destino.db'}")


def _n(e, t):
    with e.connect() as cx:
        return cx.execute(select(func.count()).select_from(t)).scalar()


def test_copia_conserva_conteos_e_ids(origen, destino, capsys):
    assert mig.migrar(origen, destino) is True
    assert _n(destino, estudiantes) == _n(origen, estudiantes) > 0
    assert _n(destino, notas) == _n(origen, notas) > 0
    consulta = select(estudiantes.c.id, estudiantes.c.codigo).order_by(estudiantes.c.id)
    with origen.connect() as a, destino.connect() as b:
        assert a.execute(consulta).all() == b.execute(consulta).all()
    salida = capsys.readouterr().out
    assert "CORRECTA" in salida and "alguien@ejemplo.invalid" not in salida


def test_no_copia_usuarios_ni_avisos(origen, destino):
    mig.migrar(origen, destino)
    assert _n(origen, usuarios) == 1 and _n(destino, usuarios) == 0
    assert _n(origen, avisos_correo) == 1 and _n(destino, avisos_correo) == 0


def test_alertas_y_seguimientos_pierden_la_referencia_a_usuarios(origen, destino):
    from etl.alertas import generar_alertas

    generar_alertas(origen)
    with origen.begin() as cx:
        uid = cx.execute(select(usuarios.c.id)).scalar()
        aid = cx.execute(select(alertas_riesgo.c.id).limit(1)).scalar()
        if aid is None:
            pytest.skip("la base de práctica no generó alertas")
        cx.execute(update(alertas_riesgo).where(alertas_riesgo.c.id == aid).values(cerrada_por=uid))
        cx.execute(insert(seguimientos).values(alerta_id=aid, usuario_id=uid, fecha=ahora(), tipo="otro", detalle="x"))
    mig.migrar(origen, destino)
    with destino.connect() as cx:
        assert cx.execute(select(func.count()).select_from(alertas_riesgo).where(alertas_riesgo.c.cerrada_por.is_not(None))).scalar() == 0
        assert cx.execute(select(func.count()).select_from(seguimientos).where(seguimientos.c.usuario_id.is_not(None))).scalar() == 0
    assert _n(destino, seguimientos) == 1


def test_destino_con_datos_aborta_sin_reemplazar(origen, destino):
    mig.migrar(origen, destino)
    antes = _n(destino, notas)
    with pytest.raises(mig.MigracionError, match="ya tiene datos"):
        mig.migrar(origen, destino)
    assert _n(destino, notas) == antes


def test_reemplazar_pide_confirmacion(origen, destino):
    mig.migrar(origen, destino)
    with destino.begin() as cx:
        cx.execute(insert(estudiantes).values(codigo="E-9999", nombres="Extra"))
    with pytest.raises(mig.MigracionError, match="Confirmación"):
        mig.migrar(origen, destino, reemplazar=True, confirmar=lambda _: "si")
    assert _n(destino, estudiantes) == _n(origen, estudiantes) + 1
    assert mig.migrar(origen, destino, reemplazar=True, confirmar=lambda _: "REEMPLAZAR") is True
    assert _n(destino, estudiantes) == _n(origen, estudiantes)


def test_verificar_solo_detecta_diferencias(origen, destino, capsys):
    mig.migrar(origen, destino)
    assert mig.migrar(origen, destino, verificar_solo=True) is True
    with destino.begin() as cx:
        cx.execute(insert(estudiantes).values(codigo="E-9998", nombres="Extra"))
    assert mig.migrar(origen, destino, verificar_solo=True) is False
    assert "DIFIERE" in capsys.readouterr().out


def test_origen_inexistente():
    with pytest.raises(mig.MigracionError):
        mig.motor_origen("no-existe.db")


def test_tabla_critica_ausente_aborta(tmp_path, destino):
    vacio = create_engine(f"sqlite:///{tmp_path / 'vacio.db'}")
    with vacio.begin() as cx:
        cx.exec_driver_sql("CREATE TABLE cosas (id INTEGER)")
    with pytest.raises(mig.MigracionError, match="crítica"):
        mig.migrar(vacio, destino)


def test_env_sin_database_url(tmp_path):
    f = tmp_path / "x.env"
    f.write_text("OTRA=1\n", encoding="utf-8")
    with pytest.raises(mig.MigracionError, match="DATABASE_URL"):
        mig.motor_destino(str(f))


@pytest.mark.skipif(not os.getenv("PG_PRUEBA_URL"), reason="sin PG_PRUEBA_URL (PostgreSQL de práctica)")
def test_migracion_contra_postgres_real(origen):
    destino = create_engine(normalizar_database_url(os.environ["PG_PRUEBA_URL"]))
    if "estudiantes" in inspect(destino).get_table_names():
        mig.vaciar_destino(destino)
    assert mig.migrar(origen, destino, reemplazar=True, confirmar=lambda _: "REEMPLAZAR") is True
    with destino.begin() as cx:  # las secuencias quedaron después del mayor id
        cx.execute(insert(estudiantes).values(codigo="E-SEQ", nombres="Prueba"))


# ---------- Arranque con base real ----------


@pytest.fixture()
def base_real(tmp_path, monkeypatch):
    e = create_engine(f"sqlite:///{tmp_path / 'real.db'}", connect_args={"check_same_thread": False})
    cargar_archivo(backend_api.DATOS_PRACTICA, e)
    with e.begin() as cx:  # se hace pasar por una carga real (los datos siguen siendo ficticios)
        cx.execute(update(cargas).values(tipo_datos="reales"))
    monkeypatch.setattr(backend_api, "engine", e)
    return e


def test_base_real_sin_cuentas_demo_y_estado_sin_demo(base_real):
    backend_api.preparar_base()
    assert _n(base_real, usuarios) == 0
    estado = backend_api.estado_publico()
    assert estado["demo"] is False and estado["cuentas_demo"] == []


def test_base_vacia_no_carga_practica_si_se_desactiva(tmp_path, monkeypatch):
    e = create_engine(f"sqlite:///{tmp_path / 'vacia.db'}", connect_args={"check_same_thread": False})
    monkeypatch.setattr(backend_api, "engine", e)
    monkeypatch.setenv("CARGAR_DATOS_PRACTICA", "false")
    backend_api.preparar_base()
    assert _n(e, estudiantes) == 0 and _n(e, usuarios) == 0
