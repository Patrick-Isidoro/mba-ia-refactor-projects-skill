import logging
from typing import Callable

from src.models import admin_model
from src.utils.errors import GoneError

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, get_db: Callable):
        self._get_db = get_db

    def resetar_banco(self, ator: dict) -> None:
        admin_model.resetar_banco(self._get_db())
        logger.warning("Banco de dados resetado pelo usuário id=%s", ator["id"])

    def executar_query(self) -> None:
        # T-04: execução de SQL vindo do request não tem versão segura; a capacidade foi removida.
        raise GoneError(
            "A execução de SQL via API foi removida por segurança. "
            "Use os endpoints da API ou acesso direto ao banco por um administrador."
        )
