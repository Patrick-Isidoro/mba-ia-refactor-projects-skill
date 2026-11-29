"""Conexão SQLite por contexto de aplicação, schema e dados de demonstração."""
import logging
import secrets
import sqlite3

from flask import Flask, current_app, g

from src.config.settings import Settings
from src.models import usuario_model
from src.utils.constants import TIPO_USUARIO_ADMIN, TIPO_USUARIO_PADRAO

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    descricao TEXT,
    preco REAL,
    estoque INTEGER,
    categoria TEXT,
    ativo INTEGER DEFAULT 1,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    email TEXT,
    senha TEXT,
    tipo TEXT DEFAULT 'cliente',
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER,
    status TEXT DEFAULT 'pendente',
    total REAL,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS itens_pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER,
    produto_id INTEGER,
    quantidade INTEGER,
    preco_unitario REAL
);
CREATE INDEX IF NOT EXISTS idx_itens_pedido_pedido_id ON itens_pedido (pedido_id);
CREATE INDEX IF NOT EXISTS idx_pedidos_usuario_id ON pedidos (usuario_id);
"""

PRODUTOS_DEMO = (
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
)

# Contas de demonstração para desenvolvimento local (desligue com SEED_DEMO_DATA=false).
CLIENTES_DEMO = (
    ("João Silva", "joao@email.com", "123456"),
    ("Maria Santos", "maria@email.com", "senha123"),
)


def connect(database_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc: BaseException | None = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def _seed(db: sqlite3.Connection, settings: Settings) -> None:
    with db:
        db.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            PRODUTOS_DEMO,
        )
    admin_password = settings.seed_admin_password
    if not admin_password:
        admin_password = secrets.token_urlsafe(16)
        logger.warning("SEED_ADMIN_PASSWORD não definido: conta admin@loja.com criada com senha aleatória")
    usuario_model.criar(db, "Admin", "admin@loja.com", admin_password, TIPO_USUARIO_ADMIN)
    for nome, email, senha in CLIENTES_DEMO:
        usuario_model.criar(db, nome, email, senha, TIPO_USUARIO_PADRAO)
    logger.info("Banco populado com dados de demonstração")


def init_db(db: sqlite3.Connection, settings: Settings) -> None:
    db.executescript(SCHEMA)
    banco_vazio = db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0
    if banco_vazio and settings.seed_demo_data:
        _seed(db, settings)
    migradas = usuario_model.migrar_senhas_legadas(db)
    if migradas:
        logger.info("%d senha(s) legada(s) convertida(s) para hash", migradas)


def init_app(app: Flask, settings: Settings) -> None:
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db(get_db(), settings)
