import asyncio
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime, timezone


@dataclass
class AuditEvent:
    timestamp: str
    category: str
    key: str
    action: str
    detail: str
    retry_after_seconds: float = 0.0


class SecurityAuditLog:
    def __init__(self, max_events: int = 200) -> None:
        self._events: deque[AuditEvent] = deque(maxlen=max_events)
        self._lock = asyncio.Lock()

    async def record(
        self,
        category: str,
        key: str,
        action: str,
        detail: str,
        retry_after_seconds: float = 0.0,
    ) -> None:
        event = AuditEvent(
            timestamp=datetime.now(timezone.utc).isoformat(),
            category=category,
            key=key,
            action=action,
            detail=detail,
            retry_after_seconds=retry_after_seconds,
        )
        async with self._lock:
            self._events.append(event)

    async def list_recent(self, limit: int = 50) -> list[dict]:
        async with self._lock:
            items = list(self._events)[-limit:]
        return [asdict(item) for item in reversed(items)]

    async def clear(self) -> None:
        async with self._lock:
            self._events.clear()


audit_log = SecurityAuditLog()