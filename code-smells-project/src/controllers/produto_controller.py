import logging
from typing import Callable

from src.models import produto_model
from src.utils.errors import NotFoundError
from src.utils.validators import validar_filtros_busca, validar_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, get_db: Callable):
        self._get_db = get_db

    def listar(self) -> list[dict]:
        produtos = produto_model.listar(self._get_db())
        logger.debug("Listando %d produtos", len(produtos))
        return produtos

    def obter(self, produto_id: int) -> dict:
        produto = produto_model.buscar_por_id(self._get_db(), produto_id)
        if produto is None:
            raise NotFoundError("Produto não encontrado", incluir_sucesso=True)
        return produto

    def buscar(self, args) -> list[dict]:
        filtros = validar_filtros_busca(args)
        return produto_model.buscar(self._get_db(), **filtros)

    def criar(self, dados) -> int:
        produto = validar_produto(dados)
        produto_id = produto_model.criar(self._get_db(), produto)
        logger.info("Produto criado com ID %s", produto_id)
        return produto_id

    def atualizar(self, produto_id: int, dados) -> None:
        db = self._get_db()
        if produto_model.buscar_por_id(db, produto_id) is None:
            raise NotFoundError("Produto não encontrado")
        produto_model.atualizar(db, produto_id, validar_produto(dados))

    def deletar(self, produto_id: int) -> None:
        db = self._get_db()
        if produto_model.buscar_por_id(db, produto_id) is None:
            raise NotFoundError("Produto não encontrado")
        produto_model.deletar(db, produto_id)
        logger.info("Produto %s deletado", produto_id)
