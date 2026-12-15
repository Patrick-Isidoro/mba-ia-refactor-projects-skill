from __future__ import annotations

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer


class TokenService:
    """Emite no login e valida nos guards um token assinado com a SECRET_KEY e com expiração."""

    def __init__(self, secret_key: str, max_age_seconds: int):
        self._serializer = URLSafeTimedSerializer(secret_key, salt='auth-token')
        self._max_age = max_age_seconds

    def issue(self, user_id: int) -> str:
        return self._serializer.dumps({'uid': user_id})

    def verify(self, token: str) -> int | None:
        try:
            user_id = self._serializer.loads(token, max_age=self._max_age)['uid']
        except (BadSignature, SignatureExpired, KeyError, TypeError):
            return None
        return user_id if isinstance(user_id, int) else None
