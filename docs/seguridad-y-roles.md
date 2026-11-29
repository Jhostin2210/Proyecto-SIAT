# Seguridad y roles

Paquete 1.4.3 de la EDT, «Roles y accesos». La API exige iniciar sesión en todas sus rutas y aplica una matriz de acceso por rol. La página solo oculta lo que la API ya niega: aunque alguien llame a la API a mano, recibe el mismo 403.

## Roles

Son los cinco que define `ROLES` en `backend/etl/modelo_datos.py`.

| Rol | Quién es |
|---|---|
| `docente` | Tutor. Ve solo las aulas que tiene asignadas |
| `coordinacion` | Coordinación académica |
| `psicologia` | Psicología |
| `direccion` | Dirección |
| `administrador` | Encargado de TI del proyecto |

## Matriz de acceso

| Recurso | docente | coordinacion | psicologia | direccion | administrador |
|---|---|---|---|---|---|
| Inicio, Aulas, evolución por mes | solo sus aulas | todo | todo | todo | resumen sin fichas |
| Lista de estudiantes | solo sus aulas | sí | sí | sí | no |
| Ficha del estudiante (con perfil de familia y salud) y su PDF | solo sus aulas | sí | sí | sí | no |
| Evaluar estudiante (`GET /api/formulario`, `POST /api/evaluar`) | sí | sí | sí | no | no |
| Reevaluar aula (`POST /api/aulas/evaluar`) y exportar aula en CSV | sus aulas | sí | no | no | no |
| Modelo (`GET /api/modelo`) | sí | sí | sí | sí | sí |
| Cargas, calidad, historial de validaciones y clasificaciones | no | solo lectura | no | solo lectura | sí |
| Lista y detalle de alertas (`GET /api/alertas`, `GET /api/alertas/{id}`) | solo sus aulas | todas | todas | todas | no |
| Conteos de alertas por estado (`GET /api/alertas/resumen`) | solo sus aulas | sí | sí | sí | sí |
| Registrar seguimientos (`POST /api/alertas/{id}/seguimientos`) y cerrar alertas con motivo (`POST /api/alertas/{id}/cerrar`) | sus aulas | sí | sí | no | no |
| Generar alertas (`POST /api/alertas/generar`) | no | sí | no | no | sí |
| Bandeja de avisos por correo (`GET /api/avisos-correo`) | no | sí | no | no | sí |
| Ejecutar la validación (`POST /api/calidad/ejecutar`) y exportar las notas (`GET /api/exportar-csv`) | no | no | no | no | sí |

Detalles que la matriz no dice:

- **«Resumen sin fichas» del administrador:** ve los conteos por aula y por nivel (Inicio, Aulas, evolución), pero `GET /api/estudiantes` y las fichas le devuelven 403. En la página, las aulas no se abren para él.
- **El docente con otra aula:** si pide por la dirección una ficha, un PDF, un CSV o una reevaluación de un aula que no es suya, recibe 403. Una ficha que no existe también devuelve 403 (no 404) al docente, para que no pueda averiguar qué códigos existen. Si filtra una lista por un grado ajeno, la lista sale vacía.
- **Reevaluar un aula** recalcula el riesgo de todos los estudiantes (es una operación de la base completa); al docente solo se le devuelven los resultados de sus aulas.
- **Totales del docente en la evolución por mes:** se recalculan con sus aulas. El promedio total es el promedio de los promedios de sus aulas ponderado por estudiantes.
- **Rutas públicas:** `GET /` y `GET /api/estado`, que es reducido (conexión, tipo de datos, si hay cuentas de demostración); no incluye datos de estudiantes. El estado completo (`GET /api/estado/detalle`) pide sesión, de cualquier rol.

- **Alertas:** el docente que pide una alerta ajena o inexistente recibe 403; para seguimiento y cierre rige la misma regla de aula. Una alerta cerrada responde 409 a nuevos seguimientos y cierres. La ficha agrega el historial de alertas con las reglas de la ficha. Más en [alertas-y-seguimiento.md](alertas-y-seguimiento.md).

El recorte por aula se aplica después de la caché global de resultados, igual que el filtro por `grado`.

## Cómo viajan las contraseñas y los tokens

- **Contraseñas:** se guardan con **scrypt** (biblioteca estándar de Python, `n=16384, r=8, p=1`) y una sal aleatoria distinta por usuario; el formato guardado es `scrypt$n$r$p$sal$hash`. Se comparan con `hmac.compare_digest`. Mínimo 10 caracteres. Nunca se guardan ni se registran en claro.
- **Ingreso:** `POST /api/auth/login` con correo y contraseña. Si algo falla, la respuesta es siempre 401 «Correo o contraseña incorrectos», exista o no el correo (y tarda lo mismo).
- **Límite de intentos:** 5 intentos fallidos por IP y correo en 15 minutos; el sexto recibe 429 con `Retry-After`, y mientras dure el bloqueo no entra ni con la clave correcta. El contador vive en la memoria de cada proceso (se reinicia con el servidor).
- **Token:** `datos.firma` en base64url. `datos` lleva el id del usuario, el vencimiento (**8 horas**) y una huella de su contraseña; `firma` es HMAC-SHA256 con la clave `SECRET_KEY`. En cada pedido la API lee de nuevo al usuario en la base, así que borrar la cuenta o cambiarle la contraseña invalida sus tokens al instante.
- **Dónde lo guarda la página:** en `sessionStorage` (se borra al cerrar la pestaña) y lo manda en la cabecera `Authorization: Bearer …`. No usa cookies, por eso CORS va con `allow_credentials=False`. Ante un 401 la página borra el token y vuelve al ingreso. Las descargas (PDF y CSV) se piden con `fetch` y el mismo token.
- **Salir:** la página borra el token; `POST /api/auth/salir` no hace nada en el servidor (el token solo deja de valer al vencer o al cambiar la contraseña).

## Variables de entorno

| Variable | Para qué | Si falta |
|---|---|---|
| `SECRET_KEY` | Clave que firma los tokens. Use una cadena larga y aleatoria (por ejemplo `python -c "import secrets; print(secrets.token_urlsafe(48))"`) | Se genera una aleatoria al arrancar y se avisa en el log: **todas las sesiones se pierden en cada reinicio** |
| `CORS_ORIGINS` | Orígenes que pueden llamar a la API, separados por comas | `https://proyecto-siat.vercel.app,http://localhost:5173,http://localhost:4173` |
| `CORREO_MODO`, `SMTP_*`, `URL_PAGINA` | Avisos por correo a los tutores (ver [alertas-y-seguimiento.md](alertas-y-seguimiento.md)) | `prueba`: solo se guardan en la bandeja, no se envían |

**En Render hay que crear `SECRET_KEY`** antes de publicar esta versión. Sin ella la API funciona, pero cada vez que Render reinicia o duerme el servicio (plan gratuito) todos los usuarios deben volver a ingresar. Si se cambia `SECRET_KEY`, también se cierran todas las sesiones.

`npm run dev` levanta la página en el puerto 3000, que no está en la lista por defecto. Para probar en local use `npx vite --port 5173` o agregue `http://localhost:3000` a `CORS_ORIGINS`.

## Cuentas de demostración (solo datos de práctica)

Cuando la base es de práctica, `preparar_base()` crea una cuenta por rol, con correos `@demo.sia-t` y contraseñas **públicas a propósito**. El docente de demostración atiende las dos primeras aulas que existan (en la práctica, 3° y 4° Primaria).

| Rol | Correo | Contraseña |
|---|---|---|
| docente | `docente@demo.sia-t` | `demo-docente-2026` |
| coordinacion | `coordinacion@demo.sia-t` | `demo-coordinacion-2026` |
| psicologia | `psicologia@demo.sia-t` | `demo-psicologia-2026` |
| direccion | `direccion@demo.sia-t` | `demo-direccion-2026` |
| administrador | `administrador@demo.sia-t` | `demo-administrador-2026` |

La pantalla de ingreso muestra los botones «Entrar como…» solo si `GET /api/estado` dice `demo: true`.

Una base **es de práctica** si tiene cargas, la última es de práctica y nunca hubo una carga de datos reales (`es_base_de_practica` en `backend/etl/cuentas.py`). En cualquier otro caso:

- no se crean cuentas de demostración;
- al arrancar, las que ya existieran se **borran**;
- aunque sigan en la base, no pueden iniciar sesión ni usar un token anterior.

Esto cubre el momento en que se carguen los datos reales sobre una base que antes era de práctica.

## Crear cuentas reales

Desde la carpeta `backend`, con las variables de entorno de la base que corresponda (`SQLITE_PATH`, o `USE_SQLITE_FALLBACK=false` y `DB_*` para PostgreSQL):

```powershell
python -m etl.crear_usuario --email tutor@colegio.pe --nombre "Nombre Apellido" --rol docente --grado "3° Primaria" --grado "4° Primaria"
python -m etl.crear_usuario --email coordinacion@colegio.pe --nombre "Nombre Apellido" --rol coordinacion
python -m etl.crear_usuario --email tutor@colegio.pe --restablecer
```

- La contraseña se pide por teclado (`getpass`), dos veces, y debe tener al menos 10 caracteres. No se acepta por argumento, así que no queda en el historial ni en los logs.
- `--grado` solo vale para docentes y debe escribirse igual que en las matrículas (`3° Primaria`). Un docente necesita al menos uno; el programa avisa si ese grado no existe en la base.
- Los correos `@demo.sia-t` están reservados.
- `--restablecer` cambia la contraseña de una cuenta existente y cierra sus sesiones abiertas.

La tabla `usuario_grados` guarda las aulas de cada docente (ver [modelo-entidad-relacion.md](modelo-entidad-relacion.md)).

## Pruebas

`backend/tests/` (pytest sobre una base de práctica temporal; ver el README para correrlas): ingreso correcto e incorrecto, 401 sin token, token vencido o alterado, límite de intentos, la matriz completa (cada rol contra cada endpoint), el recorte por aula del docente (listas, ficha, PDF, CSV), el administrador sin fichas y que las cuentas de demostración no se crean con una base que no es de práctica. Cuentan para el paquete 1.6.1.

## Qué falta

- **Crear las cuentas reales con el colegio** (quién es docente de qué aula, quiénes son coordinación, psicología y dirección, y quién administra): es el 10 % que falta del paquete 1.4.3. Se hace con `etl.crear_usuario` y entregando a cada persona su contraseña inicial por un canal privado.
- Crear `SECRET_KEY` en Render antes de publicar (ver arriba).
- Después de cargar los datos reales, comprobar que `GET /api/estado` dice `demo: false` y que no quedan cuentas `@demo.sia-t`.
- Límites conocidos: el contador de intentos es por proceso y, detrás del proxy de Render, la IP vista puede ser la del proxy (en ese caso el límite actúa por correo); no hay recuperación de contraseña por correo (la restablece el administrador con la línea de comandos); no hay bitácora de accesos.
