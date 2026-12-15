"""Token assinado (HMAC via itsdangerous, dependência do Flask) emitido no login."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer


class TokenService:
    def __init__(self, secret_key: str, max_age_seconds: int):
        self._serializer = URLSafeTimedSerializer(secret_key, salt="auth-token")
        self._max_age = max_age_seconds

    def issue(self, usuario_id: int) -> str:
        return self._serializer.dumps({"uid": usuario_id})

    def verify(self, token: str) -> int | None:
        try:
            usuario_id = self._serializer.loads(token, max_age=self._max_age)["uid"]
        except (BadSignature, SignatureExpired, KeyError, TypeError):
            return None
        return usuario_id if isinstance(usuario_id, int) else None
