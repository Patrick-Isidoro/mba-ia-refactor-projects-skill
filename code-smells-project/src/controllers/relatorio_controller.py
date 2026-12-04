"""Casos de uso de relatórios e health check."""
from collections.abc import Callable

from src.models import relatorio_model
from src.utils.constants import VERSAO_API


class RelatorioController:
    def __init__(self, get_db: Callable, app_env: str):
        self._get_db = get_db
        self._app_env = app_env

    def vendas(self) -> dict:
        return relatorio_model.relatorio_vendas(self._get_db())

    def health(self) -> dict:
        return {
            "status": "ok",
            "database": "connected",
            "counts": relatorio_model.contagens(self._get_db()),
            "versao": VERSAO_API,
            "ambiente": self._app_env,
        }
