# Plan de capacitación de SIA-T

Paquete 1.5.4 de la EDT. Describe cómo se capacita a las personas del colegio que usarán el sistema.

| Dato | Valor |
|---|---|
| Versión | 1.0 |
| Fecha | 28/11/2026 |
| Estado | Pendiente de confirmación por el colegio |
| Sistema | SIA-T, Sistema Inteligente de Alerta Temprana (I.E.P. Peruano Francés) |

## 1. Datos de la capacitación

Estos datos salen del plan de comunicaciones del proyecto (comunicación PC-10, programada para el Sprint 6). La fecha y el lugar los debe confirmar el colegio.

| Dato | Valor |
|---|---|
| Qué | Capacitación de dos horas y entrega de manuales |
| Fecha prevista | 14/04/2027 (miércoles) |
| Hora | Por confirmar con el colegio |
| Formato | Taller presencial |
| Lugar | Por confirmar (idealmente, con equipos conectados a internet) |
| Duración | 120 minutos |
| Responsable | Jhostin Galarza, Director del proyecto |
| Constancia | Lista de asistencia |
| A quiénes | Tutores y coordinadores; también el encargado de soporte de TI |

**Antes de la capacitación**, en marzo de 2027 (Sprint 5, del 01 al 26 de marzo), tres docentes tutores prueban el sistema en un piloto real. Lo que ellos encuentren sirve para ajustar los manuales y los ejercicios de esta capacitación. El Product Owner los convoca (convocatoria prevista para el 20/01/2027).

## 2. Objetivo

Al terminar la capacitación, cada participante podrá usar SIA-T en su trabajo diario, según su rol:

1. Ingresar y salir del sistema con su cuenta.
2. Leer el panel de Inicio y el nivel de riesgo (alto, medio y bajo).
3. Encontrar a un estudiante y leer su ficha.
4. Atender una alerta: registrar un seguimiento y cerrarla con un motivo.
5. Enviar el comunicado al apoderado por WhatsApp y registrar que se envió.
6. Cuidar los datos de los estudiantes: qué no escribir y qué no compartir.

Objetivo de la sesión: que **al menos 4 de cada 5 participantes** respondan bien 4 de las 5 preguntas prácticas de la evaluación (sección 8).

## 3. Participantes

Los grupos salen del registro de interesados del proyecto. No se listan personas: la lista nominal de asistentes la completa el colegio.

| Rol | Quiénes | Cuántos | Qué necesita aprender |
|---|---|---|---|
| Docente tutor | Tutores y auxiliares de aula | Hasta 16 personas | Panel, aula, ficha, alertas, comunicado y evaluar un caso |
| Coordinación | Coordinación de Ciencias y de Letras | 2 personas | Todo lo del tutor, más ver todas las aulas, la bandeja de avisos y la pantalla Datos |
| Psicología | Psicología | Por confirmar | Alertas, derivaciones, ficha y evaluar un caso |
| Dirección | Promotora Directora | Por confirmar | Panel, aulas, consulta de alertas y pantalla Datos |
| Soporte de TI | Encargado de soporte de TI | 1 persona | Pantalla Datos, validar y exportar, y el manual técnico |

Se invita a todos, pero el plan comprometido es con tutores y coordinadores. Psicología y Dirección se confirman con el colegio.

## 4. Requisitos previos

Responsables y fecha límite en la sección 10. Todo debe estar listo **una semana antes**.

| Requisito | Detalle | Cómo se comprueba |
|---|---|---|
| Cuentas creadas | Una cuenta por participante, con su rol y, en los docentes, sus aulas. Se crean con `etl.crear_usuario` (ver el manual técnico) | Cada participante ingresó al menos una vez antes de la sesión |
| Contraseñas entregadas | Por un canal privado, no en la sesión | El responsable de datos las entrega y lo anota |
| Copia de práctica | Una copia del sistema con **datos de práctica** (estudiantes ficticios) y las cuentas de demostración, solo para los ejercicios. Los ejercicios no usan datos reales | Se ingresa con «Entrar como…» y se ven las cinco cuentas |
| Equipos | Un equipo con navegador (Chrome o Edge actualizado) por cada una o dos personas. Los celulares sirven para la parte móvil | El encargado de TI abre la página en cada equipo |
| Conexión | Internet estable en el lugar, para todos los equipos a la vez | Prueba de carga con todos los equipos conectados |
| API despierta | Render duerme el servicio gratuito: se abre la página **10 minutos antes** de empezar para que no haya esperas | La pantalla de ingreso carga en segundos |
| Proyector | Para mostrar el paso a paso | Prueba el día anterior |
| Materiales | Guía rápida impresa, manual de usuario y hojas de asistencia y de encuesta | Lista de la sección 7 |
| Datos reales | Si ya hay datos reales cargados, la copia de práctica es una instalación aparte. Las cuentas de demostración no existen con datos reales | El equipo confirma cuál es cuál |

## 5. Agenda de 120 minutos

| Hora | Min | Bloque | Qué se hace |
|---|---|---|---|
| 0:00 | 10 | 1. Bienvenida | Para qué sirve SIA-T, qué no hace (no cambia notas, no reemplaza al docente) y cómo se cuidan los datos. Se reparte la guía rápida |
| 0:10 | 15 | 2. Ingresar y leer el panel | Ingreso, salida, niveles de riesgo, cifras de Inicio, evolución por mes. **Práctica 1** |
| 0:25 | 20 | 3. Aula, búsqueda y ficha | Ver un aula, buscar un estudiante, leer la ficha, descargar el PDF. **Práctica 2** |
| 0:45 | 20 | 4. Alertas | Estados, registrar un seguimiento, cerrar con motivo. Qué no escribir. **Práctica 3** |
| 1:05 | 5 | Pausa | |
| 1:10 | 15 | 5. Comunicado al apoderado | Revisar el mensaje, abrir WhatsApp, registrar que se envió. Privacidad. **Práctica 4** |
| 1:25 | 15 | 6. Evaluar un caso y pantalla Datos | Formulario de evaluación (docentes, coordinación y psicología); pantalla Datos (coordinación, dirección y TI). **Práctica 5**, por rol |
| 1:40 | 15 | 7. Evaluación | Cinco preguntas prácticas y encuesta corta (sección 8) |
| 1:55 | 5 | 8. Cierre | Dudas, a quién pedir ayuda, lista de asistencia |

Cómo se conduce cada bloque:

- Primero se muestra (3 a 5 minutos, en el proyector) y luego **cada participante practica en su equipo**. Es más tiempo de práctica que de exposición.
- Se trabaja en parejas cuando hay menos equipos que personas: uno maneja, el otro lee la guía, y a la mitad cambian.
- El equipo del proyecto recorre las mesas. Se pide a los asistentes que anoten sus dudas en la hoja de encuesta.

## 6. Ejercicios por rol

Se hacen en la **copia de práctica** con las cuentas de demostración. Los resultados esperados son los de la copia de práctica al 28/11/2026; si los datos de práctica cambian, el equipo actualiza esta tabla.

### Ejercicios para todos

| N.º | Ejercicio | Resultado esperado |
|---|---|---|
| 1 | Entre con su cuenta, mire el panel de Inicio y diga cuántos estudiantes están en riesgo alto | Dice la cifra de la tarjeta «Riesgo alto». El docente de demostración ve 4 (1 de 3.° y 3 de 4.° de primaria) |
| 2 | En la evolución por mes, pulse otro mes y diga si el riesgo alto sube o baja | Identifica el color de la flecha: rojo si empeora, verde si mejora |
| 3 | Salga y vuelva a ingresar | Cierra y abre sesión sin ayuda |

### Docente tutor

| N.º | Ejercicio | Resultado esperado |
|---|---|---|
| D1 | Abra su aula y ubique al estudiante con más riesgo | Abre Aulas y el aula, y nombra al primero de la lista |
| D2 | Busque a un estudiante por parte del nombre y filtre por nivel Alto | La lista queda reducida a los estudiantes que cumplen |
| D3 | En la ficha, encuentre el curso con menor nota y la acción recomendada n.º 1 | Señala la fila del curso y lee la primera acción |
| D4 | Descargue el reporte en PDF de un estudiante | El PDF se descarga y se abre |
| D5 | Abra la alerta de un estudiante, registre una «Comunicación con el apoderado» con un detalle sin datos de salud ni de familia | La alerta pasa a «En seguimiento» y el seguimiento aparece en la línea de tiempo |
| D6 | Cierre una alerta con un motivo | La alerta queda «Cerrada» con su motivo, y ya no admite seguimientos |
| D7 | Prepare el comunicado al apoderado de un estudiante en riesgo alto, edítelo y regístrelo como enviado, sin enviarlo a una persona real | Se abre la ventana, el mensaje se edita, y queda el seguimiento «Se envió el comunicado» |
| D8 | Con **Evaluar estudiante**, escriba una nota de 8 y una anterior de 14 | Obtiene un nivel y su probabilidad; no se guarda nada |

### Coordinación

| N.º | Ejercicio | Resultado esperado |
|---|---|---|
| C1 | Compare el riesgo por aula de todo el colegio | Nombra el aula con más estudiantes en riesgo alto |
| C2 | En Alertas, filtre por «Nueva» y por un aula | Ve solo las alertas sin seguimiento de esa aula |
| C3 | Abra la pestaña **Avisos por correo** | Ve la bandeja y entiende que está en «modo prueba» |
| C4 | Pulse **Generar alertas ahora** | Aparece el mensaje «No había alertas nuevas que crear» (es seguro repetirlo) |
| C5 | Abra **Datos** y diga cuándo fue la última clasificación | Lee la fecha en la bitácora de clasificaciones |
| C6 | Registre un seguimiento «Reunión con coordinación» en una alerta | Queda en la línea de tiempo |

### Psicología

| N.º | Ejercicio | Resultado esperado |
|---|---|---|
| P1 | En Alertas, abra un caso y lea la ficha completa | Encuentra «Lo que se observa» y las acciones |
| P2 | Registre una «Derivación a psicología» | Queda en la línea de tiempo |
| P3 | Con **Evaluar estudiante**, pruebe cómo cambia el nivel al subir la nota actual | Observa que la probabilidad baja y el nivel puede cambiar |

### Dirección

| N.º | Ejercicio | Resultado esperado |
|---|---|---|
| R1 | Mire el panel y las aulas, y abra una alerta | Puede leer, pero no ve el formulario de seguimiento |
| R2 | Abra **Modelo** | Encuentra los límites del modelo |
| R3 | Abra **Datos** y revise las reglas de calidad | Ve la lista de reglas y que no hay botones para validar ni exportar |

### Soporte de TI

| N.º | Ejercicio | Resultado esperado |
|---|---|---|
| T1 | En **Datos**, pulse **Validar ahora** | La última validación se actualiza |
| T2 | Pulse **Exportar notas** | Se descarga el CSV |
| T3 | Abra el manual técnico y encuentre cómo restablecer una contraseña | Ubica la sección 7.5 y el comando `--restablecer` |
| T4 | Compruebe `/api/estado` en el navegador | Ve que la base está conectada |

## 7. Materiales

| Material | Para qué | Estado |
|---|---|---|
| Manual de usuario (`manual-usuario`) | Consulta completa, por rol, con imágenes | Listo (versión 1.0, por validar con docentes) |
| Guía rápida de una página (`guia-rapida`) | Para imprimir. Una por participante | Lista |
| Manual técnico (`manual-tecnico`) | Para el encargado de TI | Listo (por revisar) |
| Presentación de apoyo | Máximo 10 láminas: qué es SIA-T; los tres niveles; el flujo alerta, seguimiento, cierre; privacidad; a quién pedir ayuda | Por elaborar antes de la sesión |
| Copia de práctica con cuentas de demostración | Para los ejercicios | Por preparar |
| Hoja de ejercicios por rol | La sección 6 impresa, una por rol | Por imprimir |
| Hoja de preguntas prácticas y encuesta | La sección 8 impresa | Por imprimir |
| Lista de asistencia | Constancia de la capacitación | Por imprimir |

Todos los materiales se entregan también en formato digital (los manuales en Word).

## 8. Evaluación de la capacitación

### 8.1 Cinco preguntas prácticas

Se resuelven **haciéndolo en el sistema**, no de memoria. El facilitador marca si cada participante lo logró, sin ayuda o con ayuda. El participante aprueba si logra 4 de 5.

| N.º | Pregunta práctica | Respuesta correcta |
|---|---|---|
| 1 | Entre a su cuenta y diga cuántos estudiantes de su aula están en riesgo alto | Lee la tarjeta «Riesgo alto» de Inicio |
| 2 | Abra la ficha de un estudiante en riesgo alto y diga cuál es el curso con la nota más baja | Lee la tabla «Resultado por curso» |
| 3 | Registre un seguimiento en una alerta y diga qué cambió en la alerta | La alerta pasó de «Nueva» a «En seguimiento» y quedó en la línea de tiempo |
| 4 | Diga una cosa que **no** debe escribir en un seguimiento | Datos de salud ni de la familia |
| 5 | Prepare el comunicado al apoderado y diga qué debe hacer después de enviarlo por WhatsApp | Pulsar **Registrar que se envió**, que no guarda el número |

Para los roles sin comunicado (dirección, soporte de TI), la pregunta 5 es: «Abra la pantalla Datos y diga cuándo fue la última validación».

### 8.2 Encuesta corta

Anónima, en papel, al final. Escala de 1 (muy en desacuerdo) a 5 (muy de acuerdo).

| N.º | Afirmación |
|---|---|
| 1 | Entendí para qué sirve SIA-T |
| 2 | Pude hacer los ejercicios de mi rol |
| 3 | El manual y la guía rápida me van a servir |
| 4 | Me siento listo(a) para usar SIA-T en mi trabajo |
| 5 | El ritmo y la duración de la sesión fueron adecuados |
| 6 | Abierta: ¿qué fue lo más difícil de entender? |
| 7 | Abierta: ¿qué cambiaría del sistema o del manual? |

Se marca también el rol de la persona (docente, coordinación, psicología, dirección o TI), sin nombre.

### 8.3 Qué se hace con los resultados

- El equipo del proyecto cuenta cuántos participantes aprobaron las preguntas prácticas y saca el promedio de cada afirmación de la encuesta.
- Las respuestas abiertas se revisan para ajustar el manual de usuario y el sistema (por ejemplo, un texto que no se entiende).
- El resumen se guarda con la lista de asistencia como constancia, sin nombres en la encuesta.

## 9. Quien no asista

Nadie debe quedar sin capacitación. Para quien no pueda asistir el 14/04/2027:

1. **Material:** se le entregan la guía rápida y el manual de usuario el mismo día.
2. **Sesión de recuperación:** una sesión corta de 45 minutos, en la semana siguiente, con la misma práctica (bloques 2 a 5) y las mismas preguntas prácticas. La fecha se acuerda con coordinación.
3. **Acompañamiento:** durante la primera semana de uso, un colega que ya fue capacitado, o el equipo del proyecto, lo acompaña en su primera alerta.
4. **Registro:** se anota en la lista de asistencia quién se capacitó en la sesión de recuperación y la fecha.
5. **Seguimiento:** si pasadas dos semanas la persona aún no se capacitó, coordinación lo conversa con ella y acuerda una nueva fecha.

## 10. Responsables

Por rol del equipo del proyecto y del colegio. Los nombres de las personas del colegio los completa el colegio.

| Rol | Qué le toca | Cuándo |
|---|---|---|
| Director del proyecto | Dicta la capacitación, lleva la lista de asistencia y presenta el resumen de resultados | 14/04/2027 y después |
| Responsable del tablero web | Apoya en las mesas durante las prácticas y ajusta el manual de usuario con los resultados | Antes y durante la sesión |
| Responsable de datos, alertas y despliegue | Prepara la copia de práctica, crea y entrega las cuentas, abre la API 10 minutos antes y atiende los problemas técnicos | Una semana antes y durante |
| Responsable del modelo y Product Owner | Convoca al colegio, confirma fecha, lugar y asistentes, y resuelve las preguntas sobre el modelo | Desde un mes antes |
| Coordinación académica | Asegura la asistencia de tutores y coordinadores y acuerda la sesión de recuperación | Antes y después |
| Encargado de soporte de TI del colegio | Prepara el lugar: equipos, conexión y proyector. Revisa el manual técnico | Una semana antes |
| Dirección | Autoriza la fecha y el lugar | Un mes antes |

## 11. Calendario de preparación

| Cuándo | Qué |
|---|---|
| Marzo de 2027 | Piloto con tres docentes tutores: ajustar manuales y ejercicios |
| Un mes antes (hacia el 14/03/2027) | Confirmar fecha, hora, lugar y asistentes con el colegio |
| Dos semanas antes | Crear las cuentas reales y preparar la copia de práctica y los materiales |
| Una semana antes | Probar equipos y conexión; entregar contraseñas; imprimir los materiales |
| El día anterior | Probar proyector y copia de práctica |
| Día de la capacitación | Abrir la API 10 minutos antes; tomar asistencia |
| Después | Resumen de resultados, sesión de recuperación y ajustes a los manuales |

## 12. Qué falta confirmar con el colegio

- Fecha, hora y lugar de la sesión del 14/04/2027.
- Si asisten psicología y Dirección, además de tutores y coordinadores.
- Si se usa el laboratorio de cómputo o los equipos de los docentes, y cuántos equipos habrá.
- Quién entrega las contraseñas iniciales a los docentes.
- La fecha de la sesión de recuperación.
- Que los ejercicios y la evaluación son adecuados para los tutores: se validan en el piloto de marzo.
