# Modelo entidad-relación de la base de datos

Actividad A-2.1.1.2 del cronograma (paquete 1.2.1, entregable E-01). El diagrama sale de la definición de las tablas en `backend/etl/modelo_datos.py`, que sirve igual para PostgreSQL (producción) y SQLite (pruebas locales). Versión del 24/11/2026, con las tablas `competencias` (SC-14) y `retiros`; el 28/11/2026 se agregaron `alertas_riesgo`, `seguimientos` y `avisos_correo` (paquete 1.4.1) y la tabla `alertas` original quedó en desuso. Este documento no contiene datos de ningún estudiante.

## Diagrama

```mermaid
erDiagram
    estudiantes ||--o{ matriculas : "tiene"
    estudiantes ||--o{ notas : "obtiene"
    estudiantes ||--o{ competencias : "obtiene"
    estudiantes ||--o| perfiles : "tiene"
    estudiantes ||--o{ predicciones : "recibe"
    estudiantes ||--o| retiros : "deja el colegio"
    estudiantes ||--o{ asistencia : "registra"
    estudiantes ||--o{ incidencias : "registra"
    cursos ||--o{ notas : "califica"
    cursos ||--o{ competencias : "califica"
    periodos ||--o{ notas : "agrupa"
    periodos ||--o{ competencias : "agrupa"
    periodos ||--o{ predicciones : "agrupa"
    periodos ||--o{ asistencia : "agrupa"
    periodos ||--o{ incidencias : "agrupa"
    usuarios ||--o{ usuario_grados : "atiende"
    cargas ||--o{ notas : "trae"
    cargas ||--o{ competencias : "trae"
    predicciones ||--o{ alertas : "genera (en desuso)"
    estudiantes ||--o{ alertas_riesgo : "genera"
    alertas_riesgo ||--o{ seguimientos : "registra"
    alertas_riesgo ||--o{ avisos_correo : "avisa"
    usuarios ||--o{ seguimientos : "escribe"
    usuarios ||--o{ alertas_riesgo : "cierra"

    estudiantes {
        int id PK
        string codigo "E-0001, único"
        string nombres
        string apellido "uno solo; sin DNI"
        string identidad "completa o solo_nombre"
    }
    matriculas {
        int id PK
        int estudiante_id FK
        int anio
        string nivel_educativo
        string grado
    }
    cursos {
        int id PK
        string nombre
        string area
    }
    periodos {
        int id PK
        string codigo "2026-03"
        string nombre
        int anio
        float orden
    }
    notas {
        int id PK
        int estudiante_id FK
        int curso_id FK
        int periodo_id FK
        string tipo_evaluacion
        string componente
        float nota "0 a 20"
        string fuente "CUBICOL"
        string confianza
        int validada
        int carga_id FK
    }
    competencias {
        int id PK
        int estudiante_id FK
        int curso_id FK
        int periodo_id FK
        string competencia
        float nota "0 a 20"
        int carga_id FK
    }
    cargas {
        int id PK
        datetime fecha
        string archivo
        string tipo_datos "reales o practica"
        int filas_origen
        int notas_leidas
        int notas_cargadas
        int notas_repetidas
        int notas_rechazadas
    }
    perfiles {
        int id PK
        int estudiante_id FK
        string variables "25 variables del modelo"
        string origen
    }
    retiros {
        int id PK
        int estudiante_id FK "único"
        string motivo "traslado o retiro"
        string ultimo_periodo "AAAA-MM, si se conoce"
        string confirmado_por
        datetime fecha
    }
    predicciones {
        int id PK
        int estudiante_id FK
        int periodo_id FK
        string nivel_riesgo
        float probabilidad
        string version
        text motivo
    }
    alertas {
        int id PK
        int prediccion_id FK
        text mensaje
        int atendida
        datetime fecha
    }
    alertas_riesgo {
        int id PK
        int estudiante_id FK
        string periodo "único con estudiante_id"
        string grado
        string nivel "Riesgo alto"
        text motivo
        datetime creada
        string estado "nueva, en_seguimiento o cerrada"
        int cerrada_por FK
        datetime cerrada_en
        text cierre_motivo
    }
    seguimientos {
        int id PK
        int alerta_id FK
        int usuario_id FK
        datetime fecha
        string tipo
        string detalle "máx. 1000"
        date proxima_revision
    }
    avisos_correo {
        int id PK
        int alerta_id FK
        string para
        string asunto
        text cuerpo
        datetime creado
        string modo "prueba o real"
        bool enviado
        text error
    }
    asistencia {
        int id PK
        int estudiante_id FK
        int periodo_id FK
        int inasistencias
    }
    incidencias {
        int id PK
        int estudiante_id FK
        int periodo_id FK
        datetime fecha
        string tipo
        text descripcion
    }
    usuarios {
        int id PK
        string nombre
        string email
        string rol
        string password_hash
    }
    usuario_grados {
        int id PK
        int usuario_id FK
        string grado
    }
    calidad_datos {
        int id PK
        datetime fecha
        string regla
        string severidad
        int cantidad
        text detalle
    }
```

`perfiles` tiene en realidad 25 columnas, una por variable del modelo (sexo, edad, familia, hábitos, inasistencias…); en el diagrama se resumen en una.

## Tablas

| Tabla | Para qué | Filas en la base real al 24/11/2026 |
|---|---|---|
| `estudiantes` | Un registro por estudiante con su código único. Los nombres solo existen en la base privada. | 61 |
| `matriculas` | Año, nivel y grado de cada estudiante (cambia cada año). | 61 |
| `cursos` | Catálogo de cursos con su área. | 12 |
| `periodos` | Meses del año escolar, ordenados. | 6 (marzo a agosto de 2026) |
| `notas` | Promedio de cada curso en cada mes, con su fuente y su carga. | 1 665 |
| `competencias` | Promedio de cada competencia del curso en el mes (SC-14). | 5 431 |
| `cargas` | Bitácora de cada carga de datos: archivos, filas, notas cargadas, repetidas y rechazadas. | 6 |
| `calidad_datos` | Resultado de cada regla en cada ejecución de la validación. | 40 |
| `perfiles` | Variables del modelo que no son notas. | 61 |
| `predicciones` | Nivel de riesgo y probabilidad de cada estudiante en su último periodo. | 60 |
| `retiros` | Estudiantes que dejaron el colegio, confirmados por el Product Owner: conservan sus notas, pero no se clasifican en el periodo actual. | 1 |
| `clasificaciones` | Bitácora de cada clasificación: fecha, motivo, versión y cuántos estudiantes hay en cada nivel. | 9 |
| `alertas` | **En desuso** (la primera idea, ligada a `predicciones`): no se usa ni se borró. | 0 |
| `alertas_riesgo` | Una alerta por estudiante y periodo en «Riesgo alto» (único por ambos), con su estado y el motivo; la cierra una persona, nunca el sistema. Ver `docs/alertas-y-seguimiento.md`. | 0 |
| `seguimientos` | Lo que se hizo por cada alerta: tipo, detalle (máx. 1 000), usuario y próxima revisión. Se borran con su alerta. | 0 |
| `avisos_correo` | Bandeja de salida de los avisos a los tutores: destinatario, asunto, cuerpo (sin nombres de estudiantes), modo, si se envió y el error. | 0 |
| `asistencia` | Inasistencias por periodo (sin datos digitales todavía). | 0 |
| `incidencias` | Incidencias de conducta (sin datos digitales todavía). | 0 |
| `usuarios` | Cuentas con su rol (docente, coordinación, psicología, dirección o administrador) y la contraseña con scrypt. Las cuentas reales se crean con `etl.crear_usuario`. | 0 |
| `usuario_grados` | Aulas que atiende cada docente. `grado` se escribe igual que en `matriculas.grado`; un par (usuario, grado) es único. | 0 |

## Reglas de integridad

- Un docente no puede tener dos veces la misma aula (`uq_usuario_grado`); al borrar un usuario se borran sus aulas asignadas (borrado en cascada).
- Un estudiante no puede tener dos notas del mismo curso, periodo, tipo y componente (`uq_nota`), ni dos promedios de la misma competencia en el mismo curso y periodo (`uq_competencia`).
- Las notas y competencias van de 0 a 20; los componentes, tipos de evaluación y niveles de riesgo solo aceptan los valores del catálogo.
- Al borrar un estudiante se borran sus notas, competencias, matrículas, perfil, predicciones y retiro (borrado en cascada). Un estudiante tiene a lo sumo un retiro (`unique`).
