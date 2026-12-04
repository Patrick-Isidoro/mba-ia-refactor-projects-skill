"""Casos de uso de usuários e autenticação."""
import logging
from collections.abc import Callable

from src.models import usuario_model
from src.services.token_service import TokenService
from src.utils.errors import ConflictError, NotFoundError, UnauthorizedError
from src.utils.validators import validar_login, validar_usuario

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, get_db: Callable, token_service: TokenService):
        self._get_db = get_db
        self._tokens = token_service

    def listar(self) -> list[dict]:
        return usuario_model.listar(self._get_db())

    def obter(self, usuario_id: int) -> dict:
        usuario = usuario_model.buscar_por_id(self._get_db(), usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, dados) -> int:
        usuario = validar_usuario(dados)
        db = self._get_db()
        if usuario_model.email_existe(db, usuario["email"]):
            raise ConflictError("Email já cadastrado")
        usuario_id = usuario_model.criar(db, **usuario)
        logger.info("Usuário %s criado", usuario_id)
        return usuario_id

    def login(self, dados) -> dict:
        credenciais = validar_login(dados)
        usuario = usuario_model.autenticar(self._get_db(), credenciais["email"], credenciais["senha"])
        if usuario is None:
            logger.info("Tentativa de login falhou")
            raise UnauthorizedError("Email ou senha inválidos", com_sucesso=True)
        logger.info("Login bem-sucedido do usuário %s", usuario["id"])
        return {**usuario, "token": self._tokens.emitir(usuario["id"])}
