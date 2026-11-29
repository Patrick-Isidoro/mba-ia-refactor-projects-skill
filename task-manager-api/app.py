"""Composition root: cria a app, injeta dependências e registra rotas e handlers."""
import logging

from flask import Flask
from flask_cors import CORS

from config import Settings
from controllers.auth_controller import AuthController
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import create_category_routes
from routes.health_routes import create_health_routes
from routes.report_routes import create_report_routes
from routes.task_routes import create_task_routes
from routes.user_routes import create_user_routes
from services.notification_service import NotificationService
from services.token_service import TokenService


def create_app(settings=None):
    settings = settings or Settings.from_env()
    logging.basicConfig(level=settings.log_level, format='%(asctime)s %(levelname)s %(name)s: %(message)s')

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.secret_key,
        SQLALCHEMY_DATABASE_URI=settings.database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    CORS(app, origins=list(settings.cors_origins))
    db.init_app(app)

    notifier = NotificationService(
        host=settings.smtp_host,
        port=settings.smtp_port,
        user=settings.smtp_user,
        password=settings.smtp_password,
        enabled=settings.smtp_enabled,
    )
    token_service = TokenService(settings.secret_key)

    app.register_blueprint(create_health_routes())
    app.register_blueprint(create_task_routes(TaskController(notifier)))
    app.register_blueprint(create_user_routes(UserController(), AuthController(token_service)))
    app.register_blueprint(create_report_routes(ReportController()))
    app.register_blueprint(create_category_routes(CategoryController()))
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    app_settings = Settings.from_env()
    create_app(app_settings).run(host=app_settings.host, port=app_settings.port, debug=app_settings.debug)
