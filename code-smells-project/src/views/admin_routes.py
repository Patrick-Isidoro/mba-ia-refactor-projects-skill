from flask import Blueprint, jsonify

from src.middlewares.auth import require_admin, usuario_atual
from src.views import controller

bp = Blueprint("admin", __name__)


@bp.post("/admin/reset-db")
@require_admin
def reset_database():
    controller("admin").resetar_banco(usuario_atual())
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


@bp.post("/admin/query")
@require_admin
def executar_query():
    # Rota mantida para não virar 404 silencioso; responde 410 (execução de SQL removida).
    controller("admin").executar_query()
