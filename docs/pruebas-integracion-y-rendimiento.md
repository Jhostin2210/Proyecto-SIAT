# Pruebas de integración, rendimiento y navegadores

Paquetes 1.6.1 «Pruebas de integración y rendimiento» y 1.4.2.2 «Desarrollo del tablero» (parte de compatibilidad) de la EDT; requisitos RNF-02 (rendimiento del tablero), RNF-06 (compatibilidad con navegadores) y RNF-07 (capacidad). Ejecutadas el 28/11/2026 sobre la rama `pruebas`, con una base de práctica temporal (135 estudiantes ficticios) y cuentas de demostración. Nunca se abrió `backend/data/privado/` ni la carpeta de las exportaciones reales.

## Cómo repetirlas

Desde la carpeta `backend`, con el entorno de Python activo:

```powershell
pytest -q                                   # todas: unitarias e integración (73)
pytest -q -m integracion                    # solo la cadena completa (25)
pytest -q -m "not integracion"              # solo las rápidas (48)

python pruebas/rendimiento.py               # levanta uvicorn (1 worker) con base de práctica y mide 1, 10, 25 y 50 usuarios
python pruebas/rendimiento.py --pausa 0 --usuarios 10,50 --etiqueta estres     # prueba de estrés, sin pausas
python pruebas/rendimiento.py --solo-estado https://proyecto-siat.onrender.com  # 5 pedidos a /api/estado, sin carga
```

Las pruebas de navegador (`backend/pruebas/navegador/`) necesitan `puppeteer-core`, que no es dependencia del proyecto: instálelo en una carpeta aparte y apunte `PUP_DIR` a ella. Para Firefox: `npx @puppeteer/browsers install firefox@stable --path <carpeta>` y `FIREFOX_PATH` con su `firefox.exe`.

```powershell
# API de práctica en el puerto 8765 y la página construida con VITE_API_URL=http://127.0.0.1:8765 y servida con «vite preview --port 4180»
node backend/pruebas/navegador/carga_pagina.mjs http://localhost:4180/ http://127.0.0.1:8765 salida.json 10
node backend/pruebas/navegador/prueba_humo.mjs <chrome|edge|firefox> http://localhost:4180/ http://127.0.0.1:8765 <carpeta de capturas> salida.json
```

Los resultados en JSON quedan en `backend/pruebas/resultados/`.

## 1. Pruebas automáticas (pytest)

Total: **73 pruebas, todas aprobadas** (48 de la etapa anterior más 25 de integración).

| Módulo | Pruebas | Qué cubre |
|---|---|---|
| `tests/test_autenticacion.py` | 20 | Ingreso, tokens, límite de intentos, cuentas de demostración |
| `tests/test_matriz_acceso.py` | 8 | Qué rol ve cada endpoint y cada aula |
| `tests/test_alertas.py` | 20 | Generación idempotente, seguimiento, cierre, avisos por correo, retirados |
| `tests/test_integracion.py` (marcador `integracion`) | 25 | La cadena completa, descrita abajo |

Casos de `test_integracion.py`, sobre una base nueva:

| Caso | Qué comprueba | Criterio | Resultado |
|---|---|---|---|
| INT-01 | Se generan datos de práctica nuevos (sin leer claves reales) | 135 estudiantes con código `P-` | Aprobado |
| INT-02 | Carga y reconciliación | Todas las notas leídas se cargan; sin diferencias | Aprobado (7 905 notas) |
| INT-03 | Validación de calidad | 10 reglas; 0 críticas | Aprobado |
| INT-04 | Cálculo de riesgo | Clasifica a los 135 con el modelo; mismo resultado al recalcular | Aprobado |
| INT-05 | Alertas | Una por estudiante en riesgo alto; generar otra vez no crea más | Aprobado |
| INT-06 | Ingreso de cada rol (5 casos) | Token válido y perfil del rol | Aprobado |
| INT-07 | `/api/estado` público | Conectada, tipo «práctica», 5 cuentas demo | Aprobado |
| INT-08 | Consistencia de Inicio | Total de estudiantes = suma por aula = clasificados; por nivel igual | Aprobado |
| INT-09 | Evolución | Último mes coincide con Inicio y con la suma por aula | Aprobado |
| INT-10 | Alertas frente a riesgo alto | Alertas abiertas = estudiantes en riesgo alto | Aprobado |
| INT-11 | Listas y ficha por rol (4 casos) | Lista no vacía; ficha coincide con la lista | Aprobado |
| INT-12 | PDF | Empieza con `%PDF`, termina con `%%EOF`, para riesgo alto, medio y bajo; el administrador recibe 403 | Aprobado |
| INT-13 | CSV por aula | Cabeceras esperadas, filas del aula; el CSV de notas no trae columnas de nombres | Aprobado |
| INT-14 | Modelo y calidad | Rol docente ve el modelo y no la calidad | Aprobado |
| INT-15 | Seguimiento y cierre | La alerta pasa a «en seguimiento» y luego «cerrada»; el administrador no puede | Aprobado |
| INT-16 | Segunda carga | 0 notas nuevas, todas «repetidas», sin diferencias, sin alertas duplicadas | Aprobado |
| INT-17 | Retiro | `registrar` saca al estudiante de la clasificación actual (135 a 134) y de las aulas; su ficha da 404; los meses pasados lo siguen contando | Aprobado |

## 2. Rendimiento de la API

**Dónde se midió:** en la máquina local del equipo, con la API (1 worker de uvicorn) y los usuarios simulados en el mismo equipo, base de práctica de 135 estudiantes. **No es el plan gratuito de Render** (arranque en frío de cerca de un minuto, riesgo RI-02): sus cifras no se pueden trasladar tal cual.

**Mezcla de uso:** 50 % abre Inicio (5 pedidos en paralelo, como la página: estado, aulas, estudiantes, evolución, resumen de alertas), 20 % una ficha, 10 % un PDF y 20 % la lista de alertas; pausa media de 0,5 s entre acciones. Cuatro roles con ficha, repartidos en partes iguales. Cada escenario dura 30 s.

**Umbral:** RNF-02 y paquete 1.4.2.2, «carga en menos de 3 segundos»; aquí, p95 menor de 3 000 ms en todos los endpoints y sin errores.

| Usuarios | Pedidos | Errores | Pedidos/s | Inicio completo p50 / p95 / p99 (ms) | Peor p95 de un endpoint (ms) | PDF p95 (ms) | Cumple |
|---|---|---|---|---|---|---|---|
| 1 | 183 | 0 | 6,0 | 16 / 21 / 58 | 20 | 10 | Sí |
| 10 | 1 749 | 0 | 57,1 | 28 / 63 / 132 | 53 | 29 | Sí |
| 25 | 3 960 | 0 | 128,9 | 72 / 365 / 503 | 280 | 249 | Sí |
| 50 | 6 714 | 0 | 218,0 | 130 / 731 / 4 522 | 610 | 429 | Sí en p95; el p99 de Inicio pasa de 3 s |

Prueba de estrés, sin pausas entre acciones (cada usuario pide sin parar):

| Usuarios | Pedidos | Errores | Pedidos/s | Inicio completo p50 / p95 / p99 (ms) | Peor p95 de un endpoint (ms) | Cumple |
|---|---|---|---|---|---|---|
| 10 | 8 321 | 0 | 276,9 | 136 / 258 / 332 | 196 | Sí |
| 50 | 5 160 | 0 | 170,2 | 920 / 3 473 / 5 398 | 2 358 | No: el p95 de Inicio pasa de 3 s |

Lectura: con los 16 usuarios previstos (RNF-07) y también con 50 usuarios con uso normal, la API responde muy por debajo de 3 s y sin errores. Solo cuando 50 usuarios piden sin descanso (algo que una persona no hace) se supera el umbral. Los detalles por endpoint están en `backend/pruebas/resultados/rendimiento.json` y `rendimiento-estres.json`.

**Error real encontrado y corregido.** En la primera pasada, `GET /api/evolucion` tardaba cerca de 1 s con un solo usuario y 7 s (p50) con 10 usuarios: recalculaba la evolución de todos los meses en cada pedido, y es parte de Inicio. Ahora se calcula una vez por cada versión de los datos y se guarda en la misma memoria de `_resultados()` (`backend_api.py`), que se renueva con cada carga o clasificación. Con el cambio: 20 ms con un usuario y 45 ms (p95) con 10. No cambia el modelo, los cortes ni la clasificación.

### Latencia real contra producción

Una sola medición, 5 pedidos secuenciales a `GET /api/estado` (público, sin datos de estudiantes), desde la máquina local, el 28/11/2026:

| Pedido | 1.° | 2.° | 3.° | 4.° | 5.° |
|---|---|---|---|---|---|
| Latencia (ms) | 46 413 | 189 | 177 | 191 | 185 |

El primer pedido despertó a la API (arranque en frío de 46 s, el riesgo RI-02 ya documentado); con la API despierta la respuesta tarda cerca de 0,18 s. No se hizo nada más contra producción. El plan gratuito de Render duerme la API tras un rato sin uso, así que el primer acceso del día puede tardar casi un minuto: por eso el criterio de 3 s del tablero solo se puede comprobar de verdad con la base gestionada del paquete 1.5.1.

## 3. Carga de la página en el navegador

Build de producción servida con `vite preview`, Chrome 158 (modo sin ventana), sesión iniciada, sin caché, 10 cargas por caso. Se mide hasta que Inicio muestra los indicadores («Estudiantes evaluados»).

| Dispositivo | Red | Media (ms) | p95 (ms) | Resultado |
|---|---|---|---|---|
| Escritorio (1280) | Local, sin limitar | 431 | 2 155 | Aprobado |
| Escritorio (1280) | 4 Mbit/s y 60 ms | 1 103 | 1 117 | Aprobado |
| Móvil (390) | Local, sin limitar | 291 | 422 | Aprobado |
| Móvil (390) | 4 Mbit/s y 60 ms | 1 099 | 1 126 | Aprobado |

El p95 de 2 155 ms del primer caso es la primera carga tras arrancar la API, que calcula los resultados una vez (las otras 9 cargas: 211 a 268 ms). Es otra razón para que la clasificación y el calentamiento ocurran fuera del horario de clase. La conexión limitada es una aproximación; la medición de RNF-02 con la conexión real del colegio (15 días de uso) pertenece al piloto.

## 4. Navegadores (paquete 1.4.2.2, RNF-06)

Prueba de humo automatizada con puppeteer-core: Chrome 158, Edge 158 y Firefox 161 (las versiones actuales), en escritorio (1280) y móvil (390), con la cuenta de coordinación de demostración. En cada paso se captura la pantalla, se registran los errores de consola y se comprueba que la página no se desborde a los lados. Evidencia: capturas de cada paso (`capturas-navegadores/<navegador>/`, fuera del repositorio) y `backend/pruebas/resultados/humo-*.json`.

| Paso | Chrome esc. | Chrome móvil | Edge esc. | Edge móvil | Firefox esc. | Firefox móvil |
|---|---|---|---|---|---|---|
| Ingreso con cuenta demo | OK | OK | OK | OK | OK | OK |
| Inicio | OK | OK | OK | OK | OK | OK |
| Aulas | OK | OK | OK | OK | OK | OK |
| Estudiantes | OK | OK | OK | OK | OK | OK |
| Ficha | OK | OK | OK | OK | OK | OK |
| Descarga del PDF (válido, `%PDF`) | OK | OK | OK | OK | OK | OK |
| Alertas: registrar un seguimiento | OK | OK | OK | OK | OK | OK |
| Modo oscuro | OK | OK | OK | OK | OK | OK |
| Cerrar sesión | OK | OK | OK | OK | OK | OK |

Errores de consola: ninguno en los tres navegadores.

**Error real encontrado y corregido.** En móvil (390 px), la pantalla Inicio se desbordaba a los lados (la página medía 684 px) en Chrome y en Firefox: el bloque «Riesgo por aula» y «Requieren atención» empujaba el ancho porque la cuadrícula de una columna no limitaba el contenido. Se corrigió con `grid-cols-1` en `src/vistas/Inicio.tsx`; ahora la página mide 390 px en todas las pantallas. La comprobación de desborde quedó en la prueba de humo.

Observación sin cambio: en Firefox el cambio a modo oscuro tarda cerca de 0,7 s en terminar la transición de colores; una captura tomada antes mostró una tarjeta aún clara. El estado final es correcto, no es un defecto.

## 5. Integración continua

`.github/workflows/pruebas.yml`, en cada push y pull request a cualquier rama:

| Trabajo | Qué hace |
|---|---|
| `pytest` | Python 3.12, instala `requirements.txt` y `requirements-dev.txt`, corre `pytest -q` (incluidas las de integración). Sin secretos: las pruebas crean su base temporal con datos de práctica |
| `pagina` | Node 20, `npm ci` y `npm run build` |

No se tocaron los dos flujos existentes (validación nocturna y clasificación semanal). El resultado aparece en la pestaña Actions del repositorio la primera vez que se suba la rama.

## Lo que estas pruebas no cubren

- Pruebas con docentes (uso real, facilidad de uso): paquete 1.4.2.3.
- Producción con datos reales, base gestionada, disponibilidad en horario escolar y los 15 días de medición del RNF-02 con la conexión del colegio: paquete 1.5.1.
- El rendimiento en el plan gratuito de Render: solo se midió el endpoint público `/api/estado` una vez.
- Safari y navegadores móviles reales: las pruebas de móvil usan el ancho de 390 px, no un teléfono.
- La calidad del modelo (ver [modelo-y-validacion.md](modelo-y-validacion.md)) ni los datos reales del colegio.
