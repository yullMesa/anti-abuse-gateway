import asyncio

from httpx import AsyncClient

from app.config import settings


async def test_concurrent_failed_logins_trigger_lockout_atomically(
    client: AsyncClient,
) -> None:
    total_attempts = settings.login_max_attempts + 5

    async def send_bad_login() -> int:
        resp = await client.post(
            "/auth/login",
            json={"username": "admin", "password": "bad_password"},
        )
        return resp.status_code

    statuses = await asyncio.gather(*(send_bad_login() for _ in range(total_attempts)))

    unauthorized_count = statuses.count(401)
    rate_limited_count = statuses.count(429)

    assert unauthorized_count == settings.login_max_attempts
    assert rate_limited_count == 5


async def test_concurrent_webhooks_respect_burst_limit_and_token(
    client: AsyncClient,
) -> None:
    headers = {"X-Webhook-Token": "wh_secret_demo_2026"}
    payload = {
        "source": "payment_gateway",
        "event_type": "charge.succeeded",
        "payload": {"amount": 1500, "currency": "COP"},
    }

    async def send_webhook() -> int:
        resp = await client.post("/webhooks/events", json=payload, headers=headers)
        return resp.status_code

    total_requests = settings.webhook_max_requests + 4
    statuses = await asyncio.gather(*(send_webhook() for _ in range(total_requests)))

    assert statuses.count(202) == settings.webhook_max_requests
    assert statuses.count(429) == 4