"""Casos de uso administrativos (rotas protegidas por papel admin)."""
import logging
from collections.abc import Callable

from src.models import admin_model
from src.utils.errors import ValidationError

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, get_db: Callable, connect_read_only: Callable):
        self._get_db = get_db
        self._connect_read_only = connect_read_only

    def resetar_banco(self) -> None:
        admin_model.resetar(self._get_db())
        logger.warning("Banco de dados resetado por administrador")

    def consultar(self, dados) -> list[dict]:
        sql = dados.get("sql", "") if isinstance(dados, dict) else ""
        if not isinstance(sql, str) or not sql.strip():
            raise ValidationError("Query não informada")
        conn = self._connect_read_only()
        try:
            return admin_model.consultar_somente_leitura(conn, sql)
        finally:
            conn.close()
