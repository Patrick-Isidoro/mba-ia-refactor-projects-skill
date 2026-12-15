"""Prova de identidade (T-18): o ator vem do token verificado, nunca do payload."""
from src.utils.constants import TIPO_ADMIN
from src.utils.errors import ForbiddenError, UnauthorizedError


def is_admin(ator: dict | None) -> bool:
    return bool(ator) and ator.get("tipo") == TIPO_ADMIN


def garantir_dono_ou_admin(ator: dict | None, usuario_id: int, mensagem: str) -> None:
    if not ator:
        raise UnauthorizedError("Autenticação necessária")
    if ator["id"] != usuario_id and not is_admin(ator):
        raise ForbiddenError(mensagem)
