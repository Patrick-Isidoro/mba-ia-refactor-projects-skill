"""Casos de uso de produtos."""
import logging
from collections.abc import Callable

from src.models import produto_model
from src.utils.errors import ConflictError, NotFoundError
from src.utils.validators import validar_filtros_busca, validar_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, get_db: Callable):
        self._get_db = get_db

    def listar(self) -> list[dict]:
        return produto_model.listar(self._get_db())

    def buscar(self, args) -> list[dict]:
        return produto_model.buscar(self._get_db(), **validar_filtros_busca(args))

    def obter(self, produto_id: int) -> dict:
        produto = produto_model.buscar_por_id(self._get_db(), produto_id)
        if produto is None:
            raise NotFoundError("Produto não encontrado", com_sucesso=True)
        return produto

    def criar(self, dados) -> int:
        produto = validar_produto(dados)
        produto_id = produto_model.criar(self._get_db(), **produto)
        logger.info("Produto criado com ID %s", produto_id)
        return produto_id

    def _garantir_existe(self, produto_id: int) -> None:
        if produto_model.buscar_por_id(self._get_db(), produto_id) is None:
            raise NotFoundError("Produto não encontrado")

    def atualizar(self, produto_id: int, dados) -> None:
        self._garantir_existe(produto_id)
        produto_model.atualizar(self._get_db(), produto_id, **validar_produto(dados))

    def deletar(self, produto_id: int) -> None:
        self._garantir_existe(produto_id)
        db = self._get_db()
        if produto_model.possui_pedidos(db, produto_id):
            raise ConflictError("Produto possui pedidos vinculados e não pode ser removido")
        produto_model.deletar(db, produto_id)
        logger.info("Produto %s deletado", produto_id)
