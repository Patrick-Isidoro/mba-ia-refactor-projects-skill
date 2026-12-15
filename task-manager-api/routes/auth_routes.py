from flask import Blueprint, jsonify, request

from controllers.auth_controller import AuthController


def create_auth_blueprint(controller: AuthController) -> Blueprint:
    bp = Blueprint('auth', __name__)

    @bp.post('/login')
    def login():
        return jsonify(controller.login(request.get_json(silent=True))), 200

    return bp
