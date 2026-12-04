import logging
import sqlite3

from flask import Blueprint, current_app, jsonify

from src.utils.constants import VERSAO_API

logger = logging.getLogger(__name__)

relatorio_bp = Blueprint("relatorios", __name__)


def _controller():
    return current_app.extensions["controllers"]["relatorio"]


@relatorio_bp.get("/")
def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": VERSAO_API,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


@relatorio_bp.get("/relatorios/vendas")
def relatorio_vendas():
    return jsonify({"dados": _controller().vendas(), "sucesso": True}), 200


@relatorio_bp.get("/health")
def health_check():
    try:
        return jsonify(_controller().health()), 200
    except sqlite3.Error:
        logger.exception("Health check falhou")
        return jsonify({"status": "erro", "detalhes": "Banco de dados indisponível"}), 500
