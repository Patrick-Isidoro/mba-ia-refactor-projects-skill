from flask import Blueprint, jsonify, request

from controllers.task_controller import TaskController
from middlewares.auth import current_user, require_admin, require_auth


def create_task_blueprint(controller: TaskController) -> Blueprint:
    bp = Blueprint('tasks', __name__)

    @bp.get('/tasks')
    @require_auth()
    def get_tasks():
        return jsonify(controller.list_tasks()), 200

    @bp.get('/tasks/<int:task_id>')
    @require_auth()
    def get_task(task_id):
        return jsonify(controller.get_task(task_id)), 200

    @bp.post('/tasks')
    @require_auth()
    def create_task():
        return jsonify(controller.create_task(current_user(), request.get_json(silent=True))), 201

    @bp.put('/tasks/<int:task_id>')
    @require_auth()
    def update_task(task_id):
        return jsonify(controller.update_task(current_user(), task_id, request.get_json(silent=True))), 200

    @bp.delete('/tasks/<int:task_id>')
    @require_admin
    def delete_task(task_id):
        return jsonify(controller.delete_task(task_id)), 200

    @bp.get('/tasks/search')
    @require_auth()
    def search_tasks():
        return jsonify(controller.search(request.args)), 200

    @bp.get('/tasks/stats')
    @require_auth()
    def task_stats():
        return jsonify(controller.stats()), 200

    return bp
