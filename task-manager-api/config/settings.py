"""Configuração lida do ambiente (e de um `.env`, se existir). Único lugar com valores de execução."""
from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass, field

from dotenv import load_dotenv

logger = logging.getLogger(__name__)


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {'1', 'true', 'yes', 'on'}


def _list(name: str, default: str = '') -> tuple[str, ...]:
    return tuple(item.strip() for item in os.getenv(name, default).split(',') if item.strip())


@dataclass(frozen=True)
class SmtpSettings:
    enabled: bool = False
    host: str = ''
    port: int = 587
    user: str = ''
    password: str = ''
    sender: str = ''
    use_tls: bool = True


@dataclass(frozen=True)
class Settings:
    app_env: str
    secret_key: str
    database_url: str
    debug: bool
    host: str
    port: int
    cors_origins: tuple[str, ...]
    token_max_age_seconds: int
    log_level: str
    smtp: SmtpSettings = field(default_factory=SmtpSettings)

    @classmethod
    def from_env(cls) -> 'Settings':
        load_dotenv()
        app_env = os.getenv('APP_ENV', 'development')
        secret_key = os.getenv('SECRET_KEY', '')
        if not secret_key:
            if app_env == 'production':
                raise RuntimeError('SECRET_KEY é obrigatória em produção')
            secret_key = secrets.token_hex(32)
            logger.warning('SECRET_KEY não definida: usando chave aleatória (tokens expiram a cada restart)')
        return cls(
            app_env=app_env,
            secret_key=secret_key,
            database_url=os.getenv('DATABASE_URL', 'sqlite:///tasks.db'),
            debug=_bool('FLASK_DEBUG'),
            host=os.getenv('HOST', '127.0.0.1'),
            port=int(os.getenv('PORT', '5000')),
            cors_origins=_list('CORS_ORIGINS', 'http://localhost:3000'),
            token_max_age_seconds=int(os.getenv('TOKEN_MAX_AGE_SECONDS', str(8 * 60 * 60))),
            log_level=os.getenv('LOG_LEVEL', 'INFO').upper(),
            smtp=SmtpSettings(
                enabled=_bool('SMTP_ENABLED'),
                host=os.getenv('SMTP_HOST', ''),
                port=int(os.getenv('SMTP_PORT', '587')),
                user=os.getenv('SMTP_USER', ''),
                password=os.getenv('SMTP_PASSWORD', ''),
                sender=os.getenv('SMTP_SENDER', os.getenv('SMTP_USER', '')),
                use_tls=_bool('SMTP_USE_TLS', True),
            ),
        )
