from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer


class TokenService:
    """Emite e valida o token assinado devolvido pelo /login."""

    def __init__(self, secret_key: str, max_age_seconds: int):
        self._serializer = URLSafeTimedSerializer(secret_key, salt='auth-token')
        self._max_age = max_age_seconds

    def issue(self, user_id: int) -> str:
        return self._serializer.dumps({'uid': user_id})

    def verify(self, token: str) -> int | None:
        try:
            return self._serializer.loads(token, max_age=self._max_age)['uid']
        except (BadSignature, SignatureExpired, KeyError, TypeError):
            return None
