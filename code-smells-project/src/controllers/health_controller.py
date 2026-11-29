import logging
import sqlite3
from collections.abc import Callable

from src.models import relatorio_model
from src.utils.constants import API_VERSION

logger = logging.getLogger(__name__)


class HealthController:
    def __init__(self, get_db: Callable[[], sqlite3.Connection], ambiente: str):
        self._get_db = get_db
        self._ambiente = ambiente

    def verificar(self) -> tuple[bool, dict]:
        """Retorna (saudável, payload). Nunca expõe configuração ou segredos."""
        try:
            counts = relatorio_model.contar_registros(self._get_db())
        except sqlite3.Error:
            logger.exception("Health check: banco indisponível")
            return False, {"status": "erro", "detalhes": "Banco de dados indisponível"}
        return True, {
            "status": "ok",
            "database": "connected",
            "counts": counts,
            "versao": API_VERSION,
            "ambiente": self._ambiente,
        }
