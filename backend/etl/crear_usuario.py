"""
SIA-T: crea una cuenta real o restablece su contraseña (paquete 1.4.3, «Roles y accesos»).

Uso, desde la carpeta backend (la contraseña se pide por teclado y no queda en el historial ni en los logs):

    python -m etl.crear_usuario --email tutor@colegio.pe --nombre "Nombre Apellido" --rol docente --grado "3° Primaria" --grado "4° Primaria"
    python -m etl.crear_usuario --email tutor@colegio.pe --restablecer

Roles: docente, coordinacion, psicologia, direccion, administrador. Solo el docente lleva aulas (--grado).
Se conecta a la base que indiquen las variables de entorno (SQLITE_PATH o DB_*), igual que la API.
"""

import argparse
import getpass
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from etl.cuentas import crear_usuario, es_cuenta_demo, grados_existentes, restablecer_password
from etl.database import engine
from etl.modelo_datos import ROLES, crear_tablas
from etl.seguridad import LARGO_MINIMO_PASSWORD, validar_password


def pedir_password() -> str:
    for _ in range(3):
        clave = getpass.getpass(f"Contraseña (mínimo {LARGO_MINIMO_PASSWORD} caracteres): ")
        try:
            validar_password(clave)
        except ValueError as e:
            print(e)
            continue
        if getpass.getpass("Repita la contraseña: ") == clave:
            return clave
        print("Las contraseñas no coinciden.")
    sys.exit("No se pudo definir la contraseña.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Crea una cuenta real de SIA-T o restablece su contraseña.")
    p.add_argument("--email", required=True)
    p.add_argument("--nombre", help="Nombre completo (obligatorio al crear)")
    p.add_argument("--rol", choices=ROLES, help="Rol de la cuenta (obligatorio al crear)")
    p.add_argument("--grado", action="append", default=[], help="Aula del docente, como '3° Primaria'. Se puede repetir.")
    p.add_argument("--restablecer", action="store_true", help="Cambia la contraseña de una cuenta que ya existe")
    a = p.parse_args()
    if es_cuenta_demo(a.email):
        sys.exit("Los correos @demo.sia-t están reservados para las cuentas de demostración.")
    crear_tablas(engine)
    try:
        if a.restablecer:
            restablecer_password(engine, a.email, pedir_password())
            print(f"Contraseña restablecida para {a.email.strip().lower()}.")
            return
        if not a.nombre or not a.rol:
            sys.exit("Para crear una cuenta faltan --nombre y --rol.")
        if a.rol == "docente" and not a.grado:
            sys.exit("Un docente necesita al menos un --grado.")
        existentes = set(grados_existentes(engine))
        for g in a.grado:
            if existentes and g not in existentes:
                print(f"Aviso: no hay estudiantes matriculados en «{g}» en esta base. Aulas existentes: {', '.join(sorted(existentes))}.")
        crear_usuario(engine, a.email, a.nombre, a.rol, pedir_password(), a.grado)
        print(f"Cuenta creada: {a.email.strip().lower()} ({a.rol}).")
    except ValueError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
