import logging

from database import db
from models.user import User
from services.token_service import TokenService
from utils.errors import ForbiddenError, UnauthorizedError
from utils.validators import validate_login

logger = logging.getLogger(__name__)


def login(data, token_service: TokenService) -> dict:
    email, password = validate_login(data)
    user = User.find_by_email(email)
    if user is None or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')
    if user.has_legacy_password():
        user.set_password(password)  # migra hash MD5 legado no primeiro login válido
        db.session.commit()
        logger.info('Hash de senha migrado para o usuário %s', user.id)
    return {
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': token_service.issue(user.id),
    }
