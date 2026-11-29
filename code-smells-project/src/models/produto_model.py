"""Acesso a dados de produtos. Exclusão é lógica (ativo = 0) para preservar o histórico de pedidos."""
import sqlite3

_CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def serializar(row: sqlite3.Row) -> dict:
    return {campo: row[campo] for campo in _CAMPOS}


def listar(db: sqlite3.Connection) -> list[dict]:
    rows = db.execute(
        "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em "
        "FROM produtos WHERE ativo = 1 ORDER BY id"
    ).fetchall()
    return [serializar(row) for row in rows]


def buscar_por_id(db: sqlite3.Connection, produto_id: int) -> dict | None:
    row = db.execute(
        "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em "
        "FROM produtos WHERE id = ? AND ativo = 1",
        (produto_id,),
    ).fetchone()
    return serializar(row) if row else None


def buscar(
    db: sqlite3.Connection,
    termo: str | None,
    categoria: str | None,
    preco_min: float | None,
    preco_max: float | None,
) -> list[dict]:
    rows = db.execute(
        """
        SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em
        FROM produtos
        WHERE ativo = 1
          AND (:termo IS NULL OR nome LIKE :padrao OR descricao LIKE :padrao)
          AND (:categoria IS NULL OR categoria = :categoria)
          AND (:preco_min IS NULL OR preco >= :preco_min)
          AND (:preco_max IS NULL OR preco <= :preco_max)
        ORDER BY id
        """,
        {
            "termo": termo,
            "padrao": f"%{termo}%" if termo else None,
            "categoria": categoria,
            "preco_min": preco_min,
            "preco_max": preco_max,
        },
    ).fetchall()
    return [serializar(row) for row in rows]


def criar(db: sqlite3.Connection, produto: dict) -> int:
    with db:
        cursor = db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (produto["nome"], produto["descricao"], produto["preco"], produto["estoque"], produto["categoria"]),
        )
    return cursor.lastrowid


def atualizar(db: sqlite3.Connection, produto_id: int, produto: dict) -> None:
    with db:
        db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? "
            "WHERE id = ? AND ativo = 1",
            (
                produto["nome"],
                produto["descricao"],
                produto["preco"],
                produto["estoque"],
                produto["categoria"],
                produto_id,
            ),
        )


def desativar(db: sqlite3.Connection, produto_id: int) -> bool:
    with db:
        cursor = db.execute("UPDATE produtos SET ativo = 0 WHERE id = ? AND ativo = 1", (produto_id,))
    return cursor.rowcount > 0
