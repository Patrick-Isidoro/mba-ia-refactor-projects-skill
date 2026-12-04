from flask import Blueprint, current_app, jsonify, request

usuario_bp = Blueprint("usuarios", __name__)


def _controller():
    return current_app.extensions["controllers"]["usuario"]


@usuario_bp.get("/usuarios")
def listar_usuarios():
    return jsonify({"dados": _controller().listar(), "sucesso": True}), 200


@usuario_bp.get("/usuarios/<int:usuario_id>")
def buscar_usuario(usuario_id):
    return jsonify({"dados": _controller().obter(usuario_id), "sucesso": True}), 200


@usuario_bp.post("/usuarios")
def criar_usuario():
    usuario_id = _controller().criar(request.get_json(silent=True))
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


@usuario_bp.post("/login")
def login():
    usuario = _controller().login(request.get_json(silent=True))
    return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
