from flask import Blueprint, jsonify

from src.controllers.admin_controller import AdminController
from src.middlewares.auth import require_admin_token
from src.utils.errors import ForbiddenError


def create_admin_blueprint(controller: AdminController) -> Blueprint:
    bp = Blueprint("admin", __name__)

    @bp.post("/admin/reset-db")
    @require_admin_token
    def reset_database():
        controller.resetar_banco()
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    @bp.post("/admin/query")
    def executar_query():
        # Rota mantida para não virar 404 silencioso: execução de SQL arbitrário foi removida.
        raise ForbiddenError("Execução de SQL arbitrário foi removida por segurança", sucesso=False)

    return bp
