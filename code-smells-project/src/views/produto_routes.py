from flask import Blueprint, current_app, jsonify, request

from src.middlewares.auth import require_auth
from src.utils.constants import TipoUsuario

produto_bp = Blueprint("produtos", __name__)


def _controller():
    return current_app.extensions["controllers"]["produto"]


@produto_bp.get("/produtos")
def listar_produtos():
    return jsonify({"dados": _controller().listar(), "sucesso": True}), 200


@produto_bp.get("/produtos/busca")
def buscar_produtos():
    resultados = _controller().buscar(request.args)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


@produto_bp.get("/produtos/<int:produto_id>")
def buscar_produto(produto_id):
    return jsonify({"dados": _controller().obter(produto_id), "sucesso": True}), 200


@produto_bp.post("/produtos")
def criar_produto():
    produto_id = _controller().criar(request.get_json(silent=True))
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


@produto_bp.put("/produtos/<int:produto_id>")
def atualizar_produto(produto_id):
    _controller().atualizar(produto_id, request.get_json(silent=True))
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


@produto_bp.delete("/produtos/<int:produto_id>")
@require_auth(role=TipoUsuario.ADMIN.value)
def deletar_produto(produto_id):
    _controller().deletar(produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
