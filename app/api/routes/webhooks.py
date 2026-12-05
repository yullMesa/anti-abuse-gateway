from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse

from app.schemas.webhooks import WebhookEventRequest
from app.services.webhook_service import webhook_service

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/events")
async def receive_webhook_event(
    request: Request,
    payload: WebhookEventRequest,
    x_webhook_token: str | None = Header(default=None),
) -> JSONResponse:
    client_ip = request.client.host if request.client else "unknown"
    outcome = await webhook_service.handle_event(
        client_ip=client_ip,
        token=x_webhook_token,
        event=payload,
    )
    headers: dict[str, str] = {}
    if outcome.status_code == 429 and "retry_after_seconds" in outcome.payload:
        headers["Retry-After"] = str(outcome.payload["retry_after_seconds"])
    return JSONResponse(status_code=outcome.status_code, content=outcome.payload, headers=headers)