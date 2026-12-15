"""Guards de autenticação/autorização baseados no token emitido por POST /login."""
from __future__ import annotations

from functools import wraps

from flask import current_app, g, request

from models.user import User
from utils.constants import ROLE_ADMIN
from utils.errors import ForbiddenError, UnauthorizedError

AUTH_REQUIRED_MESSAGE = 'Autenticação necessária'
FORBIDDEN_MESSAGE = 'Permissão insuficiente'


def _user_from_request() -> User | None:
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '):
        return None
    token = header[len('Bearer '):].strip()
    user_id = current_app.extensions['token_service'].verify(token) if token else None
    user = User.get(user_id) if user_id else None
    return user if user is not None and user.active else None


def optional_user() -> User | None:
    """Usuário do token, ou None quando não há credencial válida (rotas parcialmente protegidas)."""
    return _user_from_request()


def current_user() -> User:
    return g.current_user


def require_auth(*roles: str):
    """Exige token válido (401); com `roles`, exige um dos papéis (403)."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = _user_from_request()
            if user is None:
                raise UnauthorizedError(AUTH_REQUIRED_MESSAGE)
            if roles and user.role not in roles:
                raise ForbiddenError(FORBIDDEN_MESSAGE)
            g.current_user = user
            return view(*args, **kwargs)
        return wrapper
    return decorator


def require_admin(view):
    return require_auth(ROLE_ADMIN)(view)


def require_self_or_admin(param: str = 'user_id'):
    """Exige token do próprio usuário da rota (`<int:user_id>`) ou de um admin."""
    def decorator(view):
        @wraps(view)
        @require_auth()
        def wrapper(*args, **kwargs):
            user = g.current_user
            if user.id != kwargs.get(param) and not user.is_admin():
                raise ForbiddenError(FORBIDDEN_MESSAGE)
            return view(*args, **kwargs)
        return wrapper
    return decorator
