"""Exceções de domínio convertidas em JSON pelo error handler central."""


class AppError(Exception):
    status_code = 500

    def __init__(self, message: str, *, sucesso: bool | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        # Algumas respostas de erro do contrato original incluem "sucesso": False e outras não.
        self.sucesso = sucesso
        if status_code is not None:
            self.status_code = status_code

    def to_dict(self) -> dict:
        body = {"erro": self.message}
        if self.sucesso is not None:
            body["sucesso"] = self.sucesso
        return body


class ValidationError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404
