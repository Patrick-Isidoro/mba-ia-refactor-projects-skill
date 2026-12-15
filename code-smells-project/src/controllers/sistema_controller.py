import logging
import sqlite3
from typing import Callable

from src.models import relatorio_model
from src.utils.constants import API_VERSAO

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, get_db: Callable, ambiente: str):
        self._get_db = get_db
        self._ambiente = ambiente

    def index(self) -> dict:
        return {
            "mensagem": "Bem-vindo à API da Loja",
            "versao": API_VERSAO,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        }

    def health(self) -> tuple[dict, bool]:
        try:
            counts = relatorio_model.contagens(self._get_db())
        except sqlite3.Error:
            logger.exception("Health check: banco indisponível")
            return {"status": "erro", "detalhes": "Banco de dados indisponível"}, False
        return {
            "status": "ok",
            "database": "connected",
            "counts": counts,
            "versao": API_VERSAO,
            "ambiente": self._ambiente,
        }, True
