"""Guard de autorização baseado no token Bearer emitido por POST /login."""
from functools import wraps

from flask import current_app, g, request

from src.database import get_db
from src.models import usuario_model
from src.utils.errors import ForbiddenError, UnauthorizedError


def _token_do_header() -> str:
    header = request.headers.get("Authorization", "")
    return header.removeprefix("Bearer ").strip() if header.startswith("Bearer ") else ""


def require_auth(role: str | None = None):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            token = _token_do_header()
            usuario_id = current_app.extensions["token_service"].verificar(token) if token else None
            usuario = usuario_model.buscar_por_id(get_db(), usuario_id) if usuario_id else None
            if usuario is None:
                raise UnauthorizedError("Autenticação necessária")
            if role and usuario["tipo"] != role:
                raise ForbiddenError("Permissão insuficiente")
            g.current_user = usuario
            return view(*args, **kwargs)
        return wrapper
    return decorator
