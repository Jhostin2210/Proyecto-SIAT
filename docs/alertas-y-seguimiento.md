# Alertas y seguimiento

Paquete 1.4.1 de la EDT, «Motor de alertas». Antes el sistema solo tenía una lista de estudiantes en riesgo alto (un filtro), el comunicado al apoderado por WhatsApp sin registro y el PDF. Ahora cada estudiante que queda en riesgo alto genera una **alerta** que alguien atiende, deja constancia de lo que se hizo y cierra con un motivo. Este documento no contiene datos de ningún estudiante.

## Cómo se generan

- Las alertas **se derivan del nivel que ya calculó el sistema**. No cambian el modelo, los cortes ni la clasificación (SC-16 incluida).
- `generar_alertas(engine)` está en `backend/etl/alertas.py`. Toma el informe de cada estudiante en su periodo actual (`informes()` de `riesgo.py`, que ya deja fuera a los retirados) y crea una alerta por cada uno que esté en «Riesgo alto» y todavía no la tenga **para ese periodo**.
- Es **idempotente**: hay una sola alerta por estudiante y periodo (`uq_alerta_estudiante_periodo`), así que llamarla dos veces no duplica nada. Un estudiante cuya alerta ya se cerró no genera otra en el mismo periodo; si vuelve a estar en riesgo alto en un periodo nuevo, nace una alerta nueva.
- Se ejecuta al final de `calcular_riesgo`, es decir, en la carga de datos, al reevaluar un aula, en la clasificación semanal y al cambiar el modelo. Si falla, se imprime el error en el log y la clasificación, que ya quedó guardada, no se interrumpe. También se ejecuta al arrancar la API (`preparar_base()`), y coordinación o el administrador pueden forzarla con `POST /api/alertas/generar` (botón «Generar alertas ahora»).
- El **motivo** de la alerta es el resumen del informe (por ejemplo «Riesgo alto en Álgebra y Lenguaje; riesgo medio en Historia»).
- La tabla antigua `alertas` (prediccion_id, mensaje, atendida, fecha) **queda en desuso**: no se usa, no se alteró y no se borró. No hay migraciones: `crear_tablas` crea las tablas nuevas al arrancar.

## Estados

| Estado | Significado |
|---|---|
| `nueva` | Recién creada, sin seguimientos |
| `en_seguimiento` | Tiene al menos un seguimiento; pasa a este estado sola al registrar el primero |
| `cerrada` | Una persona la cerró con un motivo (queda quién y cuándo) |

**La alerta nunca se cierra sola.** Si un estudiante con alerta abierta deja de estar en riesgo alto (o lo retiran), la alerta sigue abierta y la vista muestra «Ya no está en riesgo alto» para que una persona la cierre con su motivo. Una alerta cerrada no admite más seguimientos.

Tipos de seguimiento: entrevista con el estudiante, comunicación con el apoderado, derivación a psicología, reforzamiento, reunión con coordinación y otro. Cada uno lleva un detalle (máximo 1 000 caracteres; no escribir datos de salud ni de la familia) y, si se desea, una próxima revisión.

## Quién hace qué

| Acción | docente | coordinacion | psicologia | direccion | administrador |
|---|---|---|---|---|---|
| Ver la lista y el detalle de alertas (`GET /api/alertas`, `/{id}`) | solo sus aulas | todas | todas | todas | no (403) |
| Ver conteos por estado (`GET /api/alertas/resumen`) | solo sus aulas | sí | sí | sí | sí |
| Registrar seguimientos (`POST /api/alertas/{id}/seguimientos`) | sus aulas | sí | sí | no | no |
| Cerrar con motivo (`POST /api/alertas/{id}/cerrar`) | sus aulas | sí | sí | no | no |
| Generar alertas (`POST /api/alertas/generar`) | no | sí | no | no | sí |
| Bandeja de avisos por correo (`GET /api/avisos-correo`) | no | sí | no | no | sí |

Decisión de diseño: el docente **sí puede cerrar** las alertas de sus aulas porque es el tutor que conoce el caso; siempre debe escribir un motivo, que queda en la línea de tiempo. Si el colegio prefiere que solo cierren coordinación y psicología, es cambiar los roles de `cerrar_alerta`. Dirección consulta pero no escribe.

Un docente que pide una alerta de otra aula, o una que no existe, recibe el mismo 403 (no puede averiguar qué números existen). La ficha del estudiante (`GET /api/estudiantes/{codigo}`) agrega `alertas` con su historial y seguimientos, con las mismas reglas de acceso de la ficha.

En el comunicado al apoderado de la ficha hay un botón **«Registrar que se envió»** que crea un seguimiento de tipo `comunicacion_apoderado` («Se envió el comunicado al apoderado por WhatsApp»). **No guarda el número de teléfono ni el texto del mensaje.** Aparece solo para quien puede registrar seguimientos y si el estudiante tiene una alerta abierta.

## Correo a los tutores

Al crear alertas, el sistema guarda **un aviso por tutor** (usuario con rol `docente` y el aula en `usuario_grados`) que resume sus alertas nuevas. Por privacidad el texto lleva solo cantidades, aula y códigos, nunca nombres ni datos de familia o salud:

```
Hay 3 alertas nuevas de riesgo alto en 4° Primaria (códigos P-0022, P-0023, P-0026).

Revise el sistema: https://proyecto-siat.vercel.app
```

Todos los avisos quedan en la tabla `avisos_correo` (la bandeja de salida: destinatario, asunto, cuerpo, fecha, modo, si se envió y el error si falló), visible en la pestaña «Avisos por correo» de la vista Alertas para coordinación y administrador.

| Variable | Para qué | Por defecto |
|---|---|---|
| `CORREO_MODO` | `prueba`: el aviso solo se guarda en `avisos_correo` con `enviado = false`. `real`: además se envía por SMTP | `prueba` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USUARIO`, `SMTP_CLAVE`, `SMTP_REMITENTE` | Servidor de correo (solo modo real). Se usa `smtplib` con STARTTLS; no hay dependencias nuevas | sin valor |
| `URL_PAGINA` | Enlace que lleva el aviso | `https://proyecto-siat.vercel.app` |

En modo real, si falta alguna variable SMTP o el servidor falla, el aviso se guarda con `enviado = false` y el error, y la generación de alertas continúa. No se reintenta solo.

## Lo que falta

- **Aprobación de la Dirección** para el envío real a los correos del colegio (solicitud SC-09, riesgo RI-09). Mientras tanto, producción debe quedarse en `CORREO_MODO=prueba`.
- Crear las cuentas reales de los tutores con su correo del colegio y sus aulas (`etl.crear_usuario`); sin ellas no hay a quién avisar.
- **Pruebas con docentes y coordinación** de los tipos de seguimiento, del texto del aviso y de quién debe cerrar alertas.
- Un reintento de los avisos que fallaron y un recordatorio de las próximas revisiones vencidas, que no se hicieron en este paquete.

## Pruebas

`backend/tests/test_alertas.py` (paquete 1.6.1) cubre: generación idempotente, solo riesgo alto, retirados, alerta abierta que ya no está en riesgo alto, matriz de acceso de los cinco roles, docente limitado a sus aulas, seguimiento que cambia el estado, cierre con motivo obligatorio, aviso en modo prueba sin nombres de estudiantes, y modo real con SMTP simulado (envío correcto, fallo registrado y variables faltantes). Todas usan bases de práctica temporales.
