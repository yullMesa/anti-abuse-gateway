from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Anti-Abuse Gateway"
    app_env: str = "development"

    login_max_attempts: int = 5
    login_window_seconds: int = 60
    login_lockout_seconds: int = 120

    webhook_max_requests: int = 20
    webhook_window_seconds: int = 60

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()