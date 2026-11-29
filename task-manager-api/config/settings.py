"""Configuração da aplicação lida de variáveis de ambiente (com suporte a arquivo .env)."""
import logging
import os
import secrets
from dataclasses import dataclass

from dotenv import load_dotenv

logger = logging.getLogger(__name__)


def _env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in {'1', 'true', 'yes', 'on'}


def _env_list(name, default):
    return tuple(item.strip() for item in os.getenv(name, default).split(',') if item.strip())


def _secret_key():
    key = os.getenv('SECRET_KEY')
    if key:
        return key
    logger.warning('SECRET_KEY não definida; usando chave aleatória (tokens deixam de valer ao reiniciar)')
    return secrets.token_hex(32)


@dataclass(frozen=True)
class Settings:
    secret_key: str
    database_url: str = 'sqlite:///tasks.db'
    debug: bool = False
    host: str = '127.0.0.1'
    port: int = 5000
    cors_origins: tuple = ('http://localhost:3000',)
    log_level: str = 'INFO'
    smtp_enabled: bool = False
    smtp_host: str = ''
    smtp_port: int = 587
    smtp_user: str = ''
    smtp_password: str = ''

    @classmethod
    def from_env(cls):
        load_dotenv()
        return cls(
            secret_key=_secret_key(),
            database_url=os.getenv('DATABASE_URL', cls.database_url),
            debug=_env_bool('FLASK_DEBUG'),
            host=os.getenv('HOST', cls.host),
            port=int(os.getenv('PORT', str(cls.port))),
            cors_origins=_env_list('CORS_ORIGINS', ','.join(cls.cors_origins)),
            log_level=os.getenv('LOG_LEVEL', cls.log_level).upper(),
            smtp_enabled=_env_bool('SMTP_ENABLED'),
            smtp_host=os.getenv('SMTP_HOST', ''),
            smtp_port=int(os.getenv('SMTP_PORT', str(cls.smtp_port))),
            smtp_user=os.getenv('SMTP_USER', ''),
            smtp_password=os.getenv('SMTP_PASSWORD', ''),
        )
