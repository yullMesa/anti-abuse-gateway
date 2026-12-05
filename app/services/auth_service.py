from dataclasses import dataclass

from app.core.rate_limit import RateLimiter, rate_limiter
from app.core.security import verify_demo_credentials
from app.infra.audit import SecurityAuditLog, audit_log
from app.schemas.auth import LoginRequest, LoginResponse


@dataclass
class AuthOutcome:
    status_code: int
    payload: dict


class AuthService:
    def __init__(self, limiter: RateLimiter, audit: SecurityAuditLog) -> None:
        self._limiter = limiter
        self._audit = audit

    async def authenticate(self, client_ip: str, data: LoginRequest) -> AuthOutcome:
        normalized_user = data.username.strip().lower()
        key = f"login:{client_ip}:{normalized_user}"

        # 1. Revisar si ya está en período de bloqueo temporal
        already_blocked = await self._limiter.check_already_blocked(key)
        if not already_blocked.allowed:
            await self._audit.record(
                category="auth",
                key=key,
                action="rejected_locked",
                detail="Intento de login rechazado por bloqueo temporal activo.",
                retry_after_seconds=already_blocked.retry_after_seconds,
            )
            return AuthOutcome(
                status_code=429,
                payload={
                    "detail": "Demasiados intentos fallidos. Intenta nuevamente más tarde.",
                    "reason": already_blocked.reason,
                    "retry_after_seconds": already_blocked.retry_after_seconds,
                },
            )

        # 2. Verificar credenciales
        is_valid = verify_demo_credentials(data.username, data.password)
        if is_valid:
            await self._limiter.reset_login_key(key)
            response = LoginResponse(
                message="Autenticación exitosa",
                username=normalized_user,
            )
            return AuthOutcome(status_code=200, payload=response.model_dump())

        # 3. Registrar intento fallido de forma atómica
        attempt_result = await self._limiter.register_failed_login(key)
        if not attempt_result.allowed:
            await self._audit.record(
                category="auth",
                key=key,
                action="lockout_triggered",
                detail=f"Bloqueo activado tras {attempt_result.attempts} intentos en ventana.",
                retry_after_seconds=attempt_result.retry_after_seconds,
            )
            return AuthOutcome(
                status_code=429,
                payload={
                    "detail": "Límite de intentos excedido. Cuenta temporalmente bloqueada.",
                    "reason": attempt_result.reason,
                    "retry_after_seconds": attempt_result.retry_after_seconds,
                },
            )

        return AuthOutcome(
            status_code=401,
            payload={
                "detail": "Credenciales inválidas.",
                "attempts_in_window": attempt_result.attempts,
            },
        )


auth_service = AuthService(limiter=rate_limiter, audit=audit_log)