import logging
import sqlite3
from collections.abc import Callable

from src.models import produto_model
from src.utils.errors import NotFoundError
from src.utils.validators import validar_filtro_preco, validar_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, get_db: Callable[[], sqlite3.Connection]):
        self._get_db = get_db

    def listar(self) -> list[dict]:
        produtos = produto_model.listar(self._get_db())
        logger.debug("Listando %d produtos", len(produtos))
        return produtos

    def obter(self, produto_id: int) -> dict:
        produto = produto_model.buscar_por_id(self._get_db(), produto_id)
        if produto is None:
            raise NotFoundError("Produto não encontrado", sucesso=False)
        return produto

    def buscar(self, filtros: dict) -> list[dict]:
        return produto_model.buscar(
            self._get_db(),
            termo=filtros.get("q") or None,
            categoria=filtros.get("categoria") or None,
            preco_min=validar_filtro_preco(filtros.get("preco_min"), "preco_min"),
            preco_max=validar_filtro_preco(filtros.get("preco_max"), "preco_max"),
        )

    def criar(self, dados) -> dict:
        produto = validar_produto(dados)
        produto_id = produto_model.criar(self._get_db(), produto)
        logger.info("Produto criado com ID %s", produto_id)
        return {"id": produto_id}

    def atualizar(self, produto_id: int, dados) -> None:
        db = self._get_db()
        if produto_model.buscar_por_id(db, produto_id) is None:
            raise NotFoundError("Produto não encontrado")
        produto_model.atualizar(db, produto_id, validar_produto(dados))

    def remover(self, produto_id: int) -> None:
        if not produto_model.desativar(self._get_db(), produto_id):
            raise NotFoundError("Produto não encontrado")
        logger.info("Produto %s removido", produto_id)
