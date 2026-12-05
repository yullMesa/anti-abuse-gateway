from httpx import AsyncClient

from app.config import settings


async def test_login_success(client: AsyncClient) -> None:
    response = await client.post(
        "/auth/login",
        json={"username": "analyst", "password": "Analyst2026#"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "analyst"
    assert data["token_type"] == "bearer"


async def test_login_lockout_after_max_failures(client: AsyncClient) -> None:
    for _ in range(settings.login_max_attempts):
        resp = await client.post(
            "/auth/login",
            json={"username": "admin", "password": "wrong_password"},
        )
        assert resp.status_code == 401

    # El siguiente intento excede el umbral y dispara el bloqueo temporal (429)
    blocked_resp = await client.post(
        "/auth/login",
        json={"username": "admin", "password": "wrong_password"},
    )
    assert blocked_resp.status_code == 429
    assert "Retry-After" in blocked_resp.headers
    assert blocked_resp.json()["retry_after_seconds"] > 0

    # Verificar que quedó registrado en la bitácora de auditoría
    audit_resp = await client.get("/security/audit")
    assert audit_resp.status_code == 200
    assert audit_resp.json()["count"] >= 1