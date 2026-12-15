from typing import Callable

from src.models import relatorio_model


class RelatorioController:
    def __init__(self, get_db: Callable):
        self._get_db = get_db

    def vendas(self) -> dict:
        return relatorio_model.relatorio_vendas(self._get_db())
