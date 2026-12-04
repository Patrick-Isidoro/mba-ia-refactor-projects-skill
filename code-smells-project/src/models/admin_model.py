"""Operações administrativas sobre o banco."""
import re
import sqlite3

from src.utils.errors import ValidationError

TABELAS_RESET = ("itens_pedido", "pedidos", "produtos", "usuarios")
SELECT_RE = re.compile(r"^\s*SELECT\b", re.IGNORECASE)


def resetar(db: sqlite3.Connection) -> None:
    with db:
        for tabela in TABELAS_RESET:
            db.execute(f"DELETE FROM {tabela}")  # nomes fixos, sem entrada externa


def consultar_somente_leitura(conn_leitura: sqlite3.Connection, sql: str) -> list[dict]:
    """Executa uma única consulta SELECT numa conexão aberta em modo somente leitura."""
    sql = sql.strip().rstrip(";").strip()
    if not SELECT_RE.match(sql) or ";" in sql:
        raise ValidationError("Apenas uma única consulta SELECT é permitida")
    try:
        return [dict(row) for row in conn_leitura.execute(sql).fetchall()]
    except sqlite3.Error:
        raise ValidationError("Consulta inválida") from None
