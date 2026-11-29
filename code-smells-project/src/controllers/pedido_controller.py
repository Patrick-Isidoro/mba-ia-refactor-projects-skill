import sqlite3
from collections.abc import Callable

from src.models import pedido_model
from src.services.notification_service import NotificationService
from src.utils.errors import NotFoundError
from src.utils.validators import validar_pedido, validar_status_pedido


class PedidoController:
    def __init__(self, get_db: Callable[[], sqlite3.Connection], notifier: NotificationService):
        self._get_db = get_db
        self._notifier = notifier

    def criar(self, dados) -> dict:
        usuario_id, itens = validar_pedido(dados)
        resultado = pedido_model.criar(self._get_db(), usuario_id, itens)
        self._notifier.pedido_criado(resultado["pedido_id"], usuario_id)
        return resultado

    def listar_todos(self) -> list[dict]:
        return pedido_model.listar(self._get_db())

    def listar_por_usuario(self, usuario_id: int) -> list[dict]:
        return pedido_model.listar(self._get_db(), usuario_id)

    def atualizar_status(self, pedido_id: int, dados) -> None:
        novo_status = validar_status_pedido(dados)
        if not pedido_model.atualizar_status(self._get_db(), pedido_id, novo_status):
            raise NotFoundError("Pedido não encontrado")
        self._notifier.status_alterado(pedido_id, novo_status)
