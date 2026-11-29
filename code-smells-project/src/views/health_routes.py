from flask import Blueprint, jsonify

from src.controllers.health_controller import HealthController


def create_health_blueprint(controller: HealthController) -> Blueprint:
    bp = Blueprint("health", __name__)

    @bp.get("/health")
    def health_check():
        saudavel, payload = controller.verificar()
        return jsonify(payload), 200 if saudavel else 500

    return bp
