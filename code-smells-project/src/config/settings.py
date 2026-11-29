"""Configuração lida de variáveis de ambiente (veja .env.example)."""
import os
from dataclasses import dataclass


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _lista(name: str, default: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in os.getenv(name, default).split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    secret_key: str
    debug: bool
    host: str
    port: int
    database_path: str
    cors_origins: tuple[str, ...]
    admin_token: str
    app_env: str
    log_level: str
    seed_demo_data: bool
    seed_admin_password: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            secret_key=os.getenv("SECRET_KEY", ""),
            debug=_bool("FLASK_DEBUG"),
            host=os.getenv("HOST", "127.0.0.1"),
            port=int(os.getenv("PORT", "5000")),
            database_path=os.getenv("DATABASE_PATH", "loja.db"),
            cors_origins=_lista("CORS_ORIGINS", "http://localhost:3000,http://localhost:5000"),
            admin_token=os.getenv("ADMIN_TOKEN", ""),
            app_env=os.getenv("APP_ENV", "development"),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            seed_demo_data=_bool("SEED_DEMO_DATA", True),
            seed_admin_password=os.getenv("SEED_ADMIN_PASSWORD", ""),
        )
