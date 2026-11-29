"""
SIA-T: seguridad de la API (paquete 1.4.3, «Roles y accesos»). Solo usa la biblioteca estándar.

- Contraseñas: scrypt con una sal distinta por usuario; se comparan con hmac.compare_digest.
- Token de sesión: «datos.firma» en base64url; la firma es HMAC-SHA256 con la variable SECRET_KEY y el
  token vence a las 8 horas. Si cambia la contraseña del usuario, sus tokens anteriores dejan de valer.
- Límite de intentos fallidos de ingreso: 5 por IP y correo en 15 minutos (en memoria de cada proceso).
"""

import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import threading
import time

registro = logging.getLogger("sia_t.seguridad")

VIGENCIA_TOKEN = 8 * 3600
MAX_INTENTOS = 5
VENTANA_INTENTOS = 15 * 60
LARGO_MINIMO_PASSWORD = 10

_N, _R, _P = 2**14, 8, 1
_clave_generada: bytes | None = None


# ───────────────────────── Contraseñas ─────────────────────────
def _b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode("ascii")


def _desb64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def validar_password(password: str) -> None:
    if len(password) < LARGO_MINIMO_PASSWORD:
        raise ValueError(f"La contraseña debe tener al menos {LARGO_MINIMO_PASSWORD} caracteres.")


def hashear_password(password: str) -> str:
    sal = os.urandom(16)
    h = hashlib.scrypt(password.encode("utf-8"), salt=sal, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${_b64(sal)}${_b64(h)}"


def verificar_password(password: str, guardado: str) -> bool:
    try:
        esquema, n, r, p, sal, h = guardado.split("$")
        if esquema != "scrypt":
            return False
        esperado = _desb64(h)
        calculado = hashlib.scrypt(password.encode("utf-8"), salt=_desb64(sal), n=int(n), r=int(r), p=int(p), dklen=len(esperado))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(calculado, esperado)


_falso_hash: str | None = None


def gastar_tiempo_de_verificacion(password: str) -> None:
    """Cuando el correo no existe se verifica contra un hash falso, para que la respuesta tarde lo mismo."""
    global _falso_hash
    if _falso_hash is None:
        _falso_hash = hashear_password(secrets.token_hex(8))
    verificar_password(password, _falso_hash)


# ───────────────────────── Token firmado ─────────────────────────
def clave_de_firma() -> bytes:
    global _clave_generada
    configurada = os.getenv("SECRET_KEY", "").strip()
    if configurada:
        return configurada.encode("utf-8")
    if _clave_generada is None:
        _clave_generada = secrets.token_bytes(32)
        registro.warning("SECRET_KEY no está definida: se generó una clave aleatoria. Las sesiones se pierden al reiniciar el servidor.")
        print("[SIA-T] AVISO: SECRET_KEY no está definida; se generó una clave aleatoria y las sesiones se pierden al reiniciar.")
    return _clave_generada


def _firma(cuerpo: str) -> str:
    return _b64(hmac.new(clave_de_firma(), cuerpo.encode("ascii"), hashlib.sha256).digest())


def huella_de(password_hash: str) -> str:
    """Parte de la contraseña guardada: al cambiarla, los tokens anteriores quedan invalidados."""
    return hmac.new(clave_de_firma(), password_hash.encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def crear_token(usuario_id: int, password_hash: str, vence: float | None = None) -> tuple[str, float]:
    vence = vence if vence is not None else time.time() + VIGENCIA_TOKEN
    cuerpo = _b64(json.dumps({"sub": usuario_id, "exp": int(vence), "h": huella_de(password_hash)}, separators=(",", ":")).encode("utf-8"))
    return f"{cuerpo}.{_firma(cuerpo)}", vence


def leer_token(token: str) -> dict | None:
    """Devuelve {'sub', 'exp', 'h'} si el token es auténtico y no venció; si no, None."""
    try:
        cuerpo, firma = token.split(".")
        if not hmac.compare_digest(firma, _firma(cuerpo)):
            return None
        datos = json.loads(_desb64(cuerpo))
        if not isinstance(datos.get("sub"), int) or float(datos["exp"]) < time.time():
            return None
        return datos
    except (ValueError, TypeError, KeyError, UnicodeError):
        return None


# ───────────────────────── Límite de intentos ─────────────────────────
class LimiteIntentos:
    def __init__(self, maximo: int = MAX_INTENTOS, ventana: int = VENTANA_INTENTOS):
        self.maximo, self.ventana = maximo, ventana
        self._fallos: dict[tuple, list[float]] = {}
        self._cerrojo = threading.Lock()

    def _vigentes(self, llave: tuple) -> list[float]:
        corte = time.time() - self.ventana
        vigentes = [t for t in self._fallos.get(llave, []) if t > corte]
        if vigentes:
            self._fallos[llave] = vigentes
        else:
            self._fallos.pop(llave, None)
        return vigentes

    def segundos_de_espera(self, llave: tuple) -> int:
        """0 si puede intentar; si no, los segundos que faltan para que se libere el primer fallo."""
        with self._cerrojo:
            vigentes = self._vigentes(llave)
            if len(vigentes) < self.maximo:
                return 0
            return max(1, int(vigentes[0] + self.ventana - time.time()))

    def fallo(self, llave: tuple) -> None:
        with self._cerrojo:
            self._vigentes(llave)
            self._fallos.setdefault(llave, []).append(time.time())
            if len(self._fallos) > 5000:  # evita que la memoria crezca sin límite
                for k in list(self._fallos):
                    self._vigentes(k)

    def acierto(self, llave: tuple) -> None:
        with self._cerrojo:
            self._fallos.pop(llave, None)

    def reiniciar(self) -> None:
        with self._cerrojo:
            self._fallos.clear()


limite_de_ingresos = LimiteIntentos()
