import logging
from typing import Callable

from src.models import usuario_model
from src.services.token_service import TokenService
from src.utils.errors import ConflictError, NotFoundError, UnauthorizedError
from src.utils.permissions import garantir_dono_ou_admin
from src.utils.validators import validar_login, validar_novo_usuario

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, get_db: Callable, token_service: TokenService):
        self._get_db = get_db
        self._tokens = token_service

    def listar(self) -> list[dict]:
        return usuario_model.listar(self._get_db())

    def obter(self, usuario_id: int, ator: dict) -> dict:
        garantir_dono_ou_admin(ator, usuario_id, "Só o próprio usuário ou admin pode ver esta conta")
        usuario = usuario_model.buscar_por_id(self._get_db(), usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, dados) -> int:
        novo = validar_novo_usuario(dados)  # "tipo" do payload é ignorado: conta nova é sempre cliente
        db = self._get_db()
        if usuario_model.email_em_uso(db, novo["email"]):
            raise ConflictError("Email já cadastrado")
        usuario_id = usuario_model.criar(db, novo["nome"], novo["email"], novo["senha"])
        logger.info("Usuário criado: id=%s", usuario_id)
        return usuario_id

    def login(self, dados) -> dict:
        credenciais = validar_login(dados)
        usuario = usuario_model.autenticar(self._get_db(), credenciais["email"], credenciais["senha"])
        if usuario is None:
            logger.info("Falha de login")
            raise UnauthorizedError("Email ou senha inválidos")
        logger.info("Login bem-sucedido: id=%s", usuario["id"])
        return {**usuario, "token": self._tokens.issue(usuario["id"])}
