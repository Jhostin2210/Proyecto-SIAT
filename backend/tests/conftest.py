"""
Pruebas de SIA-T. Usan SOLO una base de práctica temporal (datos ficticios): nunca la base local del
equipo ni nada de backend/data/privado. La variable SQLITE_PATH se fija antes de importar la API.
"""

import os
import tempfile

_carpeta = tempfile.mkdtemp(prefix="siat-pruebas-")
os.environ["SQLITE_PATH"] = os.path.join(_carpeta, "practica.db")
os.environ["USE_SQLITE_FALLBACK"] = "true"
os.environ["CARGAR_DATOS_PRACTICA"] = "true"
os.environ["SECRET_KEY"] = "clave-solo-para-pruebas-0123456789"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import backend_api  # noqa: E402
from etl.cuentas import CUENTAS_DEMO  # noqa: E402
from etl.seguridad import limite_de_ingresos  # noqa: E402


@pytest.fixture(scope="session")
def cliente():
    with TestClient(backend_api.app) as c:  # el ciclo de vida carga los datos de práctica y las cuentas demo
        yield c


@pytest.fixture(autouse=True)
def _sin_intentos_previos():
    limite_de_ingresos.reiniciar()


def _token(cliente, rol):
    cuenta = next(c for c in CUENTAS_DEMO if c["rol"] == rol)
    r = cliente.post("/api/auth/login", json={"email": cuenta["email"], "password": cuenta["password"]})
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="session")
def cabeceras(cliente):
    """{'docente': {'Authorization': 'Bearer …'}, …} para cada rol de demostración."""
    return {c["rol"]: {"Authorization": f"Bearer {_token(cliente, c['rol'])}"} for c in CUENTAS_DEMO}
