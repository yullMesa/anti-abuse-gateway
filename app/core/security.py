import hmac

from fastapi import Request

# Credenciales de demostración para el MVP.
# En producción esto vendría de una base de datos con contraseñas hasheadas.
DEMO_USERS: dict[str, str] = {
    "admin": "Secret123!",
    "analyst": "Analyst2026#",
}


def build_login_key(request: Request, username: str) -> str:
    """
    Construye una clave compuesta por IP de origen y usuario normalizado.
    Así aislamos ataques dirigidos o desde una IP concreta.
    """
    client_ip = request.client.host if request.client else "unknown"
    normalized_user = username.strip().lower()
    return f"login:{client_ip}:{normalized_user}"


def verify_demo_credentials(username: str, password: str) -> bool:
    """Compara credenciales de forma segura para evitar filtraciones por tiempo."""
    stored_password = DEMO_USERS.get(username.strip().lower())
    if stored_password is None:
        return False
    return hmac.compare_digest(stored_password, password)