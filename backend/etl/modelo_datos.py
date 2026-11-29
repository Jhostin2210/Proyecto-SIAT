"""
SIA-T: modelo de datos (versión 3).

Las tablas se definen una sola vez aquí y sirven tanto para PostgreSQL (producción)
como para SQLite (pruebas locales y demostración). database/schema.sql documenta el
mismo esquema en SQL de PostgreSQL y se genera desde este archivo.

Criterios:
- Cada estudiante tiene un identificador único (código). Se guardan su nombre y un apellido;
  no se guardan DNI, fecha de nacimiento ni datos de contacto.
- La matrícula (año, nivel y grado) va aparte, porque un estudiante cambia de grado cada año.
- Cada nota conserva de dónde salió, qué tan confiable es y si ya fue validada.
- Tres niveles de riesgo: bajo, medio y alto. Cuatro roles de usuario más un administrador.
"""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)

metadata = MetaData()

# Tipos de nota. «promedio» es un valor calculado por el docente: se guarda, pero el modelo no lo usa.
COMPONENTES = ("examen", "cuaderno", "libro", "oral", "practica", "exposicion", "trabajo", "conducta", "promedio")
TIPOS_EVALUACION = ("registro_mensual", "examen_mensual", "examen_trimestral")
NIVELES_RIESGO = ("Riesgo bajo", "Riesgo medio", "Riesgo alto")
ROLES = ("docente", "coordinacion", "psicologia", "direccion", "administrador")
ESTADOS_ALERTA = ("nueva", "en_seguimiento", "cerrada")
TIPOS_SEGUIMIENTO = ("entrevista_estudiante", "comunicacion_apoderado", "derivacion_psicologia", "reforzamiento", "reunion_coordinacion", "otro")


def _en(columna: str, valores) -> str:
    return f"{columna} IN (" + ", ".join(f"'{v}'" for v in valores) + ")"


estudiantes = Table(
    "estudiantes",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("codigo", String(20), nullable=False, unique=True),  # identificador único: 'E-0042'
    Column("nombres", String(60), nullable=False),
    Column("apellido", String(60)),  # vacío cuando la fuente solo trae el nombre de pila
    Column("identidad", String(12), nullable=False, default="completa"),
    CheckConstraint(_en("identidad", ("completa", "solo_nombre")), name="chk_identidad"),
)

matriculas = Table(
    "matriculas",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("estudiante_id", Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False),
    Column("anio", Integer, nullable=False),
    Column("nivel_educativo", String(12), nullable=False),
    Column("grado", String(20), nullable=False),  # '3° Primaria'
    UniqueConstraint("estudiante_id", "anio", name="uq_matricula"),
    CheckConstraint(_en("nivel_educativo", ("inicial", "primaria", "secundaria")), name="chk_nivel_educativo"),
)

cursos = Table(
    "cursos",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("nombre", String(60), nullable=False, unique=True),
    Column("area", String(40), nullable=False),
)

periodos = Table(
    "periodos",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("codigo", String(8), nullable=False, unique=True),  # '2026-03' o '2026-T1'
    Column("nombre", String(40), nullable=False),
    Column("anio", Integer, nullable=False),
    Column("orden", Float, nullable=False),  # para ordenar: 2026.03, 2026.055 (trimestral)...
)

notas = Table(
    "notas",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("estudiante_id", Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False),
    Column("curso_id", Integer, ForeignKey("cursos.id", ondelete="CASCADE"), nullable=False),
    Column("periodo_id", Integer, ForeignKey("periodos.id", ondelete="CASCADE"), nullable=False),
    Column("tipo_evaluacion", String(20), nullable=False),
    Column("componente", String(12), nullable=False),
    Column("nota", Float, nullable=False),
    Column("fuente", String(12), nullable=False),  # 'XLS01', 'IMG07', 'PRACTICA'...
    Column("confianza", String(6), nullable=False, default="alta"),
    Column("validada", Integer, nullable=False, default=1),  # 0: transcripción pendiente de cotejar
    Column("carga_id", Integer, ForeignKey("cargas.id")),
    UniqueConstraint("estudiante_id", "curso_id", "periodo_id", "tipo_evaluacion", "componente", name="uq_nota"),
    CheckConstraint("nota >= 0 AND nota <= 20", name="chk_nota_rango"),
    CheckConstraint(_en("componente", COMPONENTES), name="chk_componente"),
    CheckConstraint(_en("tipo_evaluacion", TIPOS_EVALUACION), name="chk_tipo_evaluacion"),
    CheckConstraint(_en("confianza", ("alta", "media")), name="chk_confianza"),
)

# Promedio de cada competencia del curso en el mes, tal como lo trae el registro auxiliar de Cubicol.
# El promedio final del curso se guarda después de la recuperación y nunca baja de 11; el de cada
# competencia sí. Sirve para validar el modelo: «le fue mal» si alguna competencia del mes siguiente
# es menor de 11 (SC-14, 15/11/2026).
competencias = Table(
    "competencias",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("estudiante_id", Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False),
    Column("curso_id", Integer, ForeignKey("cursos.id", ondelete="CASCADE"), nullable=False),
    Column("periodo_id", Integer, ForeignKey("periodos.id", ondelete="CASCADE"), nullable=False),
    Column("competencia", String(120), nullable=False),
    Column("nota", Float, nullable=False),
    Column("carga_id", Integer, ForeignKey("cargas.id")),
    UniqueConstraint("estudiante_id", "curso_id", "periodo_id", "competencia", name="uq_competencia"),
    CheckConstraint("nota >= 0 AND nota <= 20", name="chk_competencia_rango"),
)

# Bitácora de cada clasificación de los estudiantes: cuándo, por qué (semanal automática, carga de datos o a
# pedido) y cuántos quedaron en cada nivel (REQ-04, paquete 1.3.2).
clasificaciones = Table(
    "clasificaciones",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("fecha", DateTime, nullable=False),
    Column("motivo", String(30), nullable=False),
    Column("version", String(60)),
    Column("estudiantes", Integer, nullable=False, default=0),
    Column("bajo", Integer, nullable=False, default=0),
    Column("medio", Integer, nullable=False, default=0),
    Column("alto", Integer, nullable=False, default=0),
)

# Perfil del estudiante: lo que el modelo usa además de las notas (historial, familia y hábitos).
# Los valores usan los códigos de la base con que se entrenó el modelo; etl/perfil.py los describe.
perfiles = Table(
    "perfiles",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("estudiante_id", Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False, unique=True),
    Column("sexo", String(1)),
    Column("edad", Integer),
    Column("tam_familia", String(3)),
    Column("padres_juntos", String(1)),
    Column("educ_madre", Integer),
    Column("educ_padre", Integer),
    Column("ocup_madre", String(10)),
    Column("ocup_padre", String(10)),
    Column("apoderado", String(10)),
    Column("tiempo_viaje", Integer),
    Column("horas_estudio", Integer),
    Column("cursos_desaprobados", Integer),
    Column("apoyo_escolar", String(3)),
    Column("apoyo_familiar", String(3)),
    Column("clases_pagadas", String(3)),
    Column("actividades", String(3)),
    Column("internet", String(3)),
    Column("pareja", String(3)),
    Column("relacion_familiar", Integer),
    Column("tiempo_libre", Integer),
    Column("salidas", Integer),
    Column("salud", Integer),
    Column("inasistencias", Integer),
    Column("origen", String(10), nullable=False, default="colegio"),
    Column("actualizado", DateTime, server_default=func.now()),
    CheckConstraint(_en("origen", ("colegio", "generado")), name="chk_origen_perfil"),
)

# Asistencia e incidencias: el colegio todavía las lleva en papel; las tablas quedan listas.
asistencia = Table(
    "asistencia",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("estudiante_id", Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False),
    Column("periodo_id", Integer, ForeignKey("periodos.id", ondelete="CASCADE"), nullable=False),
    Column("inasistencias", Integer, nullable=False, default=0),
    UniqueConstraint("estudiante_id", "periodo_id", name="uq_asistencia"),
    CheckConstraint("inasistencias >= 0", name="chk_inasistencias"),
)

incidencias = Table(
    "incidencias",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("estudiante_id", Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False),
    Column("periodo_id", Integer, ForeignKey("periodos.id", ondelete="CASCADE"), nullable=False),
    Column("fecha", DateTime),
    Column("tipo", String(40), nullable=False),
    Column("descripcion", Text),
)

# Nivel de riesgo general por estudiante y periodo. «probabilidad» es el promedio de sus cursos.
# Estudiantes que dejaron el colegio (traslado o retiro). Sus notas se conservan, pero no se clasifican en el
# periodo actual. Se registran con etl/registrar_retiro.py y solo con confirmación del Product Owner.
retiros = Table(
    "retiros",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("estudiante_id", Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False, unique=True),
    Column("motivo", String(30), nullable=False),  # 'traslado' o 'retiro'
    Column("ultimo_periodo", String(7)),  # 'AAAA-MM' si se conoce
    Column("confirmado_por", String(60), nullable=False),
    Column("fecha", DateTime, nullable=False),
    CheckConstraint(_en("motivo", ("traslado", "retiro")), name="chk_motivo_retiro"),
)

predicciones = Table(
    "predicciones",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("estudiante_id", Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False),
    Column("periodo_id", Integer, ForeignKey("periodos.id", ondelete="CASCADE"), nullable=False),
    Column("nivel_riesgo", String(20), nullable=False),
    Column("probabilidad", Float),
    Column("origen", String(20), nullable=False),  # 'modelo' o 'regla_provisional'
    Column("version", String(50), nullable=False),
    Column("motivo", Text),
    Column("fecha", DateTime, server_default=func.now()),
    UniqueConstraint("estudiante_id", "periodo_id", "origen", name="uq_prediccion"),
    CheckConstraint(_en("nivel_riesgo", NIVELES_RIESGO), name="chk_nivel_riesgo"),
    CheckConstraint(_en("origen", ("regla_provisional", "modelo")), name="chk_origen"),
)

alertas = Table(
    "alertas",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("prediccion_id", Integer, ForeignKey("predicciones.id", ondelete="CASCADE"), nullable=False),
    Column("mensaje", Text, nullable=False),
    Column("atendida", Integer, nullable=False, default=0),
    Column("fecha", DateTime, server_default=func.now()),
)

# Alertas y seguimiento (paquete 1.4.1, «Motor de alertas»). La tabla «alertas» de arriba quedó en desuso: no se
# usa ni se borra. Una alerta nace cuando un estudiante queda en «Riesgo alto» en un periodo y vive hasta que una
# persona la cierra con un motivo; el sistema nunca la cierra solo. Se deriva del nivel ya calculado.
alertas_riesgo = Table(
    "alertas_riesgo",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("estudiante_id", Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False),
    Column("periodo", String(8), nullable=False),  # periodo de la clasificación que la originó: '2026-08'
    Column("grado", String(20), nullable=False),
    Column("nivel", String(20), nullable=False, default="Riesgo alto"),
    Column("motivo", Text, nullable=False),  # cursos en riesgo alto, como los describe el informe
    Column("creada", DateTime, nullable=False),
    Column("estado", String(16), nullable=False, default="nueva"),
    Column("cerrada_por", Integer, ForeignKey("usuarios.id", ondelete="SET NULL")),
    Column("cerrada_en", DateTime),
    Column("cierre_motivo", Text),
    UniqueConstraint("estudiante_id", "periodo", name="uq_alerta_estudiante_periodo"),
    CheckConstraint(_en("estado", ESTADOS_ALERTA), name="chk_estado_alerta"),
    CheckConstraint(_en("nivel", ("Riesgo alto",)), name="chk_nivel_alerta"),
)

# Lo que hizo una persona por una alerta: línea de tiempo del caso.
seguimientos = Table(
    "seguimientos",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("alerta_id", Integer, ForeignKey("alertas_riesgo.id", ondelete="CASCADE"), nullable=False),
    Column("usuario_id", Integer, ForeignKey("usuarios.id", ondelete="SET NULL")),
    Column("fecha", DateTime, nullable=False),
    Column("tipo", String(30), nullable=False),
    Column("detalle", String(1000), nullable=False),
    Column("proxima_revision", Date),
    CheckConstraint(_en("tipo", TIPOS_SEGUIMIENTO), name="chk_tipo_seguimiento"),
)

# Bandeja de salida y registro de los avisos por correo a los tutores. El cuerpo no lleva nombres ni datos de
# la familia o la salud: solo cuántas alertas hay, en qué aula y los códigos.
avisos_correo = Table(
    "avisos_correo",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("alerta_id", Integer, ForeignKey("alertas_riesgo.id", ondelete="SET NULL")),  # solo si el aviso es de una alerta
    Column("para", String(100), nullable=False),
    Column("asunto", String(200), nullable=False),
    Column("cuerpo", Text, nullable=False),
    Column("creado", DateTime, nullable=False),
    Column("modo", String(8), nullable=False),
    Column("enviado", Boolean, nullable=False, default=False),
    Column("error", Text),
    CheckConstraint(_en("modo", ("prueba", "real")), name="chk_modo_aviso"),
)

usuarios = Table(
    "usuarios",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("nombre", String(100), nullable=False),
    Column("email", String(100), nullable=False, unique=True),
    Column("rol", String(20), nullable=False),
    Column("password_hash", String(255), nullable=False),
    CheckConstraint(_en("rol", ROLES), name="chk_rol"),
)

# Aulas (grados) que atiende cada docente. «grado» se escribe igual que en matriculas.grado ('3° Primaria').
# Un docente solo ve a los estudiantes de estas aulas; los demás roles no necesitan filas aquí.
usuario_grados = Table(
    "usuario_grados",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("usuario_id", Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
    Column("grado", String(20), nullable=False),
    UniqueConstraint("usuario_id", "grado", name="uq_usuario_grado"),
)

# Bitácora de cada carga de datos: permite reconciliar el origen con la base.
cargas = Table(
    "cargas",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("fecha", DateTime, server_default=func.now()),
    Column("archivo", String(200), nullable=False),
    Column("tipo_datos", String(12), nullable=False),  # 'reales' o 'practica'
    Column("filas_origen", Integer, nullable=False),
    Column("notas_leidas", Integer, nullable=False),
    Column("notas_cargadas", Integer, nullable=False),
    Column("notas_repetidas", Integer, nullable=False),
    Column("notas_rechazadas", Integer, nullable=False),
    CheckConstraint(_en("tipo_datos", ("reales", "practica")), name="chk_tipo_datos"),
)

# Resultado de cada ejecución de la validación automática.
calidad_datos = Table(
    "calidad_datos",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("fecha", DateTime, server_default=func.now()),
    Column("regla", String(60), nullable=False),
    Column("severidad", String(10), nullable=False),  # 'critica', 'aviso' o 'correcta'
    Column("cantidad", Integer, nullable=False),
    Column("detalle", Text),
)


def crear_tablas(engine) -> None:
    """Crea las tablas que falten. No borra datos."""
    metadata.create_all(engine)
