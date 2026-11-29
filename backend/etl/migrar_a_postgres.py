"""
SIA-T: migra la base SQLite con datos reales a PostgreSQL (versión del colegio, base gratuita de Render).

Uso, desde la carpeta backend:

    python -m etl.migrar_a_postgres --origen data/privado/sia_t_reales.db --env data/privado/colegio.env
    python -m etl.migrar_a_postgres --origen data/privado/sia_t_reales.db --env data/privado/colegio.env --verificar-solo
    python -m etl.migrar_a_postgres --origen data/privado/sia_t_reales.db --env data/privado/colegio.env --reemplazar

La DATABASE_URL se lee del archivo --env (por defecto data/privado/colegio.env) sin cargarla al entorno.
Solo se imprimen conteos y nombres de tablas: nunca contenidos, contraseñas ni la URL completa.

Qué NO se copia: usuarios, usuario_grados (las cuentas reales se crean después con `etl.crear_usuario`) y
avisos_correo. En alertas_riesgo y seguimientos se deja vacía la referencia a la persona que actuó.
"""

import argparse
import os
import sqlite3
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import dotenv_values
from sqlalchemy import create_engine, delete, func, inspect, insert, select, text

from etl.database import normalizar_database_url, url_enmascarada
from etl.modelo_datos import crear_tablas, metadata

LOTE = 1000
OMITIDAS = {"usuarios", "usuario_grados", "avisos_correo"}
# Columnas que apuntan a cuentas que no se copian: se dejan vacías.
ANULAR = {"alertas_riesgo": {"cerrada_por"}, "seguimientos": {"usuario_id"}}
CRITICAS = {"estudiantes", "notas"}
CLAVE = ["estudiantes", "notas", "competencias", "matriculas", "cargas", "retiros"]
ENV_POR_DEFECTO = os.path.join("data", "privado", "colegio.env")


class MigracionError(Exception):
    pass


def motor_origen(ruta: str):
    """Abre el SQLite de origen en modo solo lectura."""
    if not os.path.isfile(ruta):
        raise MigracionError(f"No se encontró la base de origen: {ruta}")
    uri = "file:" + os.path.abspath(ruta).replace("\\", "/") + "?mode=ro"
    return create_engine("sqlite://", creator=lambda: sqlite3.connect(uri, uri=True))


def motor_destino(env: str):
    if not os.path.isfile(env):
        raise MigracionError(f"No se encontró el archivo {env}. Debe tener una línea DATABASE_URL=...")
    url = (dotenv_values(env).get("DATABASE_URL") or "").strip()
    if not url:
        raise MigracionError(f"El archivo {env} no tiene DATABASE_URL.")
    url = normalizar_database_url(url)
    print(f"Destino: {url_enmascarada(url)}")
    return create_engine(url, pool_pre_ping=True)


def _tablas_a_copiar():
    return [t for t in metadata.sorted_tables if t.name not in OMITIDAS]


def _contar(engine, tabla) -> int:
    with engine.connect() as cx:
        return cx.execute(select(func.count()).select_from(tabla)).scalar() or 0


def destino_con_datos(destino) -> list[str]:
    existentes = set(inspect(destino).get_table_names())
    return [t.name for t in _tablas_a_copiar() if t.name in existentes and _contar(destino, t) > 0]


def vaciar_destino(destino) -> None:
    """Vacía las tablas en orden inverso de dependencias. Conserva las cuentas (usuarios) del destino."""
    with destino.begin() as cx:
        for t in reversed(metadata.sorted_tables):
            if t.name in ("usuarios", "usuario_grados"):
                continue
            cx.execute(delete(t))


def _columnas_comunes(origen_insp, tabla) -> list[str] | None:
    """Columnas que se copian. None si la tabla no puede copiarse (falta una columna obligatoria)."""
    del_origen = {c["name"] for c in origen_insp.get_columns(tabla.name)}
    anular = ANULAR.get(tabla.name, set())
    comunes = [c.name for c in tabla.columns if c.name in del_origen and c.name not in anular]
    sobran = sorted(del_origen - {c.name for c in tabla.columns})
    faltan = [c for c in tabla.columns if c.name not in del_origen and c.name not in anular]
    if sobran:
        print(f"  Aviso {tabla.name}: columnas del origen que el modelo no tiene (se ignoran): {', '.join(sobran)}")
    if faltan:
        print(f"  Aviso {tabla.name}: columnas del modelo que faltan en el origen: {', '.join(c.name for c in faltan)}")
    obligatorias = [c.name for c in faltan if not c.nullable and c.default is None and c.server_default is None and not c.primary_key]
    if obligatorias:
        print(f"  ERROR {tabla.name}: faltan columnas obligatorias en el origen: {', '.join(obligatorias)}")
        return None
    return comunes


def copiar(origen, destino) -> dict[str, int]:
    """Copia tabla por tabla, por lotes, una transacción por tabla. Devuelve las filas copiadas por tabla."""
    insp = inspect(origen)
    nombres_origen = set(insp.get_table_names())
    modelo = {t.name for t in metadata.sorted_tables}
    for extra in sorted(nombres_origen - modelo - {"sqlite_sequence"}):
        print(f"  Aviso: la tabla «{extra}» del origen no existe en el modelo; no se copia.")
    copiadas: dict[str, int] = {}
    for t in _tablas_a_copiar():
        if t.name not in nombres_origen:
            if t.name in CRITICAS:
                raise MigracionError(f"El origen no tiene la tabla crítica «{t.name}».")
            print(f"  Aviso: el origen no tiene la tabla «{t.name}»; se omite.")
            continue
        columnas = _columnas_comunes(insp, t)
        if columnas is None:
            if t.name in CRITICAS:
                raise MigracionError(f"No se puede copiar la tabla crítica «{t.name}».")
            continue
        total = 0
        with origen.connect() as lectura, destino.begin() as escritura:
            filas = lectura.execute(select(*[t.c[c] for c in columnas])).mappings()
            while True:
                lote = filas.fetchmany(LOTE)
                if not lote:
                    break
                escritura.execute(insert(t), [dict(f) for f in lote])
                total += len(lote)
        copiadas[t.name] = total
        print(f"  {t.name}: {total} filas copiadas")
    return copiadas


def ajustar_secuencias(destino) -> None:
    """En PostgreSQL, deja cada secuencia de id después del mayor id existente."""
    if destino.dialect.name != "postgresql":
        return
    with destino.begin() as cx:
        for t in metadata.sorted_tables:
            if "id" not in t.c:
                continue
            cx.execute(text(
                f"SELECT setval(pg_get_serial_sequence('{t.name}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {t.name}), 0) + 1, false)"
            ))
    print("Secuencias de id ajustadas.")


def verificar(origen, destino) -> bool:
    """Compara conteos origen vs destino. Imprime solo números."""
    nombres_origen = set(inspect(origen).get_table_names())
    ok = True
    print("\nVerificación (origen / destino):")
    for t in _tablas_a_copiar():
        d = _contar(destino, t)
        if t.name not in nombres_origen:
            print(f"  {t.name}: sin tabla en el origen / {d}")
            continue
        o = _contar(origen, t)
        ok = ok and o == d
        print(f"  {t.name}: {o} / {d}  {'OK' if o == d else 'DIFIERE'}")
    print("\nTotales clave:")
    for n in CLAVE:
        t = metadata.tables[n]
        o = _contar(origen, t) if n in nombres_origen else 0
        d = _contar(destino, t)
        print(f"  {n}: origen {o}, destino {d}  {'OK' if o == d else 'DIFIERE'}")
    print("\nVerificación: " + ("CORRECTA" if ok else "HAY DIFERENCIAS"))
    return ok


def migrar(origen, destino, *, reemplazar: bool = False, verificar_solo: bool = False, confirmar=input) -> bool:
    if verificar_solo:
        return verificar(origen, destino)
    crear_tablas(destino)
    con_datos = destino_con_datos(destino)
    if con_datos:
        if not reemplazar:
            raise MigracionError(
                "El destino ya tiene datos (" + ", ".join(con_datos) + "). No se copió nada. "
                "Use --reemplazar si de verdad quiere vaciarlo y volver a copiar."
            )
        if confirmar("El destino se vaciará por completo. Escriba REEMPLAZAR para continuar: ").strip() != "REEMPLAZAR":
            raise MigracionError("Confirmación incorrecta: no se cambió nada.")
        vaciar_destino(destino)
        print("Destino vaciado.")
    print("Copiando:")
    copiar(origen, destino)
    ajustar_secuencias(destino)
    return verificar(origen, destino)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Migra la base SQLite de SIA-T a PostgreSQL.")
    p.add_argument("--origen", required=True, help="Ruta de la base SQLite de origen")
    p.add_argument("--env", default=ENV_POR_DEFECTO, help=f"Archivo con DATABASE_URL (por defecto {ENV_POR_DEFECTO})")
    p.add_argument("--verificar-solo", action="store_true", help="Solo compara conteos, no copia")
    p.add_argument("--reemplazar", action="store_true", help="Vacía el destino y vuelve a copiar (pide confirmación)")
    a = p.parse_args()
    try:
        origen = motor_origen(a.origen)
        destino = motor_destino(a.env)
        ok = migrar(origen, destino, reemplazar=a.reemplazar, verificar_solo=a.verificar_solo)
    except MigracionError as e:
        sys.exit(str(e))
    except Exception as e:  # no mostrar la URL ni la contraseña si el error las trae
        sys.exit(f"Error durante la migración ({type(e).__name__}). Revise la DATABASE_URL y que la base de Render esté activa.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
