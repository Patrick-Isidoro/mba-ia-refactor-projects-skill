"""Acesso a dados de usuários. A senha só existe como hash e nunca é serializada."""
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from src.utils.constants import TIPO_USUARIO_PADRAO

_PREFIXOS_HASH = ("scrypt:", "pbkdf2:")


def serializar(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


def listar(db: sqlite3.Connection) -> list[dict]:
    rows = db.execute("SELECT id, nome, email, tipo, criado_em FROM usuarios ORDER BY id").fetchall()
    return [serializar(row) for row in rows]


def buscar_por_id(db: sqlite3.Connection, usuario_id: int) -> dict | None:
    row = db.execute(
        "SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?", (usuario_id,)
    ).fetchone()
    return serializar(row) if row else None


def email_cadastrado(db: sqlite3.Connection, email: str) -> bool:
    return db.execute("SELECT 1 FROM usuarios WHERE email = ?", (email,)).fetchone() is not None


def criar(db: sqlite3.Connection, nome: str, email: str, senha: str, tipo: str = TIPO_USUARIO_PADRAO) -> int:
    with db:
        cursor = db.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )
    return cursor.lastrowid


def autenticar(db: sqlite3.Connection, email: str, senha: str) -> dict | None:
    row = db.execute("SELECT id, nome, email, senha, tipo FROM usuarios WHERE email = ?", (email,)).fetchone()
    if row is None or not check_password_hash(row["senha"], senha):
        return None
    return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}


def migrar_senhas_legadas(db: sqlite3.Connection) -> int:
    """Converte senhas gravadas em texto puro pela versão anterior para hash."""
    rows = db.execute("SELECT id, senha FROM usuarios").fetchall()
    legadas = [
        (generate_password_hash(row["senha"]), row["id"])
        for row in rows
        if row["senha"] and not row["senha"].startswith(_PREFIXOS_HASH)
    ]
    if legadas:
        with db:
            db.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", legadas)
    return len(legadas)
