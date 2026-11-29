import logging

from database import db
from models.user import User
from utils.errors import ForbiddenError, UnauthorizedError
from utils.validators import validate_login

logger = logging.getLogger(__name__)


class AuthController:
    def __init__(self, token_service):
        self._token_service = token_service

    def login(self, payload):
        email, password = validate_login(payload)
        user = User.find_by_email(email)
        if not user or not user.check_password(password):
            raise UnauthorizedError('Credenciais inválidas')
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        if user.has_legacy_password_hash():
            user.set_password(password)
            db.session.commit()
            logger.info('Hash de senha legado migrado: user_id=%s', user.id)
        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': self._token_service.issue(user.id),
        }
