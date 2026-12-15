from flask import Blueprint, jsonify, request

from controllers.user_controller import UserController
from middlewares.auth import current_user, optional_user, require_admin, require_self_or_admin


def create_user_blueprint(controller: UserController) -> Blueprint:
    bp = Blueprint('users', __name__)

    @bp.get('/users')
    @require_admin
    def get_users():
        return jsonify(controller.list_users()), 200

    @bp.get('/users/<int:user_id>')
    @require_self_or_admin()
    def get_user(user_id):
        return jsonify(controller.get_user(user_id)), 200

    @bp.post('/users')
    def create_user():
        # cadastro de conta é público; role diferente de "user" exige token de admin (checado no controller)
        return jsonify(controller.create_user(optional_user(), request.get_json(silent=True))), 201

    @bp.put('/users/<int:user_id>')
    @require_self_or_admin()
    def update_user(user_id):
        return jsonify(controller.update_user(current_user(), user_id, request.get_json(silent=True))), 200

    @bp.delete('/users/<int:user_id>')
    @require_admin
    def delete_user(user_id):
        return jsonify(controller.delete_user(user_id)), 200

    @bp.get('/users/<int:user_id>/tasks')
    @require_self_or_admin()
    def get_user_tasks(user_id):
        return jsonify(controller.get_user_tasks(user_id)), 200

    return bp
