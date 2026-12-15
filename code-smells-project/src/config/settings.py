"""Configuração lida do ambiente. Nenhum segredo tem valor fixo no código."""
import os
import secrets
from dataclasses import dataclass, field, replace


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _csv(name: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in os.getenv(name, "").split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    secret_key: str = ""
    secret_key_gerada: bool = False
    debug: bool = False
    host: str = "127.0.0.1"
    port: int = 5000
    database_path: str = "loja.db"
    cors_origins: tuple[str, ...] = field(default_factory=tuple)
    token_max_age_seconds: int = 8 * 60 * 60
    ambiente: str = "desenvolvimento"
    log_level: str = "INFO"
    seed_admin_password: str | None = None
    seed_cliente_password: str | None = None

    @classmethod
    def from_env(cls) -> "Settings":
        secret_key = os.getenv("SECRET_KEY", "")
        return cls(
            secret_key=secret_key or secrets.token_hex(32),
            secret_key_gerada=not secret_key,
            debug=_bool("FLASK_DEBUG"),
            host=os.getenv("HOST", "127.0.0.1"),
            port=int(os.getenv("PORT", "5000")),
            database_path=os.getenv("DATABASE_PATH", "loja.db"),
            cors_origins=_csv("CORS_ORIGINS"),
            token_max_age_seconds=int(os.getenv("TOKEN_MAX_AGE_SECONDS", str(8 * 60 * 60))),
            ambiente=os.getenv("APP_ENV", "desenvolvimento"),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            seed_admin_password=os.getenv("SEED_ADMIN_PASSWORD") or None,
            seed_cliente_password=os.getenv("SEED_CLIENTE_PASSWORD") or None,
        )

    def with_overrides(self, **overrides) -> "Settings":
        return replace(self, **overrides)
