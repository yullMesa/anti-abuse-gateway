import asyncio
import time
from dataclasses import dataclass


@dataclass
class KeyRecord:
    # Marcas de tiempo (en segundos) de eventos dentro de la ventana activa
    events: list[float]
    # Timestamp hasta el cual la clave está bloqueada (0.0 si no está bloqueada)
    locked_until: float = 0.0


class AsyncMemoryStore:
    """Almacén en memoria seguro frente a concurrencia en el event loop."""

    def __init__(self) -> None:
        self._records: dict[str, KeyRecord] = {}
        self._lock = asyncio.Lock()

    async def get_lockout_remaining(self, key: str) -> float:
        """Devuelve los segundos restantes de bloqueo (0.0 si no está bloqueada)."""
        now = time.monotonic()
        async with self._lock:
            record = self._records.get(key)
            if not record:
                return 0.0
            if record.locked_until > now:
                return round(record.locked_until - now, 2)
            # Si ya expiró el bloqueo, limpiamos el tiempo de bloqueo
            record.locked_until = 0.0
            return 0.0

    async def record_attempt_and_check_lock(
        self,
        key: str,
        window_seconds: int,
        max_attempts: int,
        lockout_seconds: int,
    ) -> tuple[bool, int, float]:
        """
        Registra un intento dentro de una ventana de tiempo y evalúa si debe bloquearse.

        Retorna:
            (is_blocked, current_attempts, retry_after_seconds)
        """
        now = time.monotonic()
        window_start = now - window_seconds

        async with self._lock:
            record = self._records.get(key)
            if record is None:
                record = KeyRecord(events=[])
                self._records[key] = record

            # 1. Si ya está bloqueada y el bloqueo no ha vencido, rechazamos de inmediato
            if record.locked_until > now:
                remaining = round(record.locked_until - now, 2)
                return True, len(record.events), remaining

            # 2. Descartamos eventos viejos que quedaron fuera de la ventana de tiempo
            record.events = [ts for ts in record.events if ts > window_start]

            # 3. Registramos este nuevo intento
            record.events.append(now)
            attempts = len(record.events)

            # 4. Si se supera el máximo permitido, activamos el bloqueo temporal
            if attempts > max_attempts:
                record.locked_until = now + lockout_seconds
                record.events.clear()
                return True, attempts, float(lockout_seconds)

            return False, attempts, 0.0

    async def reset_key(self, key: str) -> None:
        """Limpia el historial y bloqueo de una clave (útil tras un login exitoso)."""
        async with self._lock:
            self._records.pop(key, None)

    async def clear_all(self) -> None:
        """Limpia todo el almacén (muy útil para pruebas)."""
        async with self._lock:
            self._records.clear()


# Instancia compartida del almacén para la aplicación
memory_store = AsyncMemoryStore()