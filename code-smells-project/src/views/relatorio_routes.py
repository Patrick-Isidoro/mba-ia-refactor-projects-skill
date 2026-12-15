from flask import Blueprint, jsonify

from src.middlewares.auth import require_admin
from src.views import controller

bp = Blueprint("relatorios", __name__)


@bp.get("/relatorios/vendas")
@require_admin
def relatorio_vendas():
    return jsonify({"dados": controller("relatorio").vendas(), "sucesso": True}), 200
