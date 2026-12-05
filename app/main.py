from fastapi import FastAPI

from app.api.routes.auth import router as auth_router
from app.api.routes.webhooks import router as webhooks_router
from app.config import settings
from app.infra.audit import audit_log

app = FastAPI(title=settings.app_name)
app.include_router(auth_router)
app.include_router(webhooks_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "app": settings.app_name,
        "env": settings.app_env,
    }


@app.get("/security/audit")
async def get_security_audit(limit: int = 50) -> dict:
    safe_limit = max(1, min(limit, 200))
    events = await audit_log.list_recent(limit=safe_limit)
    return {
        "count": len(events),
        "events": events,
    }