"""Notificações de pedido. Hoje só registra em log; trocar por e-mail/SMS/push sem tocar nos controllers."""
import logging

from src.utils.constants import PedidoStatus


class NotificationService:
    def __init__(self, logger: logging.Logger | None = None):
        self._logger = logger or logging.getLogger(__name__)

    def pedido_criado(self, pedido_id: int, usuario_id: int) -> None:
        self._logger.info("Notificação (email/sms/push): pedido %s criado para usuário %s", pedido_id, usuario_id)

    def status_alterado(self, pedido_id: int, novo_status: str) -> None:
        if novo_status == PedidoStatus.APROVADO:
            self._logger.info("Notificação: pedido %s aprovado, preparar envio", pedido_id)
        elif novo_status == PedidoStatus.CANCELADO:
            self._logger.info("Notificação: pedido %s cancelado, devolver estoque", pedido_id)
