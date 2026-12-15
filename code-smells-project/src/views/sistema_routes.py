from flask import Blueprint, jsonify

from src.views import controller

bp = Blueprint("sistema", __name__)


@bp.get("/")
def index():
    return jsonify(controller("sistema").index())


@bp.get("/health")
def health_check():
    corpo, ok = controller("sistema").health()
    return jsonify(corpo), 200 if ok else 500
