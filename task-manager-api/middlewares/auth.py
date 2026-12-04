from functools import wraps

from flask import current_app, g, request

from database import db
from models.user import User
from utils.errors import ForbiddenError, UnauthorizedError


def _bearer_token() -> str:
    header = request.headers.get('Authorization', '')
    return header.removeprefix('Bearer ').strip() if header.startswith('Bearer ') else ''


def current_user_or_none():
    """Usuário do token Bearer, ou None quando não há token. Token inválido → 401."""
    token = _bearer_token()
    if not token:
        return None
    user_id = current_app.extensions['token_service'].verify(token)
    user = db.session.get(User, user_id) if user_id else None
    if user is None or not user.active:
        raise UnauthorizedError('Token inválido ou expirado')
    return user


def require_auth(role: str | None = None):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user_or_none()
            if user is None:
                raise UnauthorizedError('Autenticação necessária')
            if role and user.role != role:
                raise ForbiddenError('Permissão insuficiente')
            g.current_user = user
            return view(*args, **kwargs)
        return wrapper
    return decorator
