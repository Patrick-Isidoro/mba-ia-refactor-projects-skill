"""Erros de domínio convertidos em JSON pelo handler central."""


class AppError(Exception):
    status_code = 500

    def __init__(self, message: str, status_code: int | None = None, com_sucesso: bool = False):
        super().__init__(message)
        self.message = message
        if status_code:
            self.status_code = status_code
        # Algumas respostas de erro legadas incluem "sucesso": false; o contrato é preservado por rota.
        self.com_sucesso = com_sucesso

    def to_dict(self) -> dict:
        payload = {"erro": self.message}
        if self.com_sucesso:
            payload["sucesso"] = False
        return payload


class ValidationError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409
