"""Composition root: cria a app, carrega config, injeta dependências e registra rotas."""
import logging
import secrets

from flask import Flask
from flask_cors import CORS

from src import database
from src.config.settings import Settings
from src.controllers.admin_controller import AdminController
from src.controllers.health_controller import HealthController
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.usuario_controller import UsuarioController
from src.middlewares.error_handler import register_error_handlers
from src.services.notification_service import NotificationService
from src.views.admin_routes import create_admin_blueprint
from src.views.health_routes import create_health_blueprint
from src.views.index_routes import create_index_blueprint
from src.views.pedido_routes import create_pedido_blueprint
from src.views.produto_routes import create_produto_blueprint
from src.views.relatorio_routes import create_relatorio_blueprint
from src.views.usuario_routes import create_usuario_blueprint

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> Flask:
    settings = settings or Settings.from_env()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    secret_key = settings.secret_key
    if not secret_key:
        secret_key = secrets.token_hex(32)
        logger.warning("SECRET_KEY não definida: usando chave aleatória (apenas para desenvolvimento)")

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secret_key,
        DEBUG=settings.debug,
        DATABASE_PATH=settings.database_path,
        ADMIN_TOKEN=settings.admin_token,
        SETTINGS=settings,
    )
    CORS(app, origins=list(settings.cors_origins))

    database.init_app(app, settings)

    get_db = database.get_db
    notifier = NotificationService()

    app.register_blueprint(create_index_blueprint())
    app.register_blueprint(create_produto_blueprint(ProdutoController(get_db)))
    app.register_blueprint(create_usuario_blueprint(UsuarioController(get_db)))
    app.register_blueprint(create_pedido_blueprint(PedidoController(get_db, notifier)))
    app.register_blueprint(create_relatorio_blueprint(RelatorioController(get_db)))
    app.register_blueprint(create_health_blueprint(HealthController(get_db, settings.app_env)))
    app.register_blueprint(create_admin_blueprint(AdminController(get_db)))

    register_error_handlers(app)
    return app
