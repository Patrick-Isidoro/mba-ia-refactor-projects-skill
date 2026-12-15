"""Erros de domínio. O handler central (middlewares/error_handler.py) converte em JSON."""


class AppError(Exception):
    status_code = 500
    incluir_sucesso = False  # alguns erros do contrato original traziam "sucesso": false

    def __init__(self, message: str, *, incluir_sucesso: bool | None = None):
        super().__init__(message)
        self.message = message
        if incluir_sucesso is not None:
            self.incluir_sucesso = incluir_sucesso

    def to_dict(self) -> dict:
        body = {"erro": self.message}
        if self.incluir_sucesso:
            body["sucesso"] = False
        return body


class ValidationError(AppError):
    status_code = 400


class BusinessRuleError(AppError):
    """Regra de domínio violada (ex.: estoque insuficiente)."""
    status_code = 400
    incluir_sucesso = True


class UnauthorizedError(AppError):
    status_code = 401
    incluir_sucesso = True


class ForbiddenError(AppError):
    status_code = 403
    incluir_sucesso = True


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409
    incluir_sucesso = True


class GoneError(AppError):
    status_code = 410
    incluir_sucesso = True
