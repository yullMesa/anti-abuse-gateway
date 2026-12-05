# Anti-Abuse Gateway (FastAPI Async & Security)

Backend asíncrono construido con **FastAPI** enfocado en aprender y demostrar patrones de **concurrencia (`async`/`await`)**, **control de estado compartido** y **defensa activa contra abuso** (fuerza bruta y ráfagas de peticiones).

## 🎯 Objetivo del proyecto

Simular y resolver un escenario real de producción: múltiples clientes interactuando concurrentemente con la API, donde usuarios legítimos operan con normalidad mientras peticiones maliciosas (fuerza bruta en login o abuso de endpoints) son detectadas, aisladas por clave y bloqueadas temporalmente sin afectar el rendimiento global ni bloquear el *event loop*.

## 🧠 Conceptos clave a implementar

1. **Concurrencia no bloqueante (`async`/`await`):** Manejo de múltiples peticiones simultáneas en el *event loop* de Python sin operaciones síncronas bloqueantes.
2. **Aislamiento por clave (Key-based Rate Limiting):** Evaluación independiente por IP, usuario o API Key para bloquear únicamente el origen abusivo sin afectar a usuarios legítimos concurrentes.
3. **Operaciones atómicas y condiciones de carrera (*Race Conditions*):** Uso de bloqueos (`asyncio.Lock` inicialmente, adaptable a Redis) para garantizar que conteos simultáneos no se pierdan ni permitan evadir límites.
4. **Enfriamiento temporal (*Cooldown* / *Lockout*):** Bloqueo automático durante una ventana de tiempo (`TTL`) al superar el umbral de fallos o peticiones, devolviendo códigos HTTP estándar (`429 Too Many Requests`, `401 Unauthorized`, `403 Forbidden`).
5. **Auditoría de seguridad:** Registro trazable de eventos sospechosos y bloqueos disparados sin exponer información interna sensible en las respuestas HTTP.

## 📂 Arquitectura y estructura de carpetas

```text
anti-abuse-gateway/
├── app/
│   ├── __init__.py
│   ├── main.py                # Punto de entrada FastAPI, registro de routers y ciclo de vida
│   ├── config.py              # Configuración y parámetros de límites (ventanas, máximos, TTL)
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── auth.py        # Endpoints de autenticación y prueba de bloqueo por fallos
│   │       └── webhooks.py    # Ingesta asíncrona de eventos con validación y rate limit
│   ├── core/
│   │   ├── __init__.py
│   │   ├── security.py        # Validación de credenciales/firmas y extracción de clave (IP/usuario)
│   │   └── rate_limit.py      # Motor de conteo, ventanas de tiempo y bloqueo temporal
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py            # Contratos Pydantic de entrada/salida para auth
│   │   └── webhooks.py        # Contratos Pydantic de entrada/salida para eventos
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py    # Orquestación: chequeo de bloqueo -> validación -> actualización
│   │   └── webhook_service.py # Procesamiento asíncrono de eventos y disparo de auditoría
│   └── infra/
│       ├── __init__.py
│       ├── store.py           # Almacén de estado compartido (en memoria con Lock -> escalable a Redis)
│       └── audit.py           # Registro estructurado de eventos de seguridad
├── tests/
│   ├── __init__.py
│   ├── conftest.py            # Cliente HTTP asíncrono (httpx) y reinicio limpio de estado
│   ├── test_auth.py           # Pruebas de flujo normal, fallos y bloqueo temporal
│   └── test_concurrency.py    # Simulación concurrente: usuario real vs. atacante en paralelo
├── .env.example               # Plantilla de variables de entorno
├── .gitignore
├── pyproject.toml             # Dependencias y configuración de pytest
└── README.md