# SIA-T — Sistema Inteligente de Alerta Temprana

Prototipo del sistema de alerta temprana del bajo rendimiento académico para la I.E.P. Peruano Francés (Villa El Salvador, Lima). Proyecto del curso Gestión de Proyecto de TI, UNTELS.

- Página: https://proyecto-siat.vercel.app
- API: https://proyecto-siat.onrender.com (documentación en `/docs`; al estar en un plan gratuito, la primera respuesta puede tardar cerca de un minuto)
- Documentación de gestión del proyecto: https://peruano-frances-gti.vercel.app

## Estado

El sistema carga la base de notas del colegio, valida los datos cada noche y calcula el nivel de riesgo de cada estudiante con una red neuronal.

| Qué | Estado |
|---|---|
| Base de datos (13 tablas) y carga de la base consolidada de notas | Construidas y probadas con los datos reales, en local: 3 878 notas de 173 estudiantes |
| Validación automática de los datos (10 reglas) | Construida; se ejecuta cada noche |
| Modelo de riesgo | **Red neuronal** entrenada y probada con una base pública, y aplicada después a los datos del colegio. Resultados y límites en [docs/modelo-y-validacion.md](docs/modelo-y-validacion.md) |
| Página | Inicio con indicadores, aulas, estudiantes, ficha con informe y acciones, evaluación de un caso, vista del modelo y pantalla «Datos» con la evidencia del entregable E-01 |
| Reporte del estudiante en PDF y exportación por aula | Construidos |
| Comunicado al apoderado | El sistema lo redacta y abre WhatsApp; el tutor lo revisa y lo envía. Solo en riesgo alto |
| Datos de la demostración pública | **De práctica**: 135 estudiantes ficticios con la misma estructura que la base real. Los datos reales no se publican sin el consentimiento de los apoderados |
| Usuarios y roles | Construidos (paquete 1.4.3): ingreso con correo y contraseña, cinco roles y acceso por aula para los docentes; ver [docs/seguridad-y-roles.md](docs/seguridad-y-roles.md). Faltan crear las cuentas reales con el colegio |
| Alertas y seguimiento | Construidos (paquete 1.4.1): alerta por cada estudiante en riesgo alto, seguimientos, cierre con motivo y aviso por correo al tutor (hoy solo en modo prueba; el envío real espera la aprobación de la Dirección). Ver [docs/alertas-y-seguimiento.md](docs/alertas-y-seguimiento.md) |

`GET /api/estado/detalle` (con sesión) informa en todo momento qué datos se muestran y de dónde sale el nivel de riesgo. `GET /api/estado` es público y reducido: no trae datos de estudiantes.

Más detalle en [docs/arquitectura.md](docs/arquitectura.md), [docs/datos-y-variables.md](docs/datos-y-variables.md), [docs/modelo-y-validacion.md](docs/modelo-y-validacion.md), [docs/modelo-entidad-relacion.md](docs/modelo-entidad-relacion.md), [docs/seguridad-y-roles.md](docs/seguridad-y-roles.md), [docs/alertas-y-seguimiento.md](docs/alertas-y-seguimiento.md), [docs/pruebas-sprint-2.md](docs/pruebas-sprint-2.md) y [docs/pruebas-integracion-y-rendimiento.md](docs/pruebas-integracion-y-rendimiento.md). Los manuales están en la sección «Manuales».

## El modelo, en corto

Una red neuronal (35-32-16-8-1, ReLU, Adam) que estima, para cada curso, la probabilidad de que al estudiante le vaya mal. Se entrena con la base pública *Student Performance* (UCI; 1 044 registros de secundaria de Portugal, con notas de 0 a 20) y usa 25 variables: las notas de los dos periodos anteriores, inasistencias, historial, familia y hábitos.

| Dónde se mide | Exactitud | AUC | Detecta | Aciertos de sus alertas |
|---|---|---|---|---|
| Prueba con 209 registros de la base pública que la red no vio | 83,7 % | 0,95 | 87 % | 59 % |

El archivo ya entrenado se aplica a los datos del colegio, que no participan del entrenamiento.

## Niveles de riesgo

Tres niveles, como define el alcance del proyecto: bajo (verde), medio (amarillo) y alto (rojo). La probabilidad de la red se divide con dos cortes, que en un estudiante típico equivalen a estas notas:

| Nivel | Probabilidad | Nota equivalente | Qué pasó en el colegio en el periodo siguiente |
|---|---|---|---|
| Riesgo alto | 0,69 o más | menor de 10 | Le fue mal a 55 % (11 de 20 casos) |
| Riesgo medio | de 0,05 a 0,69 | de 10 a 14 | Le fue mal a 14 % (23 de 159) |
| Riesgo bajo | menos de 0,05 | de 15 a 20 | Le fue mal a 3 % (10 de 379) |

El riesgo general de un estudiante junta sus cursos: basta un curso en riesgo alto para que quede en riesgo alto. El nivel alto es una alerta razonable; el nivel medio acierta poco y sirve como lista de seguimiento. Es una estimación de apoyo para el tutor: no reemplaza el criterio del docente.

## Estructura

| Carpeta | Contenido |
|---|---|
| `src/` | Página web (Vite + React + Tailwind). `App.tsx` es la estructura; cada pantalla está en `src/vistas/`. |
| `backend/backend_api.py` | API (FastAPI). |
| `backend/etl/modelo_datos.py` | Definición de las tablas. |
| `backend/etl/alertas.py` | Generación de alertas de riesgo alto y avisos por correo a los tutores. |
| `backend/etl/seguridad.py`, `cuentas.py`, `crear_usuario.py` | Contraseñas, tokens y límite de intentos; cuentas de demostración; creación de cuentas reales. |
| `backend/tests/` | Pruebas de la API y de integración (pytest). |
| `backend/pruebas/` | Prueba de rendimiento, pruebas de navegador y sus resultados en JSON. |
| `backend/etl/leer_consolidado.py`, `cargar_notas.py` | Lectura de la base consolidada, asignación de códigos y carga. |
| `backend/etl/validar_datos.py` | Reglas de calidad de los datos. |
| `backend/etl/variables.py`, `perfil.py` | Entradas del modelo: nota por curso y perfil del estudiante. |
| `backend/ml/entrenar_red_neuronal.py` | Entrenamiento y prueba de la red neuronal. |
| `backend/ml/comprobar_en_colegio.py` | Aplica la red a los datos reales y compara con lo que pasó después. |
| `backend/etl/riesgo.py`, `informe.py` | Nivel de riesgo por curso y general, patrones, acciones y comunicado. |
| `backend/etl/reporte_pdf.py` | Reporte del estudiante en PDF. |
| `backend/models/red_neuronal_riesgo.joblib` | La red entrenada, con su escalador y sus cortes. |
| `backend/data/red_neuronal_report.json`, `aplicacion_colegio.json` | Resultados del entrenamiento y de la comprobación. |
| `backend/data/publica/` | Base pública de entrenamiento, con su fuente y licencia. |
| `backend/etl/generar_datos_practica.py`, `backend/data/notas_practica.csv` | Datos de práctica de la demostración. |
| `backend/database/schema.sql` | El mismo esquema en SQL de PostgreSQL. |
| `.github/workflows/` | Validación nocturna de los datos y clasificación semanal del riesgo. |
| `docs/` | Arquitectura, datos y variables, modelo, pruebas y manuales (con sus versiones en Word en `docs/entregables/`). |
| `scripts/` | `generar-manuales.mjs`: genera los manuales en Word. |
| `frontend/` | Borrador anterior en Next.js; no está en uso. |

## Ejecutarlo en tu equipo

**API** (Python 3.12):

```powershell
cd backend
py -V:3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend_api:app --reload --port 8000
```

Queda en http://localhost:8000 (documentación en http://localhost:8000/docs). Con la base de práctica, la primera vez crea las cuentas de demostración.

Variables de la API (ver [docs/seguridad-y-roles.md](docs/seguridad-y-roles.md)):

| Variable | Para qué |
|---|---|
| `SECRET_KEY` | Firma los tokens de sesión. Si falta, se genera una al arrancar y las sesiones se pierden al reiniciar. En Render hay que crearla |
| `DATABASE_URL` | URL de PostgreSQL (la que da Render, `postgres://...` o `postgresql://...`). Si existe y `USE_SQLITE_FALLBACK` no es `true`, la API la usa en lugar de las variables `DB_*`: se normaliza a `postgresql+psycopg2://`, con pool pequeño y `sslmode=require` si el host es externo (`*.render.com`); las URL internas de Render no lo necesitan. Nunca se imprime con la contraseña |
| `USE_SQLITE_FALLBACK` | `true` (por defecto) usa SQLite (`SQLITE_PATH`); `false` usa PostgreSQL (`DATABASE_URL` o `DB_*`) |
| `CARGAR_DATOS_PRACTICA` | `false` impide cargar datos de práctica en una base vacía (obligatorio en la versión del colegio) |
| `CORS_ORIGINS` | Orígenes permitidos, separados por comas. Por defecto: `https://proyecto-siat.vercel.app,http://localhost:5173,http://localhost:4173` |

**Versión del colegio (datos reales en PostgreSQL de Render):** la migración `python -m etl.migrar_a_postgres` y los pasos de publicación están en [docs/version-colegio.md](docs/version-colegio.md). Con una base real no hay cuentas de demostración.

**Cuentas de demostración** (solo con datos de práctica; contraseñas públicas): `docente@demo.sia-t`, `coordinacion@demo.sia-t`, `psicologia@demo.sia-t`, `direccion@demo.sia-t` y `administrador@demo.sia-t`, con contraseña `demo-<rol>-2026` (por ejemplo `demo-docente-2026`). La pantalla de ingreso las ofrece como botones. Las cuentas reales se crean con `python -m etl.crear_usuario`.

**Pruebas** (desde `backend`):

```powershell
pip install -r requirements-dev.txt
pytest -q                          # 73 pruebas: unitarias y de integración
pytest -q -m "not integracion"     # solo las rápidas
python pruebas/rendimiento.py      # prueba de carga con 1, 10, 25 y 50 usuarios (levanta su propia API de práctica)
```

Usan una base de práctica temporal; nunca tocan `backend/data/privado/`. Las pruebas de navegador (Chrome, Edge y Firefox) y la carga de la página están en `backend/pruebas/navegador/`; resultados y pasos en [docs/pruebas-integracion-y-rendimiento.md](docs/pruebas-integracion-y-rendimiento.md). En cada push y pull request, GitHub corre `pytest` y `npm run build` (`.github/workflows/pruebas.yml`).

**Página** (Node.js 20 o superior):

```powershell
npm install
npm run dev
```

Queda en http://localhost:3000. Por defecto consulta la API en línea. Para usar la API de tu equipo, crea un archivo `.env.local` con:

```
VITE_API_URL=http://localhost:8000
```

La API local solo acepta los orígenes de `CORS_ORIGINS` (el puerto 3000 no está en la lista por defecto): levanta la página con `npx vite --port 5173` o agrega `http://localhost:3000` a `CORS_ORIGINS`.

## Cargar datos, validar y entrenar

Desde `backend`, con el entorno activo:

```powershell
python -m ml.entrenar_red_neuronal                            # entrena y prueba la red con la base pública

$env:SQLITE_PATH = "data/privado/sia_t_reales.db"            # base local con los datos reales; no se sube
python -m etl.cargar_notas "ruta\a\la base consolidada.xlsx"  # carga y calcula el nivel de riesgo
python -m etl.validar_datos                                   # reglas de calidad
python -m ml.comprobar_en_colegio                             # compara los niveles con lo que pasó después
python -m etl.generar_datos_practica                          # vuelve a crear los datos de práctica
```

Sin `SQLITE_PATH` se usa `sia_t_local.db`. Para PostgreSQL, las variables descritas en [docs/arquitectura.md](docs/arquitectura.md).

## Endpoints de la API

Todos piden sesión (cabecera `Authorization: Bearer <token>`) salvo los dos primeros. Qué rol usa cada uno: [docs/seguridad-y-roles.md](docs/seguridad-y-roles.md).

| Método y ruta | Qué hace |
|---|---|
| `GET /api/estado` | Público y reducido: conexión, tipo de datos y si hay cuentas de demostración |
| `POST /api/auth/login` | Ingreso con correo y contraseña; devuelve el token (8 horas) y el usuario |
| `GET /api/auth/yo`, `POST /api/auth/salir` | Usuario de la sesión; cierre de sesión |
| `GET /api/estado/detalle` | Qué datos hay, periodos y origen del nivel de riesgo |
| `GET /api/estudiantes` | Estudiantes con su nivel de riesgo general, de mayor a menor (el docente, solo los de sus aulas) |
| `GET /api/estudiantes/{codigo}` | Ficha: informe, cursos, historial y perfil |
| `GET /api/estudiantes/{codigo}/reporte.pdf` | Reporte del estudiante en PDF |
| `GET /api/aulas` | Resumen por aula |
| `POST /api/aulas/evaluar` | Vuelve a evaluar con el modelo a un aula o a todas |
| `GET /api/aulas/exportar.csv` | Exporta el resultado de un aula o de todas |
| `GET /api/formulario` y `POST /api/evaluar` | Evalúa un caso con el modelo, sin guardar nada |
| `GET /api/modelo` | Cómo se entrenó y probó el modelo, y su aplicación en el colegio |
| `GET /api/cargas`, `GET /api/calidad`, `GET /api/calidad/historial`, `POST /api/calidad/ejecutar` | Bitácora de cargas, validación de los datos e historial de validaciones |
| `GET /api/exportar-csv` | Exporta las notas por código |
| `GET /api/alertas`, `GET /api/alertas/{id}`, `GET /api/alertas/resumen` | Lista, detalle con seguimientos y conteos por estado de las alertas (el docente, solo sus aulas) |
| `POST /api/alertas/{id}/seguimientos`, `POST /api/alertas/{id}/cerrar` | Registrar un seguimiento; cerrar con motivo |
| `POST /api/alertas/generar` | Fuerza la generación de alertas (idempotente) |
| `GET /api/avisos-correo` | Bandeja de avisos por correo a los tutores |

## Manuales

Paquetes 1.5.2, 1.5.3 y 1.5.4 de la EDT (versión 1.0, 28/11/2026). Son borradores pendientes de revisión: el manual técnico, por el encargado de TI del colegio; el manual de usuario, con docentes (pruebas de uso); el plan de capacitación, por el colegio.

| Documento | Para quién | Archivo |
|---|---|---|
| Manual técnico | Encargado de TI: instalación, variables, despliegue, base de datos, copias, operación, modelo y solución de problemas | [docs/manual-tecnico.md](docs/manual-tecnico.md) |
| Manual de usuario | Docentes, coordinación, psicología, dirección y TI, con capturas (en `docs/manual-usuario/`) | [docs/manual-usuario.md](docs/manual-usuario.md) |
| Plan de capacitación | Sesión de 2 horas para tutores y coordinadores (prevista el 14/04/2027) | [docs/plan-de-capacitacion.md](docs/plan-de-capacitacion.md) |
| Guía rápida | Una página para imprimir | [docs/guia-rapida.md](docs/guia-rapida.md) |

Las versiones en Word, para entregar al colegio, están en `docs/entregables/`. Se generan con `node scripts/generar-manuales.mjs` (necesita la librería `docx`: `npm i --no-save docx`, o la variable `SIAT_DOCX_DIR`). Las capturas se tomaron con la base de práctica y las cuentas de demostración.

## Cuidado con los datos

El repositorio y la API son públicos. No subas listas de alumnos, notas reales, DNI, teléfonos, correos ni archivos `.env`.

- Cada estudiante se identifica por un código único. La base guarda nombres, un apellido, grado y el perfil que usa el modelo; nunca DNI ni teléfonos.
- El perfil incluye datos de la familia y de salud, que son datos sensibles: cargarlos del colegio requiere el consentimiento de los apoderados.
- Los datos reales y la relación entre nombres y códigos viven solo en `backend/data/privado/`, que git ignora.
- La demostración pública usa datos de práctica. Del colegio solo se publican cifras agregadas.
- El número de WhatsApp del apoderado se escribe al momento de enviar y no se guarda.
