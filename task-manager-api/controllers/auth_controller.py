from __future__ import annotations

import logging

from database import commit
from models.user import User
from services.token_service import TokenService
from utils.errors import ForbiddenError, UnauthorizedError, ValidationError
from utils.validators import require_payload

logger = logging.getLogger(__name__)

INVALID_CREDENTIALS = 'Credenciais inválidas'


class AuthController:
    def __init__(self, token_service: TokenService):
        self._tokens = token_service

    def login(self, data) -> dict:
        data = require_payload(data)
        email, password = data.get('email'), data.get('password')
        if not email or not password:
            raise ValidationError('Email e senha são obrigatórios')
        if not isinstance(email, str) or not isinstance(password, str):
            raise UnauthorizedError(INVALID_CREDENTIALS)

        user = User.find_by_email(email)
        if user is None or not user.check_password(password):
            raise UnauthorizedError(INVALID_CREDENTIALS)
        if not user.active:
            raise ForbiddenError('Usuário inativo')

        if user.has_legacy_password_hash:
            user.set_password(password)  # migra o hash MD5 legado para o formato seguro
            commit()
            logger.info('Hash de senha migrado para o usuário %s', user.id)

        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': self._tokens.issue(user.id),
        }
