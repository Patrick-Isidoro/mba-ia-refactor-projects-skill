from flask import Blueprint, jsonify

from src.controllers.relatorio_controller import RelatorioController


def create_relatorio_blueprint(controller: RelatorioController) -> Blueprint:
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    def relatorio_vendas():
        return jsonify({"dados": controller.vendas(), "sucesso": True}), 200

    return bp
