from flask import Blueprint, current_app, jsonify, request

from src.middlewares.auth import require_auth
from src.utils.constants import TipoUsuario

pedido_bp = Blueprint("pedidos", __name__)


def _controller():
    return current_app.extensions["controllers"]["pedido"]


@pedido_bp.post("/pedidos")
def criar_pedido():
    resultado = _controller().criar(request.get_json(silent=True))
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


@pedido_bp.get("/pedidos")
def listar_todos_pedidos():
    return jsonify({"dados": _controller().listar(), "sucesso": True}), 200


@pedido_bp.get("/pedidos/usuario/<int:usuario_id>")
def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": _controller().listar_por_usuario(usuario_id), "sucesso": True}), 200


@pedido_bp.put("/pedidos/<int:pedido_id>/status")
@require_auth(role=TipoUsuario.ADMIN.value)
def atualizar_status_pedido(pedido_id):
    _controller().atualizar_status(pedido_id, request.get_json(silent=True))
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
