"""Configuração lida do ambiente, com defaults seguros para desenvolvimento."""
import logging
import os
import secrets
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _list(name: str, default: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


def _secret_key() -> str:
    key = os.getenv("SECRET_KEY")
    if key:
        return key
    logger.warning("SECRET_KEY não definida; usando chave aleatória (tokens expiram a cada reinício)")
    return secrets.token_hex(32)


@dataclass(frozen=True)
class Settings:
    secret_key: str = field(default_factory=_secret_key)
    debug: bool = field(default_factory=lambda: _bool("FLASK_DEBUG"))
    host: str = field(default_factory=lambda: os.getenv("HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("PORT", "5000")))
    database_path: str = field(default_factory=lambda: os.getenv("DATABASE_PATH", "loja.db"))
    cors_origins: list[str] = field(default_factory=lambda: _list("CORS_ORIGINS", "http://localhost:3000"))
    token_max_age: int = field(default_factory=lambda: int(os.getenv("TOKEN_MAX_AGE", "3600")))
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "desenvolvimento"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
