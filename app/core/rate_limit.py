from dataclasses import dataclass

from app.config import settings
from app.infra.store import AsyncMemoryStore, memory_store


@dataclass
class RateLimitDecision:
    allowed: bool
    attempts: int
    retry_after_seconds: float = 0.0
    reason: str | None = None


class RateLimiter:
    def __init__(self, store: AsyncMemoryStore) -> None:
        self._store = store

    async def check_already_blocked(self, key: str) -> RateLimitDecision:
        """Verifica si una clave ya está en período de enfriamiento antes de procesar."""
        remaining = await self._store.get_lockout_remaining(key)
        if remaining > 0:
            return RateLimitDecision(
                allowed=False,
                attempts=0,
                retry_after_seconds=remaining,
                reason="key_temporarily_locked",
            )
        return RateLimitDecision(allowed=True, attempts=0)

    async def register_failed_login(self, key: str) -> RateLimitDecision:
        """Registra un intento fallido de login y bloquea si excede el umbral."""
        is_blocked, attempts, retry_after = await self._store.record_attempt_and_check_lock(
            key=key,
            window_seconds=settings.login_window_seconds,
            max_attempts=settings.login_max_attempts,
            lockout_seconds=settings.login_lockout_seconds,
        )
        if is_blocked:
            return RateLimitDecision(
                allowed=False,
                attempts=attempts,
                retry_after_seconds=retry_after,
                reason="too_many_failed_logins",
            )
        return RateLimitDecision(allowed=True, attempts=attempts)

    async def reset_login_key(self, key: str) -> None:
        """Reinicia el contador de fallos cuando el usuario autentica correctamente."""
        await self._store.reset_key(key)

    async def check_webhook_burst(self, key: str) -> RateLimitDecision:
        """Controla ráfagas de peticiones en webhooks usando la ventana configurada."""
        is_blocked, attempts, retry_after = await self._store.record_attempt_and_check_lock(
            key=key,
            window_seconds=settings.webhook_window_seconds,
            max_attempts=settings.webhook_max_requests,
            lockout_seconds=settings.webhook_window_seconds,
        )
        if is_blocked:
            return RateLimitDecision(
                allowed=False,
                attempts=attempts,
                retry_after_seconds=retry_after,
                reason="webhook_rate_limit_exceeded",
            )
        return RateLimitDecision(allowed=True, attempts=attempts)


rate_limiter = RateLimiter(store=memory_store)