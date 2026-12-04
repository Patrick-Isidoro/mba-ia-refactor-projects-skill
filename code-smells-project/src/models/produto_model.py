"""Acesso a dados de produtos."""
import sqlite3

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def serializar(row: sqlite3.Row) -> dict:
    return {campo: row[campo] for campo in CAMPOS}


def listar(db: sqlite3.Connection) -> list[dict]:
    return [serializar(row) for row in db.execute("SELECT * FROM produtos")]


def buscar_por_id(db: sqlite3.Connection, produto_id: int) -> dict | None:
    row = db.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    return serializar(row) if row else None


def buscar(db: sqlite3.Connection, termo: str, categoria=None, preco_min=None, preco_max=None) -> list[dict]:
    clausulas, params = ["1=1"], []
    if termo:
        clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        clausulas.append("categoria = ?")
        params.append(categoria)
    if preco_min:
        clausulas.append("preco >= ?")
        params.append(preco_min)
    if preco_max:
        clausulas.append("preco <= ?")
        params.append(preco_max)
    # Só fragmentos fixos são interpolados; valores seguem em params.
    query = f"SELECT * FROM produtos WHERE {' AND '.join(clausulas)}"
    return [serializar(row) for row in db.execute(query, params)]


def criar(db: sqlite3.Connection, nome, descricao, preco, estoque, categoria) -> int:
    with db:
        cursor = db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        )
    return cursor.lastrowid


def atualizar(db: sqlite3.Connection, produto_id, nome, descricao, preco, estoque, categoria) -> None:
    with db:
        db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )


def possui_pedidos(db: sqlite3.Connection, produto_id: int) -> bool:
    return db.execute("SELECT 1 FROM itens_pedido WHERE produto_id = ? LIMIT 1", (produto_id,)).fetchone() is not None


def deletar(db: sqlite3.Connection, produto_id: int) -> None:
    with db:
        db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
