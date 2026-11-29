from itsdangerous import URLSafeTimedSerializer


class TokenService:
    """Emite tokens de acesso assinados com a SECRET_KEY (com timestamp para validação por idade)."""

    def __init__(self, secret_key, salt='auth-token'):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=salt)

    def issue(self, user_id):
        return self._serializer.dumps({'user_id': user_id})
