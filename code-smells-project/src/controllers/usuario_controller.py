import logging
import sqlite3
from collections.abc import Callable

from src.models import usuario_model
from src.utils.errors import NotFoundError, UnauthorizedError, ValidationError
from src.utils.validators import validar_login, validar_usuario

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, get_db: Callable[[], sqlite3.Connection]):
        self._get_db = get_db

    def listar(self) -> list[dict]:
        return usuario_model.listar(self._get_db())

    def obter(self, usuario_id: int) -> dict:
        usuario = usuario_model.buscar_por_id(self._get_db(), usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, dados) -> dict:
        usuario = validar_usuario(dados)
        db = self._get_db()
        if usuario_model.email_cadastrado(db, usuario["email"]):
            raise ValidationError("Email já cadastrado")
        usuario_id = usuario_model.criar(db, usuario["nome"], usuario["email"], usuario["senha"])
        logger.info("Usuário %s criado", usuario_id)
        return {"id": usuario_id}

    def login(self, dados) -> dict:
        email, senha = validar_login(dados)
        usuario = usuario_model.autenticar(self._get_db(), email, senha)
        if usuario is None:
            logger.info("Tentativa de login falhou")
            raise UnauthorizedError("Email ou senha inválidos", sucesso=False)
        logger.info("Login bem-sucedido do usuário %s", usuario["id"])
        return usuario
