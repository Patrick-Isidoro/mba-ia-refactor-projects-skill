"""Casos de uso de pedidos."""
from collections.abc import Callable

from src.models import pedido_model, usuario_model
from src.services.notification_service import NotificationService
from src.utils.constants import PedidoStatus
from src.utils.errors import ValidationError
from src.utils.validators import validar_pedido, validar_status


class PedidoController:
    def __init__(self, get_db: Callable, notifier: NotificationService):
        self._get_db = get_db
        self._notifier = notifier

    def criar(self, dados) -> dict:
        pedido = validar_pedido(dados)
        db = self._get_db()
        if usuario_model.buscar_por_id(db, pedido["usuario_id"]) is None:
            raise ValidationError("Usuário não encontrado", com_sucesso=True)
        resultado = pedido_model.criar(db, pedido["usuario_id"], pedido["itens"])
        self._notifier.pedido_criado(resultado["pedido_id"], pedido["usuario_id"])
        return resultado

    def listar(self) -> list[dict]:
        return pedido_model.listar(self._get_db())

    def listar_por_usuario(self, usuario_id: int) -> list[dict]:
        return pedido_model.listar_por_usuario(self._get_db(), usuario_id)

    def atualizar_status(self, pedido_id: int, dados) -> None:
        novo_status = validar_status(dados)
        pedido_model.atualizar_status(self._get_db(), pedido_id, novo_status)
        if novo_status == PedidoStatus.APROVADO.value:
            self._notifier.pedido_aprovado(pedido_id)
        elif novo_status == PedidoStatus.CANCELADO.value:
            self._notifier.pedido_cancelado(pedido_id)
