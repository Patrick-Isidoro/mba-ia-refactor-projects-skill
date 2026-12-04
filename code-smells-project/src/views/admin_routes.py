from flask import Blueprint, current_app, jsonify, request

from src.middlewares.auth import require_auth
from src.utils.constants import TipoUsuario

admin_bp = Blueprint("admin", __name__)


def _controller():
    return current_app.extensions["controllers"]["admin"]


@admin_bp.post("/admin/reset-db")
@require_auth(role=TipoUsuario.ADMIN.value)
def reset_database():
    _controller().resetar_banco()
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


@admin_bp.post("/admin/query")
@require_auth(role=TipoUsuario.ADMIN.value)
def executar_query():
    dados = _controller().consultar(request.get_json(silent=True))
    return jsonify({"dados": dados, "sucesso": True}), 200
