from flask import Blueprint, jsonify, request

from src.middlewares.auth import require_admin
from src.views import controller

bp = Blueprint("produtos", __name__)


@bp.get("/produtos")
def listar_produtos():
    return jsonify({"dados": controller("produto").listar(), "sucesso": True}), 200


@bp.get("/produtos/busca")
def buscar_produtos():
    resultados = controller("produto").buscar(request.args)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


@bp.get("/produtos/<int:produto_id>")
def buscar_produto(produto_id):
    return jsonify({"dados": controller("produto").obter(produto_id), "sucesso": True}), 200


@bp.post("/produtos")
@require_admin
def criar_produto():
    produto_id = controller("produto").criar(request.get_json(silent=True))
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


@bp.put("/produtos/<int:produto_id>")
@require_admin
def atualizar_produto(produto_id):
    controller("produto").atualizar(produto_id, request.get_json(silent=True))
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


@bp.delete("/produtos/<int:produto_id>")
@require_admin
def deletar_produto(produto_id):
    controller("produto").deletar(produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
