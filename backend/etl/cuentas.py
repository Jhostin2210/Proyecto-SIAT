"""
SIA-T: cuentas de usuario y cuentas de demostración (paquete 1.4.3, «Roles y accesos»).

Las cuentas de demostración solo existen cuando la base es de práctica (datos ficticios). Si la base pasa a
tener datos reales, se borran y no se pueden usar. Las cuentas reales se crean con
`python -m etl.crear_usuario` (la contraseña se pide por teclado, nunca por argumento).
"""

from sqlalchemy import delete, func, insert, select

from etl.modelo_datos import ROLES, cargas, matriculas, usuario_grados, usuarios
from etl.seguridad import hashear_password, validar_password

DOMINIO_DEMO = "@demo.sia-t"

# Contraseñas públicas a propósito: solo sirven con datos de práctica.
CUENTAS_DEMO = [
    {"rol": "docente", "nombre": "Docente de demostración", "email": f"docente{DOMINIO_DEMO}", "password": "demo-docente-2026"},
    {"rol": "coordinacion", "nombre": "Coordinación de demostración", "email": f"coordinacion{DOMINIO_DEMO}", "password": "demo-coordinacion-2026"},
    {"rol": "psicologia", "nombre": "Psicología de demostración", "email": f"psicologia{DOMINIO_DEMO}", "password": "demo-psicologia-2026"},
    {"rol": "direccion", "nombre": "Dirección de demostración", "email": f"direccion{DOMINIO_DEMO}", "password": "demo-direccion-2026"},
    {"rol": "administrador", "nombre": "Administrador de demostración", "email": f"administrador{DOMINIO_DEMO}", "password": "demo-administrador-2026"},
]


def normalizar_email(email: str) -> str:
    return email.strip().lower()


def es_cuenta_demo(email: str) -> bool:
    return normalizar_email(email).endswith(DOMINIO_DEMO)


def es_base_de_practica(engine) -> bool:
    """True solo si hay cargas, la última es de práctica y nunca se cargaron datos reales."""
    with engine.connect() as cx:
        reales = cx.execute(select(func.count()).select_from(cargas).where(cargas.c.tipo_datos == "reales")).scalar() or 0
        ultima = cx.execute(select(cargas.c.tipo_datos).order_by(cargas.c.id.desc()).limit(1)).scalar()
    return reales == 0 and ultima == "practica"


def buscar_por_email(cx, email: str):
    return cx.execute(select(usuarios).where(func.lower(usuarios.c.email) == normalizar_email(email))).mappings().first()


def grados_de(cx, usuario_id: int) -> list[str]:
    return sorted(cx.execute(select(usuario_grados.c.grado).where(usuario_grados.c.usuario_id == usuario_id)).scalars().all())


def crear_usuario(engine, email: str, nombre: str, rol: str, password: str, grados=()) -> int:
    email = normalizar_email(email)
    if rol not in ROLES:
        raise ValueError(f"Rol no válido. Use uno de: {', '.join(ROLES)}.")
    if "@" not in email or len(email) > 100:
        raise ValueError("Correo no válido.")
    if not nombre.strip():
        raise ValueError("Falta el nombre.")
    if grados and rol != "docente":
        raise ValueError("Solo los docentes tienen aulas asignadas.")
    validar_password(password)
    with engine.begin() as cx:
        if buscar_por_email(cx, email):
            raise ValueError("Ya existe una cuenta con ese correo.")
        uid = cx.execute(insert(usuarios).values(nombre=nombre.strip(), email=email, rol=rol, password_hash=hashear_password(password))).inserted_primary_key[0]
        for g in dict.fromkeys(grados):
            cx.execute(insert(usuario_grados).values(usuario_id=uid, grado=g))
    return uid


def restablecer_password(engine, email: str, password: str) -> None:
    validar_password(password)
    with engine.begin() as cx:
        u = buscar_por_email(cx, email)
        if not u:
            raise ValueError("No existe una cuenta con ese correo.")
        cx.execute(usuarios.update().where(usuarios.c.id == u["id"]).values(password_hash=hashear_password(password)))


def grados_existentes(engine) -> list[str]:
    with engine.connect() as cx:
        return list(cx.execute(select(matriculas.c.grado).distinct()).scalars())


def retirar_cuentas_demo(engine) -> int:
    with engine.begin() as cx:
        ids = cx.execute(select(usuarios.c.id).where(func.lower(usuarios.c.email).like(f"%{DOMINIO_DEMO}"))).scalars().all()
        if ids:
            cx.execute(delete(usuario_grados).where(usuario_grados.c.usuario_id.in_(ids)))
            cx.execute(delete(usuarios).where(usuarios.c.id.in_(ids)))
    return len(ids)


def sembrar_cuentas_demo(engine) -> int:
    """Crea las cuentas de demostración que falten, solo si la base es de práctica. Si no lo es, las borra.
    Devuelve cuántas creó."""
    if not es_base_de_practica(engine):
        retirar_cuentas_demo(engine)
        return 0
    # El docente de demostración atiende las dos primeras aulas que existan (primaria antes que secundaria).
    grados = sorted(grados_existentes(engine), key=lambda g: (0 if "Primaria" in g else 1 if "Secundaria" in g else 2, g))[:2]
    creadas = 0
    for c in CUENTAS_DEMO:
        with engine.connect() as cx:
            if buscar_por_email(cx, c["email"]):
                continue
        crear_usuario(engine, c["email"], c["nombre"], c["rol"], c["password"], grados if c["rol"] == "docente" else ())
        creadas += 1
    return creadas
