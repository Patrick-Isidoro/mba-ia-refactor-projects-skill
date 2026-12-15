from flask import Blueprint, jsonify, request

from src.middlewares.auth import require_admin, require_auth, usuario_atual
from src.views import controller

bp = Blueprint("usuarios", __name__)


@bp.get("/usuarios")
@require_admin
def listar_usuarios():
    return jsonify({"dados": controller("usuario").listar(), "sucesso": True}), 200


@bp.get("/usuarios/<int:usuario_id>")
@require_auth()
def buscar_usuario(usuario_id):
    usuario = controller("usuario").obter(usuario_id, usuario_atual())
    return jsonify({"dados": usuario, "sucesso": True}), 200


@bp.post("/usuarios")
def criar_usuario():
    usuario_id = controller("usuario").criar(request.get_json(silent=True))
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


@bp.post("/login")
def login():
    usuario = controller("usuario").login(request.get_json(silent=True))
    return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
