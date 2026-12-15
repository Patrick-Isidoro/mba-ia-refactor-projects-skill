from flask import Blueprint, jsonify

from controllers.report_controller import ReportController
from middlewares.auth import require_admin, require_self_or_admin


def create_report_blueprint(controller: ReportController) -> Blueprint:
    bp = Blueprint('reports', __name__)

    @bp.get('/reports/summary')
    @require_admin
    def summary_report():
        return jsonify(controller.summary()), 200

    @bp.get('/reports/user/<int:user_id>')
    @require_self_or_admin()
    def user_report(user_id):
        return jsonify(controller.user_report(user_id)), 200

    return bp
