"""Acesso a dados de produtos (queries parametrizadas) e serialização."""
import sqlite3

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
_SELECT = "SELECT " + ", ".join(CAMPOS) + " FROM produtos"


def to_dict(row: sqlite3.Row) -> dict:
    return {campo: row[campo] for campo in CAMPOS}


def listar(db: sqlite3.Connection) -> list[dict]:
    return [to_dict(row) for row in db.execute(_SELECT).fetchall()]


def buscar_por_id(db: sqlite3.Connection, produto_id: int) -> dict | None:
    row = db.execute(_SELECT + " WHERE id = ?", (produto_id,)).fetchone()
    return to_dict(row) if row else None


def buscar_por_ids(db: sqlite3.Connection, produto_ids: list[int]) -> dict[int, dict]:
    if not produto_ids:
        return {}
    placeholders = ", ".join("?" for _ in produto_ids)
    rows = db.execute(_SELECT + f" WHERE id IN ({placeholders})", list(produto_ids)).fetchall()
    return {row["id"]: to_dict(row) for row in rows}


def buscar(db: sqlite3.Connection, termo: str, categoria: str | None,
           preco_min: float | None, preco_max: float | None) -> list[dict]:
    clausulas, params = ["1=1"], []
    if termo:
        clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        clausulas.append("categoria = ?")
        params.append(categoria)
    if preco_min is not None:
        clausulas.append("preco >= ?")
        params.append(preco_min)
    if preco_max is not None:
        clausulas.append("preco <= ?")
        params.append(preco_max)
    # Só fragmentos fixos entram na string; os valores vão em params.
    rows = db.execute(_SELECT + " WHERE " + " AND ".join(clausulas), params).fetchall()
    return [to_dict(row) for row in rows]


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
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (produto["nome"], produto["descricao"], produto["preco"], produto["estoque"],
             produto["categoria"], produto_id),
        )


def deletar(db: sqlite3.Connection, produto_id: int) -> None:
    with db:
        db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
