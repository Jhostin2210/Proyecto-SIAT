# Arquitectura del sistema

Actividad A-0.1.1.4 del cronograma. Describe las piezas del sistema, cómo circulan los datos y qué está construido.

## Vista general

```
 Exportaciones de Cubicol (.xls)
            │  python -m etl.cargar_cubicol      ← asigna un código único; no lee el DNI
            ▼
 ┌──────────────────────┐   cada noche    ┌─────────────────────────┐
 │   Base de datos      │◄───────────────│ Validación automática    │
 │ PostgreSQL / SQLite  │                 │ (GitHub Actions)         │
 └───────┬──────────────┘                 └─────────────────────────┘
         │      base pública ──► python -m ml.entrenar_red_neuronal
         │                               └──► red_neuronal_riesgo.joblib
         │                                    red_neuronal_report.json
         │  al cargar: notas + perfil → red → nivel de riesgo      │
         ▼                                                         │
 ┌──────────────────────┐                 ┌────────────────────────▼┐
 │  API (FastAPI)       │────────────────►│ Página web (React)       │
 │  Render              │   JSON          │ Vercel                   │
 └──────────────────────┘                 └─────────────────────────┘
```

## Piezas

| Pieza | Tecnología | Dónde corre | Estado |
|---|---|---|---|
| Carga de datos | Python, openpyxl, SQLAlchemy | Equipo del responsable de datos | Construida |
| Base de datos | PostgreSQL en producción; SQLite en pruebas y demostración | Servicio gestionado (por contratar) | Esquema construido; hoy la demostración usa SQLite |
| Validación automática | Python, tarea programada de GitHub Actions | GitHub | Construida |
| Modelo de riesgo | Red neuronal de scikit-learn | Se entrena con una base pública; el archivo del modelo viaja con la API | Entrenado y probado; ver [modelo-y-validacion.md](modelo-y-validacion.md) |
| Informe, reporte PDF y comunicado | Python, ReportLab | API | Construidos |
| API | FastAPI | Render | Construida |
| Página web | Vite, React, Tailwind, Recharts | Vercel | Construida: inicio, aulas, estudiantes, ficha, evaluación y modelo |
| Usuarios, roles y acceso | Python estándar (scrypt, HMAC-SHA256), FastAPI | API | Construido (paquete 1.4.3); faltan las cuentas reales |
| Alertas, seguimiento y avisos por correo | Python estándar (`smtplib`), FastAPI | API | Construido (paquete 1.4.1); correo real pendiente de la aprobación de la Dirección. Ver [alertas-y-seguimiento.md](alertas-y-seguimiento.md) |

## Decisiones

- **Por lotes, no en tiempo real.** El riesgo se calcula al cargar datos y queda guardado en la tabla `predicciones`. La página solo lee resultados ya calculados.
- **Una sola definición del modelo de datos.** `backend/etl/modelo_datos.py` crea las tablas en PostgreSQL y en SQLite; `database/schema.sql` se genera a partir de él.
- **El modelo se entrena fuera y se aplica dentro.** La red se entrena y se prueba con una base pública; el archivo entrenado es el que calcula el riesgo con los datos del colegio. `backend/etl/variables.py` y `backend/etl/perfil.py` preparan las entradas siempre de la misma manera.
- **Del curso al estudiante.** El modelo evalúa cada curso; `backend/etl/informe.py` junta los cursos, reconoce el patrón y propone acciones.
- **Código único por estudiante.** Nombres, un apellido y grado, más el perfil que usa el modelo; nunca DNI, fecha de nacimiento ni teléfonos.
- **Los datos reales no salen del equipo del proyecto.** El repositorio y la API son públicos y aún no hay consentimiento de los apoderados; la demostración usa datos de práctica. Del colegio solo se publican cifras agregadas de la comprobación del modelo.
- **El comunicado al apoderado lo envía una persona.** El sistema redacta el mensaje y abre WhatsApp; el tutor lo revisa y lo envía. Solo se ofrece en riesgo alto, y el número no se guarda.
- **Sin métricas escritas a mano.** `GET /api/estado/detalle` informa qué datos se muestran y de dónde sale el nivel de riesgo; `GET /api/modelo` devuelve los archivos que escribieron el entrenamiento y la comprobación.
- **Si no hay modelo, se dice.** Sin el archivo del modelo, el sistema usa una regla por nota y lo rotula como tal.

## Modelo de datos

Diecisiete tablas (`backend/database/schema.sql`):

| Tabla | Contenido |
|---|---|
| `estudiantes` | Código único, nombres, un apellido y si la identidad está completa |
| `matriculas` | Año, nivel y grado de cada estudiante; una fila por año, así el mismo estudiante puede pasar de grado |
| `perfiles` | Lo que el modelo usa además de las notas: historial, familia y hábitos. Una fila por estudiante, con el origen de los datos |
| `cursos` | Catálogo de cursos, cada uno con su área |
| `periodos` | Meses y trimestres, con un orden que permite saber cuál sigue a cuál |
| `notas` | Una fila por estudiante, curso, periodo, tipo de evaluación y tipo de nota. Guarda de qué fuente salió, la confianza y si está validada |
| `predicciones` | Nivel de riesgo general por estudiante y periodo, con la probabilidad, el origen (modelo o regla), la versión y el resumen |
| `cargas` | Bitácora de cada carga, para reconciliar el archivo con la base |
| `calidad_datos` | Resultado de cada validación |
| `asistencia`, `incidencias` | Listas, pero vacías: el colegio aún las lleva en papel |
| `usuarios` | Cuentas con su rol (docente, coordinación, psicología, dirección o administrador) y su contraseña con scrypt |
| `usuario_grados` | Aulas (grados) que atiende cada docente |
| `alertas` | **En desuso**: la tabla original no se usa ni se borró |
| `alertas_riesgo` | Una alerta por estudiante y periodo en «Riesgo alto», con estado (`nueva`, `en_seguimiento`, `cerrada`), quién la cerró y el motivo |
| `seguimientos` | Línea de tiempo de cada alerta: tipo, detalle, usuario y próxima revisión |
| `avisos_correo` | Bandeja de salida de los avisos a los tutores, con modo (prueba o real), si se envió y el error |

```
 estudiantes ──< matriculas
      ├─── perfiles (uno por estudiante)
      │
      ├──< notas >── cursos
      │      └────── periodos
      ├──< asistencia, incidencias
      ├──< predicciones ──< alertas (en desuso)
      └──< alertas_riesgo ──< seguimientos
                    └──< avisos_correo

 cargas ──< notas          calidad_datos (independiente)
 usuarios ──< usuario_grados
```

Las alertas nacen en `etl/alertas.py` al final de cada clasificación (`calcular_riesgo`), sin tocar el modelo ni los cortes. Detalle en [alertas-y-seguimiento.md](alertas-y-seguimiento.md).

Restricciones que la base hace cumplir: nota entre 0 y 20; una sola nota por estudiante, curso, periodo, tipo de evaluación y tipo de nota; una sola matrícula por estudiante y año; un solo perfil por estudiante; nivel de riesgo solo bajo, medio o alto.

## Seguridad y acceso

Desde el paquete 1.4.3, todas las rutas `/api/*` piden sesión, salvo `POST /api/auth/login` y el `GET /api/estado` reducido. La capa vive en tres módulos:

- `backend/etl/seguridad.py`: contraseñas con scrypt y sal por usuario, token firmado con HMAC-SHA256 (vence a las 8 horas) y límite de 5 intentos fallidos por IP y correo en 15 minutos. Solo usa la biblioteca estándar.
- `backend/etl/cuentas.py`: crear cuentas, restablecer contraseñas y cuentas de demostración (solo con base de práctica).
- `backend/backend_api.py`: la dependencia `usuario_actual` lee el token y vuelve a consultar al usuario en cada pedido; `exigir(*roles)` aplica la matriz de acceso (403 si el rol no corresponde). El recorte por aula del docente se aplica después de la caché global `_resultados()`.

La página guarda el token en `sessionStorage`, lo envía en `Authorization: Bearer` y muestra solo el menú que el rol puede usar; la API es quien decide. La matriz completa, las variables `SECRET_KEY` y `CORS_ORIGINS` y la creación de cuentas están en [seguridad-y-roles.md](seguridad-y-roles.md).

## Pasar a la base gestionada

1. Crear el proyecto de PostgreSQL y ejecutar `backend/database/schema.sql`.
2. En Render, definir `USE_SQLITE_FALLBACK=false`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` y `CARGAR_DATOS_PRACTICA=false`.
3. Definir los mismos secretos en GitHub para que la validación nocturna revise esa base.
4. En Render, definir también `SECRET_KEY` (y `CORS_ORIGINS` si la página cambia de dirección).
5. Crear las cuentas reales con `python -m etl.crear_usuario` (ver [seguridad-y-roles.md](seguridad-y-roles.md)).
6. Cargar los datos reales con `python -m etl.cargar_notas`, una vez resuelto el consentimiento de los apoderados. Con datos reales se borran las cuentas de demostración.

Las claves nunca van en el repositorio.
