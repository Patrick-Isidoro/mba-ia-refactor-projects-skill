import logging
import sqlite3
from collections.abc import Callable

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, get_db: Callable[[], sqlite3.Connection]):
        self._get_db = get_db

    def resetar_banco(self) -> None:
        db = self._get_db()
        with db:
            db.execute("DELETE FROM itens_pedido")
            db.execute("DELETE FROM pedidos")
            db.execute("DELETE FROM produtos")
            db.execute("DELETE FROM usuarios")
        logger.warning("Banco de dados resetado via endpoint administrativo")
