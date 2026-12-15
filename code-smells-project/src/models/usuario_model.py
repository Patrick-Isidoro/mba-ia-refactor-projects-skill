"""Acesso a dados de usuários, hash de senha (T-05) e serialização sem senha (T-06)."""
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from src.utils.constants import SENHA_INUTILIZAVEL, TIPO_CLIENTE

_PREFIXOS_HASH = ("scrypt:", "pbkdf2:")
_SELECT = "SELECT id, nome, email, senha, tipo, criado_em FROM usuarios"


def to_public_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


def to_login_dict(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}


def _is_hash(valor) -> bool:
    return isinstance(valor, str) and valor.startswith(_PREFIXOS_HASH)


def listar(db: sqlite3.Connection) -> list[dict]:
    return [to_public_dict(row) for row in db.execute(_SELECT).fetchall()]


def buscar_por_id(db: sqlite3.Connection, usuario_id: int) -> dict | None:
    row = db.execute(_SELECT + " WHERE id = ?", (usuario_id,)).fetchone()
    return to_public_dict(row) if row else None


def existe(db: sqlite3.Connection, usuario_id: int) -> bool:
    return db.execute("SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)).fetchone() is not None


def email_em_uso(db: sqlite3.Connection, email: str) -> bool:
    return db.execute("SELECT 1 FROM usuarios WHERE lower(email) = ?", (email.lower(),)).fetchone() is not None


def criar(db: sqlite3.Connection, nome: str, email: str, senha: str, tipo: str = TIPO_CLIENTE) -> int:
    with db:
        cursor = db.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )
    return cursor.lastrowid


def autenticar(db: sqlite3.Connection, email: str, senha: str) -> dict | None:
    row = db.execute(_SELECT + " WHERE lower(email) = ?", (email.lower(),)).fetchone()
    if row is None or not _is_hash(row["senha"]):
        return None
    if not check_password_hash(row["senha"], senha):
        return None
    return to_login_dict(row)


def migrar_senhas_legadas(db: sqlite3.Connection) -> int:
    """Converte senhas gravadas em texto plano (versão legada) para hash."""
    rows = db.execute("SELECT id, senha FROM usuarios").fetchall()
    legadas = [
        (generate_password_hash(row["senha"]), row["id"])
        for row in rows
        if row["senha"] and row["senha"] != SENHA_INUTILIZAVEL and not _is_hash(row["senha"])
    ]
    if legadas:
        with db:
            db.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", legadas)
    return len(legadas)
