import hmac
from functools import wraps

from flask import current_app, request

from src.utils.errors import ForbiddenError


def require_admin_token(view):
    """Exige o header X-Admin-Token igual a ADMIN_TOKEN. Sem ADMIN_TOKEN configurado, sempre 403."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config.get("ADMIN_TOKEN", "")
        provided = request.headers.get("X-Admin-Token", "")
        if not expected or not hmac.compare_digest(provided, expected):
            raise ForbiddenError("Endpoint administrativo desabilitado ou token inválido", sucesso=False)
        return view(*args, **kwargs)

    return wrapper
