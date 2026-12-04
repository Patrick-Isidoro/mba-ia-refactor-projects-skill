"""Token de autenticação assinado com a SECRET_KEY, emitido no login."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer


class TokenService:
    def __init__(self, secret_key: str, max_age_seconds: int):
        self._serializer = URLSafeTimedSerializer(secret_key, salt="auth-token")
        self._max_age = max_age_seconds

    def emitir(self, usuario_id: int) -> str:
        return self._serializer.dumps({"uid": usuario_id})

    def verificar(self, token: str) -> int | None:
        try:
            return self._serializer.loads(token, max_age=self._max_age)["uid"]
        except (BadSignature, SignatureExpired, KeyError, TypeError):
            return None
