"""Guards de autenticação/autorização (T-04) baseados no token emitido pelo login."""
from functools import wraps

from flask import current_app, g, request

from src.database import get_db
from src.models import usuario_model
from src.utils.constants import TIPO_ADMIN
from src.utils.errors import ForbiddenError, UnauthorizedError


def _usuario_do_token() -> dict | None:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header.removeprefix("Bearer ").strip()
    usuario_id = current_app.extensions["token_service"].verify(token) if token else None
    if usuario_id is None:
        return None
    return usuario_model.buscar_por_id(get_db(), usuario_id)


def require_auth(tipo: str | None = None):
    """401 sem token/token inválido; 403 se o usuário não tem o tipo exigido."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            usuario = _usuario_do_token()
            if usuario is None:
                raise UnauthorizedError("Autenticação necessária")
            if tipo and usuario["tipo"] != tipo:
                raise ForbiddenError("Permissão insuficiente")
            g.usuario_atual = usuario
            return view(*args, **kwargs)
        return wrapper
    return decorator


require_admin = require_auth(TIPO_ADMIN)


def usuario_atual() -> dict:
    return g.usuario_atual
