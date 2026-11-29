"""
SIA-T: alertas de riesgo alto y avisos por correo a los tutores (paquete 1.4.1, «Motor de alertas»).

Las alertas se derivan del nivel de riesgo que ya calculó el sistema: no cambian el modelo, los cortes ni la
clasificación. Cuando un estudiante queda en «Riesgo alto» en un periodo se crea una alerta (una por estudiante
y periodo, así que generar dos veces no duplica nada). La alerta no se cierra sola: la cierra una persona con un
motivo. La tabla antigua «alertas» (prediccion_id, mensaje, atendida) está en desuso y no se toca.

Correo: por cada tutor (usuario docente con el aula en «usuario_grados») se guarda un aviso que resume sus
alertas nuevas. Por privacidad el texto no lleva nombres ni datos de familia o salud: solo cuántas alertas hay,
el aula y los códigos. Variables de entorno:

    CORREO_MODO   «prueba» (por defecto: el aviso solo se guarda en «avisos_correo») o «real» (además se envía
                  por SMTP).
    SMTP_HOST, SMTP_PORT, SMTP_USUARIO, SMTP_CLAVE, SMTP_REMITENTE   datos del servidor, solo para el modo real.
    URL_PAGINA    enlace que lleva el aviso (por defecto https://proyecto-siat.vercel.app).

El envío real a correos del colegio depende de la aprobación de la Dirección (solicitud SC-09, riesgo RI-09).
"""

import os
import smtplib
from email.message import EmailMessage

from sqlalchemy import insert, select

from etl.hora import ahora
from etl.informe import ALTO
from etl.modelo_datos import alertas_riesgo, avisos_correo, crear_tablas, estudiantes, usuario_grados, usuarios
from etl.riesgo import informes

URL_POR_DEFECTO = "https://proyecto-siat.vercel.app"
VARIABLES_SMTP = ("SMTP_HOST", "SMTP_PORT", "SMTP_USUARIO", "SMTP_CLAVE", "SMTP_REMITENTE")


def modo_correo() -> str:
    return "real" if os.getenv("CORREO_MODO", "prueba").strip().lower() == "real" else "prueba"


def _plural(n: int, singular: str, plural: str) -> str:
    return singular if n == 1 else plural


def redactar_aviso(por_grado: dict, url: str) -> tuple:
    """(asunto, cuerpo) del aviso a un tutor. «por_grado» = {grado: [códigos]}. Sin nombres de estudiantes."""
    total = sum(len(c) for c in por_grado.values())
    asunto = f"SIA-T: {total} {_plural(total, 'alerta nueva', 'alertas nuevas')} de riesgo alto"
    lineas = [f"Hay {len(c)} {_plural(len(c), 'alerta nueva', 'alertas nuevas')} de riesgo alto en {g} ({_plural(len(c), 'código', 'códigos')} {', '.join(sorted(c))})." for g, c in sorted(por_grado.items())]
    return asunto, "\n".join(lineas + ["", f"Revise el sistema: {url}"])


def _enviar_smtp(para: str, asunto: str, cuerpo: str) -> None:
    faltan = [v for v in VARIABLES_SMTP if not os.getenv(v)]
    if faltan:
        raise RuntimeError(f"Faltan variables del servidor de correo: {', '.join(faltan)}.")
    mensaje = EmailMessage()
    mensaje["From"], mensaje["To"], mensaje["Subject"] = os.environ["SMTP_REMITENTE"], para, asunto
    mensaje.set_content(cuerpo)
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ["SMTP_PORT"]), timeout=20) as servidor:
        servidor.starttls()
        servidor.login(os.environ["SMTP_USUARIO"], os.environ["SMTP_CLAVE"])
        servidor.send_message(mensaje)


def _registrar_y_enviar(engine, destinatario: str, asunto: str, cuerpo: str, alerta_id) -> int:
    modo = modo_correo()
    with engine.begin() as cx:
        aviso_id = cx.execute(insert(avisos_correo).values(alerta_id=alerta_id, para=destinatario, asunto=asunto, cuerpo=cuerpo, creado=ahora(), modo=modo, enviado=False)).inserted_primary_key[0]
    if modo == "real":
        try:
            _enviar_smtp(destinatario, asunto, cuerpo)
            cambios = {"enviado": True, "error": None}
        except Exception as e:  # el fallo se guarda y no interrumpe la generación de alertas
            cambios = {"enviado": False, "error": f"{type(e).__name__}: {e}"[:500]}
        with engine.begin() as cx:
            cx.execute(avisos_correo.update().where(avisos_correo.c.id == aviso_id).values(**cambios))
    return aviso_id


def avisar_tutores(engine, nuevas: list) -> int:
    """Un aviso por tutor con sus alertas nuevas. «nuevas» = [{'id', 'codigo', 'grado'}]. Devuelve cuántos avisos guardó."""
    if not nuevas:
        return 0
    url = os.getenv("URL_PAGINA", URL_POR_DEFECTO).strip() or URL_POR_DEFECTO
    grados = {a["grado"] for a in nuevas}
    with engine.connect() as cx:
        filas = cx.execute(select(usuarios.c.id, usuarios.c.email, usuario_grados.c.grado).select_from(usuarios.join(usuario_grados)).where(usuarios.c.rol == "docente", usuario_grados.c.grado.in_(grados))).all()
    tutores = {}
    for uid, email, grado in filas:
        tutores.setdefault((uid, email), set()).add(grado)
    enviados = 0
    for (_uid, email), sus_grados in sorted(tutores.items(), key=lambda t: t[0][1]):
        suyas = [a for a in nuevas if a["grado"] in sus_grados]
        por_grado = {}
        for a in suyas:
            por_grado.setdefault(a["grado"], []).append(a["codigo"])
        asunto, cuerpo = redactar_aviso(por_grado, url)
        _registrar_y_enviar(engine, email, asunto, cuerpo, suyas[0]["id"] if len(suyas) == 1 else None)
        enviados += 1
    return enviados


def generar_alertas(engine, avisar_todas_las_nuevas: bool = False, por_estudiante: dict = None) -> dict:
    """Crea la alerta de cada estudiante en «Riesgo alto» en su periodo actual que todavía no la tenga, y avisa a
    los tutores de las alertas creadas. Idempotente. Respeta a los retirados (informes() ya los deja fuera).
    Con «avisar_todas_las_nuevas» el aviso incluye también las alertas en estado «nueva» ya existentes (se usa
    cuando se crean las cuentas de demostración después de las alertas). «por_estudiante» es el resultado de
    informes() si quien llama ya lo calculó."""
    crear_tablas(engine)
    if por_estudiante is None:
        por_estudiante, _origen = informes(engine)
    altos = {est: i for est, i in por_estudiante.items() if i["nivel"] == ALTO}
    creadas = []
    if altos:
        with engine.begin() as cx:
            existentes = {(e, p) for e, p in cx.execute(select(alertas_riesgo.c.estudiante_id, alertas_riesgo.c.periodo))}
            momento = ahora()
            for est, i in sorted(altos.items()):
                if (est, i["periodo"]) in existentes:
                    continue
                nueva_id = cx.execute(insert(alertas_riesgo).values(estudiante_id=est, periodo=i["periodo"], grado=i["grado"], nivel=ALTO, motivo=i["resumen"], creada=momento, estado="nueva")).inserted_primary_key[0]
                creadas.append({"id": nueva_id, "est": est, "grado": i["grado"]})
    with engine.connect() as cx:
        por_id = {i: c for i, c in cx.execute(select(estudiantes.c.id, estudiantes.c.codigo))}
        a_avisar = list(creadas)
        if avisar_todas_las_nuevas:
            ids_creadas = {c["id"] for c in creadas}
            a_avisar += [{"id": i, "est": e, "grado": g} for i, e, g in cx.execute(select(alertas_riesgo.c.id, alertas_riesgo.c.estudiante_id, alertas_riesgo.c.grado).where(alertas_riesgo.c.estado == "nueva")) if i not in ids_creadas]
    for a in a_avisar:
        a["codigo"] = por_id[a["est"]]
    avisos = avisar_tutores(engine, a_avisar)
    return {"candidatas": len(altos), "creadas": len(creadas), "avisos": avisos}


def generar_alertas_sin_romper(engine, **opciones):
    """Para usarla dentro de la clasificación: si algo falla, lo registra y deja seguir (la clasificación no se interrumpe)."""
    try:
        return generar_alertas(engine, **opciones)
    except Exception as e:
        print(f"[SIA-T] No se pudieron generar las alertas: {type(e).__name__}: {e}")
        return None
