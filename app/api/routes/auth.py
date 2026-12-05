from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.schemas.auth import LoginRequest
from app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login(request: Request, payload: LoginRequest) -> JSONResponse:
    client_ip = request.client.host if request.client else "unknown"
    outcome = await auth_service.authenticate(client_ip=client_ip, data=payload)
    headers: dict[str, str] = {}
    if outcome.status_code == 429 and "retry_after_seconds" in outcome.payload:
        headers["Retry-After"] = str(outcome.payload["retry_after_seconds"])
    return JSONResponse(status_code=outcome.status_code, content=outcome.payload, headers=headers)