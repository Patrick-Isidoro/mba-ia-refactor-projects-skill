import logging
from typing import Callable

from src.models import pedido_model, usuario_model
from src.services.notification_service import NotificationService
from src.utils.errors import BusinessRuleError
from src.utils.permissions import garantir_dono_ou_admin
from src.utils.validators import validar_pedido, validar_status

logger = logging.getLogger(__name__)


class PedidoController:
    def __init__(self, get_db: Callable, notifier: NotificationService):
        self._get_db = get_db
        self._notifier = notifier

    def criar(self, ator: dict, dados) -> dict:
        pedido = validar_pedido(dados)
        # Identidade antes de qualquer escrita (T-18): usuario_id do corpo precisa ser o do token.
        garantir_dono_ou_admin(ator, pedido["usuario_id"], "Pedido só pode ser feito pelo próprio usuário")
        db = self._get_db()
        if not usuario_model.existe(db, pedido["usuario_id"]):
            raise BusinessRuleError("Usuário não encontrado")
        resultado = pedido_model.criar(db, pedido["usuario_id"], pedido["itens"])
        logger.info("Pedido %s criado", resultado["pedido_id"])
        self._notifier.pedido_criado(resultado["pedido_id"], pedido["usuario_id"])
        return resultado

    def listar_todos(self) -> list[dict]:
        return pedido_model.listar(self._get_db())

    def listar_do_usuario(self, usuario_id: int, ator: dict) -> list[dict]:
        garantir_dono_ou_admin(ator, usuario_id, "Só o próprio usuário ou admin pode ver estes pedidos")
        return pedido_model.listar(self._get_db(), usuario_id)

    def atualizar_status(self, pedido_id: int, dados) -> None:
        novo_status = validar_status(dados)
        pedido_model.atualizar_status(self._get_db(), pedido_id, novo_status)
        self._notifier.status_alterado(pedido_id, novo_status)
