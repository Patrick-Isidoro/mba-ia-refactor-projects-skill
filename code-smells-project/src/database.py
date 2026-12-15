"""Conexão SQLite por contexto da app (sem estado global), schema e seed."""
import logging
import sqlite3

from flask import current_app, g
from werkzeug.security import generate_password_hash

from src.models import usuario_model
from src.utils.constants import SENHA_INUTILIZAVEL, TIPO_ADMIN, TIPO_CLIENTE

logger = logging.getLogger(__name__)

SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_itens_pedido_pedido ON itens_pedido(pedido_id)",
    "CREATE INDEX IF NOT EXISTS idx_pedidos_usuario ON pedidos(usuario_id)",
)

PRODUTOS_SEED = (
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

USUARIOS_SEED = (
    ("Admin", "admin@loja.com", TIPO_ADMIN),
    ("João Silva", "joao@email.com", TIPO_CLIENTE),
    ("Maria Santos", "maria@email.com", TIPO_CLIENTE),
)


def _connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = _connect(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def _senha_seed(senha: str | None) -> str:
    return generate_password_hash(senha) if senha else SENHA_INUTILIZAVEL


def _seed(conn: sqlite3.Connection, settings) -> None:
    if conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] > 0:
        return
    senhas = {TIPO_ADMIN: settings.seed_admin_password, TIPO_CLIENTE: settings.seed_cliente_password}
    with conn:
        conn.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            PRODUTOS_SEED,
        )
        conn.executemany(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            [(nome, email, _senha_seed(senhas[tipo]), tipo) for nome, email, tipo in USUARIOS_SEED],
        )
    for tipo, variavel in ((TIPO_ADMIN, "SEED_ADMIN_PASSWORD"), (TIPO_CLIENTE, "SEED_CLIENTE_PASSWORD")):
        if not senhas[tipo]:
            logger.warning("%s não definida: usuários de seed do tipo '%s' foram criados sem senha utilizável", variavel, tipo)


def init_db(settings) -> None:
    conn = _connect(settings.database_path)
    try:
        with conn:
            for statement in SCHEMA:
                conn.execute(statement)
        try:
            with conn:
                conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_usuarios_email ON usuarios(email)")
        except sqlite3.IntegrityError:
            logger.warning("E-mails duplicados no banco: índice único de usuarios.email não foi criado")
        _seed(conn, settings)
        migrados = usuario_model.migrar_senhas_legadas(conn)
        if migrados:
            logger.info("%d senha(s) legada(s) em texto plano convertidas para hash", migrados)
    finally:
        conn.close()


def init_app(app, settings) -> None:
    app.teardown_appcontext(close_db)
    init_db(settings)
