from flask import Blueprint, current_app, jsonify, request

from controllers import auth_controller, user_controller
from middlewares.auth import current_user_or_none, require_auth
from utils.constants import ADMIN_ROLE

user_bp = Blueprint('users', __name__)


@user_bp.get('/users')
def get_users():
    return jsonify(user_controller.list_users()), 200


@user_bp.get('/users/<int:user_id>')
def get_user(user_id):
    return jsonify(user_controller.get_user(user_id)), 200


@user_bp.post('/users')
def create_user():
    data = request.get_json(silent=True)
    return jsonify(user_controller.create_user(data, current_user_or_none())), 201


@user_bp.put('/users/<int:user_id>')
def update_user(user_id):
    data = request.get_json(silent=True)
    return jsonify(user_controller.update_user(user_id, data, current_user_or_none())), 200


@user_bp.delete('/users/<int:user_id>')
@require_auth(role=ADMIN_ROLE)
def delete_user(user_id):
    return jsonify(user_controller.delete_user(user_id)), 200


@user_bp.get('/users/<int:user_id>/tasks')
def get_user_tasks(user_id):
    return jsonify(user_controller.list_user_tasks(user_id)), 200


@user_bp.post('/login')
def login():
    token_service = current_app.extensions['token_service']
    return jsonify(auth_controller.login(request.get_json(silent=True), token_service)), 200
