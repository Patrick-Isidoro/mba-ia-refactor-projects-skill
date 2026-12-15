"""Operações administrativas sobre o banco."""
import sqlite3

_TABELAS_EM_ORDEM = ("itens_pedido", "pedidos", "produtos", "usuarios")


def resetar_banco(db: sqlite3.Connection) -> None:
    with db:
        for tabela in _TABELAS_EM_ORDEM:  # nomes fixos, nenhum valor externo
            db.execute(f"DELETE FROM {tabela}")
