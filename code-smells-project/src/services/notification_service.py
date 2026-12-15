"""Notificações de pedido. Hoje é uma integração simulada que só registra em log;
um provedor real (SMTP, SMS, push) entra aqui sem tocar nos controllers."""
import logging

from src.utils.constants import PedidoStatus


class NotificationService:
    def __init__(self, logger: logging.Logger | None = None):
        self._logger = logger or logging.getLogger(__name__)

    def pedido_criado(self, pedido_id: int, usuario_id: int) -> None:
        for canal in ("email", "sms", "push"):
            self._logger.info("Notificação simulada (%s): pedido %s criado para usuário %s", canal, pedido_id, usuario_id)

    def status_alterado(self, pedido_id: int, novo_status: str) -> None:
        if novo_status == PedidoStatus.APROVADO.value:
            self._logger.info("Notificação simulada: pedido %s aprovado, preparar envio", pedido_id)
        elif novo_status == PedidoStatus.CANCELADO.value:
            self._logger.info("Notificação simulada: pedido %s cancelado, estoque devolvido", pedido_id)
