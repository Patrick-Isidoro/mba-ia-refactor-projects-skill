"""Composition root: cria a app, carrega config, instancia e injeta dependências."""
import logging

from flask import Flask
from flask_cors import CORS

from src import database
from src.config import Settings
from src.controllers.admin_controller import AdminController
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.middlewares.error_handler import register_error_handlers
from src.services.notification_service import NotificationService
from src.services.token_service import TokenService
from src.views import admin_routes, pedido_routes, produto_routes, relatorio_routes, sistema_routes, usuario_routes

logger = logging.getLogger(__name__)

BLUEPRINTS = (sistema_routes, produto_routes, usuario_routes, pedido_routes, relatorio_routes, admin_routes)


def create_app(settings: Settings | None = None) -> Flask:
    settings = settings or Settings.from_env()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if settings.secret_key_gerada:
        logger.warning("SECRET_KEY não definida: usando chave aleatória (tokens expiram a cada reinício)")

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.secret_key,
        DEBUG=settings.debug,
        DATABASE_PATH=settings.database_path,
        SETTINGS=settings,
    )

    if settings.cors_origins:
        CORS(app, origins=list(settings.cors_origins))

    database.init_app(app, settings)

    token_service = TokenService(settings.secret_key, settings.token_max_age_seconds)
    notifier = NotificationService()
    get_db = database.get_db
    app.extensions["token_service"] = token_service
    app.extensions["controllers"] = {
        "sistema": SistemaController(get_db, settings.ambiente),
        "produto": ProdutoController(get_db),
        "usuario": UsuarioController(get_db, token_service),
        "pedido": PedidoController(get_db, notifier),
        "relatorio": RelatorioController(get_db),
        "admin": AdminController(get_db),
    }

    for module in BLUEPRINTS:
        app.register_blueprint(module.bp)
    register_error_handlers(app)
    return app
