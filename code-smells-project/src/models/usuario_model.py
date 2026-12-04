"""Acesso a dados de usuários e verificação de senha."""
import hmac
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from src.utils.constants import TipoUsuario

# Prefixos gerados por werkzeug.security; qualquer outro valor é senha legada em texto puro.
HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def serializar(row: sqlite3.Row) -> dict:
    """Representação pública: nunca inclui a senha."""
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


def listar(db: sqlite3.Connection) -> list[dict]:
    return [serializar(row) for row in db.execute("SELECT * FROM usuarios")]


def buscar_por_id(db: sqlite3.Connection, usuario_id: int) -> dict | None:
    row = db.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return serializar(row) if row else None


def email_existe(db: sqlite3.Connection, email: str) -> bool:
    return db.execute("SELECT 1 FROM usuarios WHERE email = ? LIMIT 1", (email,)).fetchone() is not None


def criar(db: sqlite3.Connection, nome: str, email: str, senha: str, tipo: str = TipoUsuario.CLIENTE.value) -> int:
    with db:
        cursor = db.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )
    return cursor.lastrowid


def _senha_confere(db: sqlite3.Connection, row: sqlite3.Row, senha: str) -> bool:
    armazenada = row["senha"] or ""
    if armazenada.startswith(HASH_PREFIXES):
        return check_password_hash(armazenada, senha)
    # Migração: senha legada em texto puro é conferida uma vez e regravada com hash.
    if hmac.compare_digest(armazenada.encode(), senha.encode()):
        with db:
            db.execute("UPDATE usuarios SET senha = ? WHERE id = ?", (generate_password_hash(senha), row["id"]))
        return True
    return False


def autenticar(db: sqlite3.Connection, email: str, senha: str) -> dict | None:
    row = db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
    if row is None or not _senha_confere(db, row, senha):
        return None
    return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}
