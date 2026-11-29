# Manual técnico de SIA-T

Paquete 1.5.3 de la EDT. Para el encargado de TI del colegio y para quien herede el mantenimiento del sistema.

| Dato | Valor |
|---|---|
| Versión | 1.0 |
| Fecha | 28/11/2026 |
| Estado | Pendiente de revisión por el encargado de TI del colegio |
| Sistema | SIA-T, Sistema Inteligente de Alerta Temprana (I.E.P. Peruano Francés) |
| Repositorio | https://github.com/Jhostin2210/Proyecto-SIAT |

Este manual reúne lo que se necesita para instalar, operar y mantener el sistema. No repite el detalle: cuando hay un documento que lo explica a fondo, lo enlaza.

| Para saber más de… | Lea |
|---|---|
| Piezas del sistema y decisiones | [arquitectura.md](arquitectura.md) |
| Roles, contraseñas y sesiones | [seguridad-y-roles.md](seguridad-y-roles.md) |
| Alertas, seguimiento y correo | [alertas-y-seguimiento.md](alertas-y-seguimiento.md) |
| Modelo, cortes y pruebas del modelo | [modelo-y-validacion.md](modelo-y-validacion.md) |
| Datos y variables | [datos-y-variables.md](datos-y-variables.md) |
| Tablas y relaciones | [modelo-entidad-relacion.md](modelo-entidad-relacion.md) |

## 1. Qué es y cómo está armado

SIA-T tiene tres piezas que usted va a tocar:

1. **La API** (Python, FastAPI). Lee la base de datos, aplica el modelo y responde a la página. Corre en Render.
2. **La página** (React, Vite). Es lo que ven los docentes. Corre en Vercel.
3. **La base de datos**. PostgreSQL en producción; SQLite (un archivo) en pruebas y en la demostración.

Además hay dos tareas automáticas en GitHub Actions: la validación de los datos cada noche y la clasificación semanal del riesgo.

El riesgo no se calcula cuando alguien abre la página. Se calcula al cargar datos, cada 7 días y a pedido, y queda guardado. La página solo lee resultados ya calculados.

## 2. Requisitos

| Qué | Versión | Para qué |
|---|---|---|
| Windows 10 u 11 | | Equipo de trabajo |
| Python | 3.12 | API, cargas y modelo |
| Node.js | 20 o superior | Página |
| Git | Cualquiera reciente | Bajar el repositorio |
| PostgreSQL | 14 o superior | Solo para producción (servicio gestionado) |
| Cuenta de GitHub, Render y Vercel | | Despliegue y tareas automáticas |
| Navegador | Chrome o Edge actualizado | Usar la página |

La versión de `scikit-learn` está fijada (`scikit-learn==1.9.1` en `backend/requirements.txt`) porque el archivo del modelo se guardó con esa versión. No la cambie sin reentrenar (ver la sección 8).

## 3. Instalación local en Windows

Abra PowerShell. Todos los comandos son de esa consola.

### 3.1 Bajar el código

```powershell
git clone https://github.com/Jhostin2210/Proyecto-SIAT.git
cd Proyecto-SIAT
```

### 3.2 La API

```powershell
cd backend
py -V:3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:CORS_ORIGINS = "http://localhost:5173"
uvicorn backend_api:app --reload --port 8000
```

- Si PowerShell no deja activar el entorno, ejecute una vez `Set-ExecutionPolicy -Scope Process RemoteSigned` y vuelva a intentar.
- Sin ninguna otra variable, la API usa SQLite (`backend/sia_t_local.db`) y, al estar vacía, carga los datos de práctica y crea las cuentas de demostración.
- Compruebe que funciona: abra http://localhost:8000/api/estado (debe mostrar `"conectada": true`) y http://localhost:8000/docs (documentación de la API).

### 3.3 La página

En otra consola, desde la carpeta del repositorio:

```powershell
npm install
"VITE_API_URL=http://localhost:8000" | Out-File -Encoding ascii .env.local
npx vite --port 5173
```

Abra http://localhost:5173. Debe ver la pantalla de ingreso. Con datos de práctica aparecen los botones «Entrar como…».

`npm run dev` usa el puerto 3000, que no está en la lista de orígenes permitidos de la API. Use `npx vite --port 5173` o agregue `http://localhost:3000` a `CORS_ORIGINS`.

## 4. Variables de entorno

Se definen en el panel de Render (API), en GitHub (secretos de las tareas automáticas) o, en su equipo, con `$env:NOMBRE = "valor"` o un archivo `.env` dentro de `backend`. Los archivos `.env` no se suben al repositorio.

### 4.1 API

| Variable | Qué hace | Valor por defecto |
|---|---|---|
| `USE_SQLITE_FALLBACK` | `true`: usa SQLite. `false`: usa PostgreSQL con las variables `DB_*`. **En producción debe ser `false`** | `true` |
| `SQLITE_PATH` | Archivo de la base SQLite | `./sia_t_local.db` |
| `DB_HOST` | Servidor de PostgreSQL | `localhost` |
| `DB_PORT` | Puerto de PostgreSQL | `5432` |
| `DB_NAME` | Nombre de la base | `sia_t_db` |
| `DB_USER` | Usuario de la base | `postgres` |
| `DB_PASSWORD` | Contraseña de la base | `postgres` |
| `CARGAR_DATOS_PRACTICA` | Si la base está vacía, carga los datos de práctica. **En producción debe ser `false`** | `true` |
| `SECRET_KEY` | Firma las sesiones. Cadena larga y aleatoria. Sin ella, las sesiones se pierden cada vez que la API se reinicia | se genera al arrancar |
| `CORS_ORIGINS` | Direcciones de página que pueden llamar a la API, separadas por comas | `https://proyecto-siat.vercel.app,http://localhost:5173,http://localhost:4173` |
| `CORREO_MODO` | `prueba`: los avisos solo se guardan. `real`: además se envían por correo | `prueba` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USUARIO`, `SMTP_CLAVE`, `SMTP_REMITENTE` | Servidor de correo. Solo con `CORREO_MODO=real` | sin valor |
| `URL_PAGINA` | Enlace que lleva el aviso por correo | `https://proyecto-siat.vercel.app` |

Para generar una `SECRET_KEY`:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Si cambia `SECRET_KEY`, todas las personas deben ingresar de nuevo.

### 4.2 Página

| Variable | Qué hace | Valor por defecto |
|---|---|---|
| `VITE_API_URL` | Dirección de la API. Se lee al construir la página, no después | `https://proyecto-siat.onrender.com` |

### 4.3 GitHub Actions

Los secretos `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` y `DB_PASSWORD` del repositorio hacen que las tareas automáticas revisen la base real. Sin ellos, las tareas usan una base temporal con datos de práctica.

## 5. Despliegue

El repositorio no trae archivos de configuración de Render ni de Vercel: los servicios se crean en cada panel con los valores de abajo. Compárelos con lo que ya hay en los paneles antes de cambiar algo.

### 5.1 API en Render

Cree un servicio web (Web Service) conectado al repositorio de GitHub:

| Campo | Valor |
|---|---|
| Rama | `main` |
| Directorio raíz (Root Directory) | `backend` |
| Entorno | Python 3 (variable `PYTHON_VERSION` con la versión 3.12) |
| Comando de construcción | `pip install -r requirements.txt` |
| Comando de inicio | `uvicorn backend_api:app --host 0.0.0.0 --port $PORT` |

Variables mínimas para producción: `SECRET_KEY`, `USE_SQLITE_FALLBACK=false`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `CARGAR_DATOS_PRACTICA=false` y, si la página cambia de dirección, `CORS_ORIGINS`. `CORREO_MODO` queda en `prueba` hasta que la Dirección apruebe el envío real (solicitud SC-09).

En el plan gratuito, Render duerme el servicio si no se usa. La primera respuesta puede tardar cerca de un minuto.

### 5.2 Página en Vercel

Cree un proyecto conectado al mismo repositorio:

| Campo | Valor |
|---|---|
| Framework | Vite |
| Directorio raíz | la raíz del repositorio (no `backend`) |
| Comando de construcción | `npm run build` |
| Directorio de salida | `dist` |
| Variable | `VITE_API_URL` = dirección de la API en Render |

Cada vez que se sube a `main`, Vercel publica. Las demás ramas generan una vista previa con su propia dirección: si quiere probar la API con esa vista previa, agregue su dirección a `CORS_ORIGINS`.

### 5.3 Después de publicar

1. Abra `https://<su-api>/api/estado`. Con datos reales debe decir `"demo": false` y `"tipo_datos": "reales"`.
2. Cree las cuentas reales (sección 7.5).
3. Ingrese a la página con una cuenta real y compruebe el panel.
4. Compruebe que no quedan cuentas `@demo.sia-t`. Con una base que ya no es de práctica, la API las borra sola al arrancar.

## 6. Base de datos

### 6.1 Tablas

Son 17 tablas, definidas una sola vez en `backend/etl/modelo_datos.py` (la API las crea al arrancar). El mismo esquema, en SQL de PostgreSQL, está en `backend/database/schema.sql`. La lista y las relaciones están en [arquitectura.md](arquitectura.md) y [modelo-entidad-relacion.md](modelo-entidad-relacion.md).

Las que más va a consultar:

| Tabla | Para qué |
|---|---|
| `estudiantes`, `matriculas` | Quién es cada estudiante y en qué grado está. Solo guarda código, nombres y un apellido |
| `notas`, `competencias` | Promedios por curso y por competencia, mes a mes |
| `predicciones`, `clasificaciones` | Nivel de riesgo calculado y la bitácora de cada clasificación |
| `alertas_riesgo`, `seguimientos`, `avisos_correo` | Alertas, lo que se hizo en cada una y los avisos por correo |
| `usuarios`, `usuario_grados` | Cuentas, roles y aulas de cada docente |
| `cargas`, `calidad_datos`, `retiros` | Bitácora de cargas, validaciones y estudiantes que dejaron el colegio |

La tabla `alertas` (sin «_riesgo») está en desuso: no la use ni la borre.

### 6.2 Pasar a PostgreSQL

1. Cree la base en el servicio gestionado y un usuario propio para SIA-T.
2. Cree las tablas ejecutando el esquema:
   ```powershell
   psql "host=<servidor> port=5432 dbname=<base> user=<usuario>" -f backend/database/schema.sql
   ```
3. Configure las variables `DB_*` y `USE_SQLITE_FALLBACK=false` en Render y en GitHub (sección 4).
4. Cargue los datos con `etl.cargar_cubicol` apuntando a esa base (sección 7.1).

No hay un programa que copie una base SQLite a PostgreSQL. La forma prevista es repetir las cargas desde las exportaciones de Cubicol. Pruébelo antes en una base de ensayo.

### 6.3 Copias de seguridad

Haga una copia **antes de cada carga de datos** y, además, una vez por semana.

**SQLite** (el archivo de `SQLITE_PATH`). Con la API detenida basta copiar el archivo. Con la API en marcha, use la copia segura de SQLite:

```powershell
cd backend
python -c "import sqlite3; o = sqlite3.connect('data/privado/sia_t_reales.db'); d = sqlite3.connect('data/privado/respaldo-2026-11-28.db'); o.backup(d); d.close(); o.close()"
```

Para restaurar, detenga la API, guarde el archivo dañado con otro nombre y copie la copia con el nombre original:

```powershell
Copy-Item data\privado\sia_t_reales.db data\privado\sia_t_reales.danado.db
Copy-Item data\privado\respaldo-2026-11-28.db data\privado\sia_t_reales.db -Force
```

**PostgreSQL.** Instale las herramientas de cliente de PostgreSQL (`pg_dump` y `pg_restore`).

```powershell
$env:PGPASSWORD = "<contraseña>"
pg_dump -h <servidor> -p 5432 -U <usuario> -d <base> -Fc -f respaldo-2026-11-28.dump
```

Para restaurar (en una base vacía o de ensayo, de preferencia):

```powershell
$env:PGPASSWORD = "<contraseña>"
pg_restore -h <servidor> -p 5432 -U <usuario> -d <base> --clean --if-exists respaldo-2026-11-28.dump
```

Reglas para las copias:

- La copia de una base con datos reales **contiene datos de menores**. Guárdela en un lugar con acceso restringido, nunca en el repositorio, en un correo ni en una carpeta compartida abierta.
- Guarde también, en el mismo lugar, la carpeta `backend/data/privado/` (contiene la relación entre nombres y códigos; sin ella no se pueden enlazar las cargas siguientes).
- Cada cierto tiempo, pruebe una restauración en una base de ensayo. Una copia que nunca se restauró no está comprobada.
- Los servicios gestionados ofrecen copias automáticas; actívelas además de las suyas.

## 7. Operación

### 7.1 Cargar las exportaciones de Cubicol

Cuándo: cada vez que el colegio entrega una exportación nueva (hoy, una por bimestre, que pide el Product Owner).

Las exportaciones son los archivos `.xls` del «Registro auxiliar» de Cubicol, uno por salón, curso y mes. Ponga todos los de una entrega en una carpeta (puede tener subcarpetas).

Desde `backend`, con el entorno activo y la base elegida:

```powershell
$env:SQLITE_PATH = "data/privado/sia_t_reales.db"      # o las variables DB_* de PostgreSQL
python -m etl.cargar_cubicol "C:\ruta\a\la\carpeta"
```

Opciones:

| Opción | Cuándo usarla |
|---|---|
| (ninguna) | Carga normal. Enlaza a cada estudiante con su código y agrega solo las notas que aún no están |
| `--como-base` | Solo la primera vez, con la base vacía: la lista de estudiantes sale de Cubicol y se asignan códigos nuevos. Antes guarda la base anterior como respaldo |
| `--salones-nuevos` | Cuando llegan salones que aún no están en la base: agrega a sus estudiantes con código nuevo. En los salones que ya existen no crea a nadie |
| `--carpetas A B` | Cargar solo esas subcarpetas de la carpeta indicada |
| `--etiqueta "texto"` | Nombre que lleva la carga en la bitácora |

Al terminar, el programa:

- muestra cuántas notas leyó, cuántas cargó, cuántas «ya estaban» y cuántas no cargó, y por qué;
- vuelve a calcular el nivel de riesgo y las alertas;
- **reconcilia** los archivos con la base. Si dice `RECONCILIACIÓN: correcta`, todo está. Si muestra diferencias, termina con error: no siga y avise al equipo;
- escribe en `backend/data/privado/cubicol_por_revisar.csv` a los estudiantes que no pudo enlazar con certeza. Para resolverlos, se indica su código en `backend/data/privado/cubicol_equivalencias.csv` y se repite la carga.

Es seguro repetir una carga: lo que ya estaba no se duplica.

### 7.2 Validación nocturna

Corre sola en GitHub Actions cada noche a las 02:00 de Lima (`.github/workflows/validacion-nocturna.yml`), y también en cada cambio de `backend/` y a pedido. Aplica 10 reglas de calidad (5 críticas y 5 avisos) y guarda el resultado en la tabla `calidad_datos`.

- Si falla una regla crítica, la ejecución queda en rojo y GitHub avisa por correo a quienes tienen acceso al repositorio.
- A pedido: pestaña **Actions**, tarea «Validación nocturna de datos», botón **Run workflow**. También el administrador puede usar el botón «Validar ahora» de la pantalla Datos.
- Desde la consola: `python -m etl.validar_datos` (con `--reporte ruta.md` guarda el reporte en Markdown).
- Con los secretos `DB_*` valida la base real; sin ellos, una base temporal de práctica. **Compruebe que los secretos estén puestos**, o la validación no revisará los datos reales.

### 7.3 Clasificación semanal

El nivel de riesgo se recalcula solo:

- La API revisa cada hora si pasaron 7 días desde la última clasificación y, si es así, clasifica.
- GitHub Actions lo hace cada lunes a las 06:00 de Lima (`.github/workflows/clasificacion-semanal.yml`).
- También ocurre al cargar datos y al cambiar el modelo.

A pedido, desde `backend`:

```powershell
python -m ml.clasificar_semanal --forzar
```

Sin `--forzar`, solo clasifica si pasaron 7 días. Cada clasificación queda en la tabla `clasificaciones` y se ve en la pantalla Datos. El modelo no se vuelve a entrenar en la clasificación: solo se aplica.

### 7.4 Registrar un retiro o traslado

Solo con la confirmación del Product Owner. Un estudiante que dejó el colegio no debe aparecer en la clasificación ni recibir alertas.

```powershell
python -m etl.registrar_retiro E-0036 traslado --confirmado "Product Owner, 28/11/2026"
python -m etl.registrar_retiro E-0036 retiro --ultimo-periodo 2026-06 --confirmado "Product Owner, 28/11/2026"
```

`E-0036` es un ejemplo: use el código del estudiante. Sus notas se conservan y siguen contando en los meses pasados. Después del registro se recalcula el riesgo.

### 7.5 Crear y restablecer cuentas

Desde `backend`, apuntando a la base que corresponda:

```powershell
python -m etl.crear_usuario --email docente@colegio.pe --nombre "Nombre Apellido" --rol docente --grado "3° Primaria" --grado "4° Primaria"
python -m etl.crear_usuario --email coordinacion@colegio.pe --nombre "Nombre Apellido" --rol coordinacion
python -m etl.crear_usuario --email docente@colegio.pe --restablecer
```

Los correos de arriba son ejemplos. Roles: `docente`, `coordinacion`, `psicologia`, `direccion` y `administrador`.

- La contraseña se pide por teclado, dos veces, y debe tener al menos 10 caracteres. No se escribe en el comando.
- `--grado` solo vale para docentes, se repite una vez por aula y debe escribirse igual que en la base (por ejemplo `3° Primaria`). Un docente necesita al menos un aula.
- `--restablecer` cambia la contraseña de una cuenta y cierra sus sesiones abiertas. Es lo que se hace cuando alguien olvida la suya.
- Entregue la contraseña inicial por un canal privado, y pida que la persona la cambie si el colegio lo decide así. No hay recuperación por correo.
- No hay un comando para borrar o desactivar una cuenta: consulte con el equipo del proyecto antes de tocar la tabla `usuarios`.

### 7.6 Generar alertas

Las alertas de riesgo alto se crean solas al final de cada clasificación. Para forzarlas, coordinación o el administrador usan el botón **Generar alertas ahora** de la pantalla Alertas (`POST /api/alertas/generar`). Es seguro repetirlo: no duplica.

Los avisos por correo a los tutores se guardan en la bandeja de la pantalla Alertas. Mientras `CORREO_MODO=prueba`, no salen por correo. Para pasar a `real` hacen falta la aprobación de la Dirección y las cinco variables `SMTP_*` (ver [alertas-y-seguimiento.md](alertas-y-seguimiento.md)).

### 7.7 Rutina sugerida

| Cuándo | Qué hacer |
|---|---|
| Cada día | Mirar que la tarea nocturna no esté en rojo (pestaña Actions) |
| Cada semana | Revisar la pantalla Datos (última clasificación y última validación). Hacer una copia de la base |
| Con cada entrega de Cubicol | Copia de la base, carga (7.1), revisar la reconciliación y la lista «por revisar» |
| Cuando el colegio avise | Cuentas nuevas o restablecidas (7.5) y retiros (7.4) |
| Cada trimestre | Probar una restauración de la copia (6.3) |

## 8. El modelo

La red neuronal se entrenó con una base pública y se aplica a los datos del colegio. El archivo `backend/models/red_neuronal_riesgo.joblib` guarda la red, su escalador y sus cortes. Los resultados están en [modelo-y-validacion.md](modelo-y-validacion.md).

**Cuándo reentrenar.** No es una tarea de rutina. Considérelo solo si:

- el colegio acumula uno o dos años completos de datos y el equipo decide entrenar con ellos;
- hay que cambiar la versión de `scikit-learn` (el archivo del modelo depende de ella);
- una validación del modelo muestra que dejó de acertar.

Reentrenar cambia el modelo del sistema: requiere la aprobación del Product Owner.

```powershell
python -m ml.entrenar_red_neuronal      # un minuto; escribe el modelo y data/red_neuronal_report.json
```

Al arrancar, la API detecta que cambió la versión del modelo y vuelve a calcular el riesgo de todos.

**Dónde están los cortes.** Son dos números que convierten la probabilidad de la red en los niveles medio y alto:

- los de la base pública están dentro del archivo del modelo;
- los ajustados con los datos del colegio están en `backend/data/umbrales_colegio.json`. Si el archivo existe, el sistema los usa con los datos reales (los datos de práctica conservan los de la base pública).

**Cómo medir sin cambiar nada.** Desde `backend`, con la base real:

```powershell
python -m ml.ajustar_cortes --medir
```

Conserva los cortes vigentes y vuelve a medir con los datos nuevos (cuánto detecta, cuántas de sus alertas aciertan). Sin `--medir`, el programa **ajusta** los cortes y cambia la configuración: hágalo solo si el Product Owner lo aprueba. Otros comandos útiles:

```powershell
python -m ml.comprobar_en_colegio       # aplica la red a los datos reales y compara con lo que pasó después
```

## 9. Seguridad y privacidad

El repositorio y la API son públicos. Los datos de los estudiantes son de menores de edad.

**Nunca van al repositorio:**

- listas de estudiantes, notas reales, DNI, teléfonos o correos de apoderados;
- archivos `.env`, contraseñas, `SECRET_KEY` o claves de SMTP;
- copias de la base de datos (`*.db`, `.dump`);
- la carpeta `backend/data/privado/` (git la ignora; no la fuerce con `git add -f`).

**La carpeta `backend/data/privado/`** guarda, solo en el equipo del proyecto: la base con datos reales, la relación entre nombres y códigos (`claves.csv`), las equivalencias de Cubicol y las listas por revisar. Trátela como información confidencial: acceso limitado, copia cifrada o en un lugar protegido.

**Regla de nombres:**

- el sistema identifica a cada estudiante por un código único; guarda nombres y un apellido, nunca DNI, fecha de nacimiento ni teléfonos;
- los textos de los documentos, de los avisos por correo y de las pruebas llevan códigos, no nombres;
- el número de WhatsApp del apoderado se escribe al enviar el comunicado y no se guarda;
- los datos de práctica (135 estudiantes ficticios) son los únicos que se usan en demostraciones y capacitaciones;
- el perfil del estudiante incluye datos de familia y salud: solo se carga con el consentimiento de los apoderados.

**Cuentas.** Las contraseñas se guardan con scrypt. Cada persona usa su cuenta, y la contraseña no se comparte. Las cuentas de demostración existen solo con datos de práctica. Más en [seguridad-y-roles.md](seguridad-y-roles.md).

**Límites conocidos:** no hay recuperación de contraseña por correo; no hay bitácora de accesos; el límite de intentos fallidos (5 en 15 minutos) se reinicia cuando la API se reinicia.

## 10. Solución de problemas

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| La página tarda cerca de un minuto en entrar y muestra «Conectando con el servidor…» | Render duerme el servicio gratuito | Espere. La siguiente vez responde rápido. Abra la API una vez antes de una sesión importante (por ejemplo, la capacitación) |
| La página dice «No se pudo conectar con el servidor» | La API está caída o `VITE_API_URL` apunta a otra dirección | Abra `https://<su-api>/api/estado`. Si no responde, revise el servicio en Render y sus registros (Logs). Si responde, revise `VITE_API_URL` en Vercel y vuelva a publicar |
| En la consola del navegador aparece un error de CORS | La dirección de la página no está en `CORS_ORIGINS` | Agregue esa dirección exacta (sin barra final) a `CORS_ORIGINS` en Render y reinicie |
| Todas las personas deben ingresar de nuevo cada cierto tiempo | Falta `SECRET_KEY` y la API se reinicia o duerme | Defina `SECRET_KEY` en Render (sección 4.1) |
| «Sesión terminó» a las 8 horas | Es normal: la sesión dura 8 horas | Volver a ingresar |
| «Correo o contraseña incorrectos» | Datos mal escritos o cuenta inexistente | Revise el correo. Si olvidó la contraseña, restablézcala (7.5) |
| Error 429 al ingresar | Más de 5 intentos fallidos en 15 minutos | Esperar 15 minutos |
| Error 403 al abrir una pantalla o un estudiante | El rol no tiene ese permiso, o el docente pide un aula que no es suya | Revise el rol y las aulas de la cuenta. La matriz está en [seguridad-y-roles.md](seguridad-y-roles.md). |
| El docente entra y ve «Todavía no tiene aulas asignadas» | La cuenta no tiene aulas, o el nombre del aula no coincide | Cree la cuenta de nuevo con `--grado` escrito igual que en la base |
| La carga de Cubicol rechaza archivos o muestra «no cargadas» | El archivo no tiene el formato del «Registro auxiliar» de Cubicol (otro reporte, columnas distintas o archivo dañado) | Pida de nuevo la exportación original, sin abrirla ni guardarla desde Excel. Revise los hallazgos que imprime el programa |
| La carga termina con `RECONCILIACIÓN: HAY DIFERENCIAS` | Alguna nota de los archivos no quedó en la base | No siga. Anote el curso y el periodo que indica y avise al equipo del proyecto |
| Hay estudiantes en `cubicol_por_revisar.csv` | No se pudieron enlazar con certeza | Indique su código en `cubicol_equivalencias.csv` y repita la carga |
| La pantalla Datos dice que no hay clasificaciones | Base nueva o sin notas | Cargue datos (7.1) o ejecute `python -m ml.clasificar_semanal --forzar` |
| Las alertas no aparecen después de cargar | No hay estudiantes en riesgo alto, o falló la generación | Pantalla Alertas, botón «Generar alertas ahora». Revise los registros de la API |
| La tarea nocturna está en rojo | Falló una regla crítica, o no puede conectarse a la base | Abra la ejecución en Actions y lea el reporte. Si es de conexión, revise los secretos `DB_*` |
| `ModuleNotFoundError` al ejecutar un comando | El entorno de Python no está activo, o se ejecutó fuera de `backend` | `cd backend` y `.venv\Scripts\Activate.ps1` |
| `python -m ...` falla con «No module named etl» | Se ejecutó desde otra carpeta | Ejecute siempre desde `backend` |
| La API en Render pierde los datos después de reiniciar | Está usando SQLite en un disco temporal | En producción use PostgreSQL (`USE_SQLITE_FALLBACK=false`) |

## 11. Pruebas

Desde `backend`, con el entorno activo:

```powershell
pip install -r requirements-dev.txt
pytest -q
```

Las pruebas (ingreso, matriz de acceso por rol, recorte por aula y alertas) usan una base de práctica temporal y nunca tocan `backend/data/privado/`. Deben pasar todas antes de publicar un cambio.

## 12. Qué falta validar

Este manual es la versión 1.0 y está pendiente de revisión por el encargado de TI del colegio. En particular, conviene que él confirme:

- que los comandos de la instalación funcionan en el equipo que usará;
- los valores de los paneles de Render y Vercel (sección 5);
- quién guardará las copias de seguridad y dónde (sección 6.3);
- quién recibe los avisos de la tarea nocturna (sección 7.2).
