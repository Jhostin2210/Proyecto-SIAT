# Manual de usuario de SIA-T

Paquete 1.5.2 de la EDT. Para docentes, tutores, coordinación, psicología, dirección y el encargado de TI de la I.E.P. Peruano Francés.

| Dato | Valor |
|---|---|
| Versión | 1.0 |
| Fecha | 28/11/2026 |
| Estado | Pendiente de validación con docentes (pruebas de uso) |
| Sistema | SIA-T, Sistema Inteligente de Alerta Temprana |

Las imágenes de este manual se tomaron con **datos de práctica**: los estudiantes y los nombres son ficticios.

## 1. Qué es SIA-T

SIA-T le ayuda a detectar a tiempo a los estudiantes que podrían tener un mal resultado en un curso. Lee las notas que el colegio ya tiene en Cubicol, calcula un **nivel de riesgo** para cada estudiante y le avisa cuando alguien queda en **riesgo alto**.

Tenga presente:

- El nivel de riesgo es una **estimación de apoyo**. No es una calificación y no reemplaza su criterio como docente.
- El sistema **no cambia las notas** ni el registro del colegio. Solo las lee.
- Usted decide qué hacer. SIA-T propone acciones y guarda lo que usted registra.

## 2. Los tres niveles de riesgo

| Nivel | Color | Qué significa | Qué hacer |
|---|---|---|---|
| Alto | Rojo | Hay más probabilidad de que el estudiante tenga un mal resultado en algún curso. Se crea una alerta | Atenderlo pronto: revisar la ficha, hablar con el estudiante y con la familia, registrar el seguimiento |
| Medio | Amarillo | Hay señales de dificultad, pero menos fuertes | Mantenerlo en seguimiento y revisar su evolución cada mes |
| Bajo | Verde | No hay señales de dificultad por ahora | Seguir con el trabajo normal |

El riesgo general del estudiante junta sus cursos: basta un curso en riesgo alto para que el estudiante quede en riesgo alto. El nivel alto es una alerta razonable. El nivel medio se equivoca con más frecuencia y sirve como lista de atención.

## 3. Qué ve cada persona

Cada cuenta tiene un rol. El menú de la izquierda muestra solo lo que su rol puede usar.

| Pantalla | Docente (tutor) | Coordinación | Psicología | Dirección | Encargado de TI |
|---|---|---|---|---|---|
| Inicio (panel y evolución por mes) | Sus aulas | Todas | Todas | Todas | Resumen |
| Aulas | Sus aulas | Todas | Todas | Todas | Resumen, sin abrir las aulas |
| Estudiantes y ficha | Sus aulas | Sí | Sí | Sí | No |
| Alertas: ver | Sus aulas | Todas | Todas | Todas | Solo conteos |
| Alertas: registrar seguimiento y cerrar | Sus aulas | Sí | Sí | No (solo consulta) | No |
| Evaluar estudiante | Sí | Sí | Sí | No | No |
| Evaluar y exportar un aula | Sus aulas | Sí | No | No | No |
| Modelo | Sí | Sí | Sí | Sí | Sí |
| Datos | No | Solo lectura | No | Solo lectura | Sí, con validar y exportar |

Si intenta entrar a algo que su rol no permite, el sistema muestra «Acceso denegado». No es un error: así está pensado.

## 4. Ingresar y salir

### Ingresar

1. Abra la página de SIA-T en su navegador (Chrome o Edge).
2. Escriba su **correo** y su **contraseña**, las que le entregó el colegio.
3. Pulse **Ingresar**.

![Pantalla de ingreso](manual-usuario/01-ingreso.png)

- Si el sistema estaba en reposo, la primera vez puede tardar **cerca de un minuto**. Espere. No es una falla.
- Si se equivoca 5 veces seguidas, el ingreso se bloquea 15 minutos.
- Su sesión dura **8 horas**. Después, el sistema le pide ingresar de nuevo.
- Los botones «Entrar como…» aparecen solo en la copia de práctica, nunca con datos reales.

### Salir

Pulse **Salir**, arriba a la derecha, junto a su nombre. Hágalo siempre que use un equipo compartido. Cerrar la pestaña también cierra su sesión.

### Desde el celular

La página funciona en el celular. El menú se abre con el botón de las tres rayas, arriba a la derecha.

![Ingreso en el celular](manual-usuario/16-movil-ingreso.png)

![Inicio en el celular](manual-usuario/17-movil-inicio.png)

![Menú en el celular](manual-usuario/18-movil-menu.png)

## 5. Inicio: el panel

Al ingresar ve el **Panel de alerta temprana**, con la situación al cierre del último mes cargado.

![Panel de inicio de un docente](manual-usuario/02-inicio-docente.png)

De arriba hacia abajo:

1. **Cuatro cifras:** estudiantes evaluados, y cuántos están en riesgo alto, medio y bajo.
2. **Alertas abiertas:** cuántas alertas siguen sin cerrar y cuántas no tienen ningún seguimiento. Pulse **Ver** para ir a Alertas.
3. **Riesgo por aula:** una barra por aula con rojo, amarillo y verde. Los tres números de la derecha son estudiantes en alto, medio y bajo. Pulse un aula para abrirla.
4. **Requieren atención:** los estudiantes en riesgo alto. Pulse uno para abrir su ficha.
5. **De dónde sale el nivel de riesgo:** explica con qué datos y qué modelo se calculó.

### La evolución por mes

Más abajo, el panel muestra cómo cambió el riesgo de un mes a otro.

![Evolución por mes](manual-usuario/03-evolucion-por-mes.png)

- Pulse un mes (Marzo, Abril, Mayo…) para verlo.
- Cada cifra lleva una flecha frente al mes anterior. **Verde** significa que mejora; **roja**, que empeora. Más estudiantes en riesgo alto es una señal roja; más en riesgo bajo, una señal verde.
- La tabla de abajo lo muestra por aula, con el promedio de notas.

## 6. Ver un aula

1. En el menú, pulse **Aulas**.
2. Pulse el aula que quiere ver.

![Lista de aulas](manual-usuario/04-aulas.png)

Verá a todos los estudiantes del aula, de mayor a menor riesgo, con su promedio, su nivel, su probabilidad y los cursos en riesgo.

![Un aula](manual-usuario/05-aula-detalle.png)

Dos botones arriba a la derecha (docentes y coordinación):

- **Exportar:** descarga el resultado del aula en un archivo CSV, para abrirlo en Excel.
- **Evaluar aula:** vuelve a calcular el nivel de riesgo. Normalmente no hace falta: el sistema lo hace solo cada semana y al cargar notas nuevas.

Pulse el nombre de un estudiante para abrir su ficha.

## 7. Buscar un estudiante

1. En el menú, pulse **Estudiantes**.
2. Escriba parte del nombre o el código en **Buscar por nombre o código**. No importan las tildes ni las mayúsculas.
3. Si quiere, filtre por nivel (**Alto**, **Medio**, **Bajo**) o por grado.

![Buscar un estudiante](manual-usuario/06-buscar-estudiante.png)

La lista muestra de a 30. Pulse **Mostrar 30 más** para ver el resto. Pulse un estudiante para abrir su ficha. Un docente solo encuentra a los estudiantes de sus aulas.

## 8. Leer la ficha del estudiante

La ficha tiene todo lo que el sistema sabe de un estudiante.

![Ficha: nivel y resultado por curso](manual-usuario/07-ficha-cursos.png)

**Arriba:** nombre, grado, código, nivel general, probabilidad estimada, promedio y un resumen de una frase.

**Resultado por curso.** Una fila por curso:

| Columna | Qué significa |
|---|---|
| Nota | Promedio del examen y de los trabajos del periodo. Se aprueba con 11 |
| Examen y Trabajos | Cada parte por separado |
| Periodo anterior | La nota del mes pasado. La flecha roja indica que bajó; la verde, que subió |
| Probabilidad | Qué tan probable es un mal resultado en ese curso |
| Nivel | Alto, medio o bajo en ese curso |

![Ficha: lo que se observa y acciones recomendadas](manual-usuario/08-ficha-acciones.png)

**Lo que se observa:** patrones que el sistema detectó, por ejemplo «Rinde menos en los exámenes que en los trabajos».

**Acciones recomendadas:** una propuesta de pasos, de lo más urgente a lo menos. Es una **sugerencia**: usted decide cuáles aplica. Todavía está por validar con docentes y con psicología.

**Alertas y seguimiento:** las alertas de este estudiante y lo que se hizo en cada una.

**Evolución de las notas:** una línea por curso, mes a mes. La línea punteada marca la nota aprobatoria (11).

**Perfil del estudiante:** datos que el modelo usa además de las notas, que pueden incluir información de la familia y de salud. Son **datos sensibles**: no los copie, no los fotografíe y no los comparta.

### Descargar el reporte en PDF

Pulse **Exportar reporte PDF**, arriba a la derecha de la ficha. Se descarga un PDF con el informe del estudiante. Guárdelo solo si lo necesita, y trátelo con la misma reserva que la ficha.

## 9. Alertas y seguimiento

Cada estudiante que queda en riesgo alto genera una **alerta**. La alerta queda abierta hasta que una persona la **cierra con un motivo**. Nunca se cierra sola.

![Lista de alertas](manual-usuario/10-alertas-lista.png)

### Los estados de una alerta

| Estado | Significado |
|---|---|
| Nueva | Recién creada. Nadie registró todavía un seguimiento |
| En seguimiento | Tiene al menos un seguimiento registrado |
| Cerrada | Una persona la cerró y dejó el motivo |

Arriba de la lista están los conteos de cada estado. Pulse un estado para filtrar. También puede filtrar por aula.

Si ve «Ya no está en riesgo alto», el estudiante mejoró, pero la alerta sigue abierta hasta que alguien la cierre con su motivo.

### Registrar un seguimiento

1. En **Alertas**, pulse la alerta del estudiante (o, desde su ficha, pulse **Registrar seguimiento**).
2. En **Qué se hizo**, elija el tipo: entrevista con el estudiante, comunicación con el apoderado, derivación a psicología, reforzamiento académico, reunión con coordinación u otro.
3. Si quiere, escriba una **próxima revisión** (fecha).
4. En **Detalle**, escriba qué se conversó o acordó. Máximo 1 000 caracteres.
5. Pulse **Registrar seguimiento**.

![Registrar un seguimiento](manual-usuario/11-alerta-seguimiento.png)

Cada seguimiento queda en la **línea de tiempo** con su fecha y su nombre. Al registrar el primero, la alerta pasa sola a «En seguimiento».

**Qué escribir y qué no.** Escriba hechos del colegio y acuerdos: qué se hizo, con quién, qué se acordó y cuándo se revisa. **No escriba datos de salud ni de la familia** (enfermedades, diagnósticos, separaciones, problemas económicos, etc.). Si algo así es importante, derívelo a psicología y registre solo «Derivación a psicología».

### Cerrar una alerta

Cierre una alerta solo cuando el caso esté atendido.

1. Dentro de la alerta, pulse **Cerrar la alerta**.
2. Escriba el **motivo del cierre** (es obligatorio). Por ejemplo: «El estudiante recuperó sus notas y el apoderado ya está al tanto».
3. Pulse **Confirmar cierre**.

![Cerrar una alerta](manual-usuario/12-alerta-cerrar.png)

Una alerta cerrada ya no admite más seguimientos. El motivo queda en la línea de tiempo.

Dirección puede ver las alertas, pero no registrar seguimientos ni cerrarlas. El encargado de TI ve solo los conteos.

## 10. Avisar al apoderado por WhatsApp

El comunicado al apoderado está disponible **solo para estudiantes en riesgo alto**. El sistema redacta el mensaje, y **usted lo revisa y lo envía**. SIA-T nunca envía mensajes por su cuenta.

1. Abra la ficha del estudiante y pulse **Avisar al apoderado**.
2. Lea el mensaje con calma. **Puede editarlo.**
3. Si quiere, escriba el número de WhatsApp del apoderado. Si lo deja vacío, WhatsApp le pedirá elegir el contacto. **El número no se guarda.**
4. Pulse **Abrir WhatsApp**. Se abre la conversación con el texto. Envíelo desde WhatsApp.
5. Vuelva a SIA-T y pulse **Registrar que se envió**. Queda un seguimiento de la alerta que dice que se envió el comunicado. No guarda el número ni el texto.

![Comunicado al apoderado](manual-usuario/09-comunicado.png)

- WhatsApp recibe solo el texto. Si quiere enviar también el reporte, descárguelo en PDF y adjúntelo en la conversación.
- El botón **Registrar que se envió** aparece solo si el estudiante tiene una alerta abierta y su rol puede registrar seguimientos.
- Pulse **Cancelar** para cerrar la ventana sin enviar nada.

## 11. Evaluar un caso con el formulario

**Evaluar estudiante** sirve para probar el modelo con los datos de un caso, sin guardar nada en la base. Es útil para ver cómo cambia el riesgo si cambian las notas.

1. En el menú, pulse **Evaluar estudiante**.
2. Escriba la **nota del periodo actual** (de 0 a 20). La nota del periodo anterior es opcional: si la deja vacía, se usa la misma nota actual.
3. Revise los demás datos. Parten del valor más frecuente: cámbielos solo si conoce el caso.
4. Pulse **Evaluar con la red neuronal**.
5. Lea el **dictamen**: el nivel, la probabilidad, una barra con los cortes de cada nivel y un mensaje que explica el resultado.

![Formulario para evaluar un caso](manual-usuario/13-evaluar.png)

**No se guarda nada.** No cree alertas ni cambia a ningún estudiante. Use datos de ejemplo, no los de un estudiante real, salvo que sea necesario para su trabajo. Para cambiar un dato, pulse **Cambiar los datos**; para empezar de cero, **Nueva evaluación**.

## 12. Pantalla de datos (coordinación, dirección y encargado de TI)

**Datos** muestra de dónde salen los números y si son confiables. Coordinación y dirección la ven en solo lectura. El encargado de TI puede además validar y exportar.

![Pantalla de datos](manual-usuario/15-datos.png)

| Parte | Qué muestra |
|---|---|
| Cuatro cifras | Notas en la base, periodos cargados, cargas registradas y última validación |
| Bitácora de cargas | Cada carga de datos: fecha, archivo, notas válidas, cargadas, repetidas y si la reconciliación fue correcta |
| Reglas de calidad | Las 10 reglas que revisa el sistema. «Crítica» detiene la validación; «aviso» solo advierte |
| Validaciones | El historial de validaciones. La automática corre cada noche |
| Bitácora de clasificaciones | Cuándo se calculó el riesgo, por qué motivo y cuántos estudiantes quedaron en alto, medio y bajo |

Solo el **encargado de TI** ve los botones:

- **Validar ahora:** revisa la base en ese momento.
- **Exportar notas:** descarga las notas por código en CSV.

Para el resto de las tareas del encargado de TI (cargas, cuentas, copias de seguridad), vea el [manual técnico](manual-tecnico.md). Su pantalla de inicio es un resumen sin nombres de estudiantes:

![Inicio del encargado de TI](manual-usuario/14-inicio-administrador.png)

## 13. Qué pantalla usa cada rol

### Docente (tutor)

1. Ingrese y mire **Inicio**: cuántos estudiantes de sus aulas están en riesgo alto.
2. Pulse **Alertas** y atienda primero las nuevas.
3. Abra la ficha, registre el seguimiento, avise al apoderado si corresponde.
4. Cada mes, revise la **evolución por mes** de sus aulas.

### Coordinación

1. Revise **Inicio** y la evolución por mes de todas las aulas.
2. En **Alertas**, vea las nuevas sin seguimiento y apoye a los tutores. Puede registrar seguimientos y cerrar alertas.
3. En **Alertas**, pestaña **Avisos por correo**, vea la bandeja de avisos a los tutores. Con **Generar alertas ahora** crea las alertas que falten.
4. En **Datos**, consulte las cargas y las validaciones.

### Psicología

1. En **Alertas**, filtre por las alertas con derivación a psicología.
2. Abra la ficha para ver el caso completo y registre sus seguimientos.
3. Puede usar **Evaluar estudiante** para consultar el efecto de las notas.

### Dirección

1. Use **Inicio** y **Aulas** para ver la situación general del colegio.
2. En **Alertas**, consulte el estado de los casos. Dirección no registra seguimientos.
3. En **Datos**, consulte las cargas y las validaciones.
4. En **Modelo**, vea cómo se probó el modelo y sus límites.

### Encargado de TI

1. Revise **Inicio** (solo cifras por aula, sin nombres) y **Datos**.
2. Use **Validar ahora** después de una carga de datos.
3. Las demás tareas están en el [manual técnico](manual-tecnico.md).

## 14. Preguntas frecuentes

**Olvidé mi contraseña. ¿Qué hago?**
Pídale al encargado de TI del colegio que la restablezca. SIA-T no tiene recuperación por correo. Al restablecerla, se cierran sus sesiones abiertas.

**¿Por qué no veo otra aula?**
Un docente ve solo las aulas que tiene asignadas. Si le falta un aula que sí atiende, avise al encargado de TI para que se la asigne. Coordinación, psicología y dirección ven todas.

**¿Por qué no veo el botón «Avisar al apoderado» activo?**
Solo se usa con estudiantes en riesgo alto.

**¿Por qué no veo las pantallas de Estudiantes o Datos?**
Cada rol ve solo lo que necesita. Si cree que le falta algo, pídalo al encargado de TI.

**Me aparece «Su sesión terminó».**
La sesión dura 8 horas. Ingrese de nuevo.

**Me aparece «Acceso denegado».**
Su rol no puede usar esa pantalla o ese estudiante. Pruebe desde el menú de la izquierda.

**La página tarda mucho en abrir.**
Si el sistema estaba en reposo, la primera vez tarda cerca de un minuto. Espere y no pulse varias veces.

**¿Qué significa cada nivel?**
Vea la sección 2. Alto es el que genera una alerta; medio es lista de seguimiento; bajo no tiene señales por ahora.

**¿SIA-T cambia las notas?**
No. Solo lee las notas que vienen de Cubicol.

**El estudiante apareció en riesgo alto, pero yo creo que está bien.**
El nivel es una estimación. Su criterio como docente manda. Registre un seguimiento con lo que usted observa y, si corresponde, cierre la alerta con su motivo.

**¿Qué hago si se creó una alerta de un estudiante que ya se fue del colegio?**
Avise a coordinación. El retiro se registra con la confirmación del Product Owner y desde entonces no se clasifica ni recibe alertas.

**¿Qué no debo escribir en un seguimiento?**
Datos de salud ni de la familia. Escriba hechos del colegio y acuerdos.

**¿Dónde veo cómo se probó el modelo?**
En **Modelo**. Allí se explica con qué datos se entrenó, cuánto acierta y cuáles son sus límites.

**Encontré un error o tengo una sugerencia.**
Cuéntele al equipo del proyecto o a la coordinación. Esta versión del manual se mejora con los comentarios de los docentes.

## 15. Qué falta validar

Este manual es la versión 1.0. Antes de darlo por definitivo falta:

- probarlo con docentes (pruebas de uso) y corregir lo que no se entienda;
- confirmar con psicología y con los docentes las acciones recomendadas;
- confirmar quién cierra las alertas (hoy, el docente de la alerta, coordinación y psicología);
- confirmar el aviso por correo, que hoy está en modo de prueba y no envía correos reales.
