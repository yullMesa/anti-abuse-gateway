import asyncio
import hmac
from dataclasses import dataclass

from app.core.rate_limit import RateLimiter, rate_limiter
from app.infra.audit import SecurityAuditLog, audit_log
from app.schemas.webhooks import WebhookAcceptedResponse, WebhookEventRequest

# Secreto de demostración para validar el encabezado X-Webhook-Token
EXPECTED_WEBHOOK_TOKEN = "wh_secret_demo_2026"


@dataclass
class WebhookOutcome:
    status_code: int
    payload: dict


class WebhookService:
    def __init__(self, limiter: RateLimiter, audit: SecurityAuditLog) -> None:
        self._limiter = limiter
        self._audit = audit
        self._background_tasks: set[asyncio.Task] = set()

    def _verify_token(self, provided_token: str | None) -> bool:
        if not provided_token:
            return False
        return hmac.compare_digest(EXPECTED_WEBHOOK_TOKEN, provided_token)

    async def _process_event_async(self, key: str, event: WebhookEventRequest) -> None:
        # Simula trabajo I/O asíncrono sin bloquear el event loop
        await asyncio.sleep(0.05)
        await self._audit.record(
            category="webhook",
            key=key,
            action="event_processed",
            detail=f"Evento '{event.event_type}' de '{event.source}' procesado de forma asíncrona.",
        )

    async def handle_event(
        self,
        client_ip: str,
        token: str | None,
        event: WebhookEventRequest,
    ) -> WebhookOutcome:
        key = f"webhook:{client_ip}:{event.source.strip().lower()}"

        # 1. Control de ráfaga por clave
        burst_check = await self._limiter.check_webhook_burst(key)
        if not burst_check.allowed:
            await self._audit.record(
                category="webhook",
                key=key,
                action="rate_limited",
                detail="Ráfaga de webhooks excedió el límite permitido.",
                retry_after_seconds=burst_check.retry_after_seconds,
            )
            return WebhookOutcome(
                status_code=429,
                payload={
                    "detail": "Demasiados webhooks en poco tiempo.",
                    "reason": burst_check.reason,
                    "retry_after_seconds": burst_check.retry_after_seconds,
                },
            )

        # 2. Validación de credencial/firma del webhook
        if not self._verify_token(token):
            await self._audit.record(
                category="webhook",
                key=key,
                action="invalid_token",
                detail="Token de webhook ausente o inválido.",
            )
            return WebhookOutcome(
                status_code=403,
                payload={"detail": "Token de webhook inválido."},
            )

        # 3. Despacho en segundo plano sin bloquear la respuesta HTTP
        task = asyncio.create_task(self._process_event_async(key=key, event=event))
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

        response = WebhookAcceptedResponse(
            source=event.source,
            event_type=event.event_type,
        )
        return WebhookOutcome(status_code=202, payload=response.model_dump())


webhook_service = WebhookService(limiter=rate_limiter, audit=audit_log)