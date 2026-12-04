"""Composition root: cria a app, carrega config, injeta dependências e registra rotas."""
import logging

from flask import Flask
from flask_cors import CORS

from src import database
from src.config.settings import Settings
from src.controllers.admin_controller import AdminController
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.usuario_controller import UsuarioController
from src.middlewares.error_handler import register_error_handlers
from src.services.notification_service import NotificationService
from src.services.token_service import TokenService
from src.views.admin_routes import admin_bp
from src.views.pedido_routes import pedido_bp
from src.views.produto_routes import produto_bp
from src.views.relatorio_routes import relatorio_bp
from src.views.usuario_routes import usuario_bp


def create_app(settings: Settings | None = None) -> Flask:
    settings = settings or Settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.update(SECRET_KEY=settings.secret_key, DEBUG=settings.debug, DATABASE_PATH=settings.database_path)
    CORS(app, origins=settings.cors_origins)

    database.init_app(app)

    token_service = TokenService(settings.secret_key, settings.token_max_age)
    app.extensions["token_service"] = token_service
    app.extensions["controllers"] = {
        "produto": ProdutoController(database.get_db),
        "usuario": UsuarioController(database.get_db, token_service),
        "pedido": PedidoController(database.get_db, NotificationService()),
        "relatorio": RelatorioController(database.get_db, settings.app_env),
        "admin": AdminController(
            database.get_db, lambda: database.connect(settings.database_path, read_only=True)
        ),
    }

    register_error_handlers(app)
    for blueprint in (relatorio_bp, produto_bp, usuario_bp, pedido_bp, admin_bp):
        app.register_blueprint(blueprint)
    return app
