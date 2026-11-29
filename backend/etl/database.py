import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import declarative_base, sessionmaker

# Cargar las variables de entorno desde el archivo .env
load_dotenv()

# Obtener la URI de conexión a PostgreSQL
# Si no existe, se define una conexión por defecto para evitar fallas catastróficas durante las pruebas de integración.
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "sia_t_db")

# Construir la URL de conexión
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


def normalizar_database_url(url: str) -> str:
    """
    Prepara la DATABASE_URL que entrega Render: `postgres://` o `postgresql://` pasan a `postgresql+psycopg2://`
    y se agrega `sslmode=require` si la URL no lo trae y el host no es local ni interno.
    Los hosts locales (localhost, 127.0.0.1) y los internos de Render (nombre sin dominio, como `dpg-abc123-a`)
    no usan SSL; los externos (`*.render.com`) sí. Función pura: no se conecta a nada.
    """
    u = make_url(url.strip())
    if u.drivername in ("postgres", "postgresql"):
        u = u.set(drivername="postgresql+psycopg2")
    if u.drivername.startswith("postgresql"):
        host = (u.host or "").lower()
        es_local_o_interno = host in ("", "localhost", "127.0.0.1", "::1") or "." not in host
        if "sslmode" not in u.query and not es_local_o_interno:
            u = u.update_query_dict({"sslmode": "require"})
    return u.render_as_string(hide_password=False)


def url_enmascarada(url: str) -> str:
    """La URL de conexión con la contraseña oculta (para mensajes y logs)."""
    return make_url(url).render_as_string(hide_password=True)


# Para ambientes de desarrollo o pruebas sin PostgreSQL real levantado,
# podemos soportar opcionalmente SQLite en memoria como fallback automático.
# Así, el código ETL y el backend pueden ser probados y compilados de forma segura.
_URL_NUBE = (os.getenv("DATABASE_URL") or "").strip()
_USAR_SQLITE = os.getenv("USE_SQLITE_FALLBACK", "true").lower() == "true"

if _USAR_SQLITE:
    # SQLITE_PATH permite usar otro archivo, por ejemplo para una base local con datos reales.
    DATABASE_URL = "sqlite:///" + os.getenv("SQLITE_PATH", "./sia_t_local.db")
    # SQLite requiere parámetros adicionales para el manejo de hilos concurrentes
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
elif _URL_NUBE:
    # DATABASE_URL (la que da Render) tiene prioridad sobre las variables DB_*. Plan gratuito: pool pequeño.
    DATABASE_URL = normalizar_database_url(_URL_NUBE)
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=5, max_overflow=5)
else:
    engine = create_engine(DATABASE_URL, pool_size=10, max_overflow=20)

# Crear fábrica de sesiones
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Clase base declarativa para mapear modelos ORM (si se desea usar SQLAlchemy)
Base = declarative_base()

def get_db():
    """
    Dependency helper para obtener una sesión de base de datos limpia.
    Se encarga de cerrar la sesión automáticamente tras completar la transacción/request.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def test_connection():
    """
    Prueba rápida de ping para comprobar la salud de la conexión a la base de datos.
    """
    try:
        with engine.connect() as conn:
            print("=== CONEXIÓN EXITOSA A LA BASE DE DATOS SIA-T ===")
            print(f"Engine binded to: {url_enmascarada(DATABASE_URL)}")
            return True
    except Exception as e:
        print("=== ERROR DE CONEXIÓN A LA BASE DE DATOS ===")
        print(f"Detalle del error: {str(e)}")
        return False

if __name__ == "__main__":
    test_connection()
