# Versión del colegio: guía de publicación (uso temporal)

Esta guía publica SIA-T con los **datos reales de Cubicol** para mostrarlo en clase compartiendo pantalla. Es temporal: la base gratuita de Render **vence a los 30 días**. La versión de práctica (`main`) no se toca.

Reglas que no se rompen:

- La contraseña y la URL de la base **nunca** van en el chat, en GitHub ni en capturas. Solo en `backend/data/privado/colegio.env` (la carpeta `privado` la ignora git).
- Los datos reales (menores de edad) no se suben a ningún repositorio. La migración los copia directo de tu equipo a la base de Render.
- Los comandos se corren en PowerShell, desde la carpeta `backend`, con el entorno virtual activado (`.venv\Scripts\Activate.ps1`).

## a) Crear la base en Render

1. En Render: **New +** -> **PostgreSQL**.
2. Name: `sia-t-colegio`. Plan: **Free**. Region: **la misma que el servicio actual de la API** (míralo en el servicio `proyecto-siat`).
3. **Create Database**. Aviso: el plan gratuito vence a los 30 días.
4. Espera a que el estado sea **Available**.

## b) Guardar la URL en tu equipo

1. En la base, pestaña **Connect**, copia la **External Database URL**.
2. Crea el archivo `backend/data/privado/colegio.env` con una sola línea:

```
DATABASE_URL=postgresql://usuario:contraseña@host.oregon-postgres.render.com/nombre
```

(Pega la URL que copiaste, completa.) No la compartas con nadie.

## c) Migrar los datos

Desde `backend`:

```powershell
python -m etl.migrar_a_postgres --origen data/privado/sia_t_reales.db --env data/privado/colegio.env
```

Muestra solo conteos por tabla (origen / destino) y al final **Verificación: CORRECTA**. No copia cuentas de usuario ni avisos de correo.

- Solo comprobar, sin copiar: agrega `--verificar-solo`.
- Si ya había datos en la base y quieres repetir: agrega `--reemplazar` (pide escribir `REEMPLAZAR`).

## d) Crear el servicio de la API (rama `colegio`)

1. Render: **New +** -> **Web Service**, mismo repositorio de GitHub, **Branch: `colegio`**.
2. Los comandos no están escritos en el repositorio: cópialos del servicio actual. Abre `proyecto-siat` -> **Settings** -> **Build & Deploy** y pasa a mano **Root Directory**, **Build Command**, **Start Command** y el **Instance Type** (Free) al servicio nuevo. Lo habitual es Root Directory `backend`, Build `pip install -r requirements.txt` y Start `uvicorn backend_api:app --host 0.0.0.0 --port $PORT`; si el actual difiere, manda el actual. Copia también `PYTHON_VERSION` si el servicio actual la tiene (Environment).
3. **Environment** -> variables:

| Variable | Valor |
|---|---|
| `DATABASE_URL` | la **Internal Database URL** de la base `sia-t-colegio` (pestaña Connect) |
| `USE_SQLITE_FALLBACK` | `false` |
| `CARGAR_DATOS_PRACTICA` | `false` |
| `SECRET_KEY` | botón **Generate** |
| `CORS_ORIGINS` | la URL de la página del colegio (se completa en el paso e) |
| `CORREO_MODO` | `prueba` |

4. **Create Web Service**. Cuando diga **Live**, abre `https://<servicio>.onrender.com/api/estado`: debe mostrar `"demo": false`.

## e) Publicar la página en Vercel

1. Vercel: **Add New...** -> **Project**, mismo repositorio. En **Settings -> Git**, **Production Branch: `colegio`**.
2. Variable de entorno `VITE_API_URL` = la URL del servicio nuevo de Render (sin `/` al final).
3. **Deploy**. Copia la URL que te da Vercel.
4. Vuelve a Render -> el servicio nuevo -> **Environment** -> `CORS_ORIGINS` = esa URL de Vercel (separa con comas si hay más de una). Guarda: se reinicia solo.

## f) Crear las cuentas del equipo

Desde `backend`, una por persona (la contraseña se pide por teclado; no queda guardada en ningún lado):

```powershell
python -m etl.crear_usuario --env data/privado/colegio.env --email persona@correo.pe --nombre "Nombre Apellido" --rol direccion
python -m etl.crear_usuario --env data/privado/colegio.env --email tutor@correo.pe --nombre "Nombre Apellido" --rol docente --grado "3° Primaria"
```

Roles: `docente` (necesita `--grado`, repetible), `coordinacion`, `psicologia`, `direccion`, `administrador`. Para cambiar una contraseña, usa `--restablecer` con el mismo correo.

## g) Comprobar

- La página pide correo y contraseña; **no hay botones de demostración**.
- Entra con una cuenta creada en el paso f: **Inicio** muestra los datos reales.
- `.../api/estado` dice `"demo": false`.
- La primera respuesta puede tardar cerca de un minuto (plan gratuito).
- Si algo falla, **no** pegues la URL de la base en el chat: describe el mensaje de error.

## h) Cuando termine el uso temporal

1. Render -> servicio `sia-t-colegio` (el Web Service nuevo) -> **Settings** -> **Delete Web Service**.
2. Render -> base `sia-t-colegio` -> **Settings** -> **Delete Database**. Esto borra los datos reales de la nube (la copia local sigue en `data/privado`).
3. Vercel -> el proyecto nuevo -> **Settings** -> **Delete Project**.
4. Borra o vacía `backend/data/privado/colegio.env`.
