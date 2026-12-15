"""Composition root: cria a app, carrega a config, instancia e injeta dependências, registra rotas."""
from __future__ import annotations

import logging

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from controllers.auth_controller import AuthController
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import init_db
from middlewares.error_handler import register_error_handlers
from routes.auth_routes import create_auth_blueprint
from routes.category_routes import create_category_blueprint
from routes.health_routes import health_bp
from routes.report_routes import create_report_blueprint
from routes.task_routes import create_task_blueprint
from routes.user_routes import create_user_blueprint
from services.notification_service import NotificationService
from services.token_service import TokenService


def create_app(settings: Settings | None = None) -> Flask:
    settings = settings or Settings.from_env()
    logging.basicConfig(level=settings.log_level, format='%(asctime)s %(levelname)s %(name)s: %(message)s')

    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=settings.database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=settings.secret_key,
    )
    if settings.cors_origins:
        CORS(app, origins=list(settings.cors_origins))
    init_db(app)

    token_service = TokenService(settings.secret_key, settings.token_max_age_seconds)
    notifier = NotificationService(settings.smtp)
    app.extensions['token_service'] = token_service

    app.register_blueprint(health_bp)
    app.register_blueprint(create_auth_blueprint(AuthController(token_service)))
    app.register_blueprint(create_task_blueprint(TaskController(notifier)))
    app.register_blueprint(create_user_blueprint(UserController()))
    app.register_blueprint(create_report_blueprint(ReportController()))
    app.register_blueprint(create_category_blueprint(CategoryController()))
    register_error_handlers(app)
    return app


if __name__ == '__main__':
    app_settings = Settings.from_env()
    create_app(app_settings).run(host=app_settings.host, port=app_settings.port, debug=app_settings.debug)
