"""Pedidos: criação transacional com baixa de estoque condicional e listagem sem N+1."""
import json
import sqlite3

from src.utils.constants import PedidoStatus
from src.utils.errors import ValidationError


def criar(db: sqlite3.Connection, usuario_id: int, itens: list[dict]) -> dict:
    produto_ids = sorted({item["produto_id"] for item in itens})
    with db:  # commit no sucesso, rollback em qualquer exceção
        produtos = {
            row["id"]: row
            for row in db.execute(
                "SELECT id, nome, preco, estoque FROM produtos "
                "WHERE ativo = 1 AND id IN (SELECT value FROM json_each(?))",
                (json.dumps(produto_ids),),
            )
        }

        total = 0
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise ValidationError(f"Produto {item['produto_id']} não encontrado", sucesso=False)
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError(f"Estoque insuficiente para {produto['nome']}", sucesso=False)
            total += produto["preco"] * item["quantidade"]

        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, PedidoStatus.PENDENTE.value, total),
        ).lastrowid
        db.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [
                (pedido_id, item["produto_id"], item["quantidade"], produtos[item["produto_id"]]["preco"])
                for item in itens
            ],
        )
        for item in itens:
            # Decremento condicional: protege contra pedidos concorrentes que esgotaram o estoque
            baixa = db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (item["quantidade"], item["produto_id"], item["quantidade"]),
            )
            if baixa.rowcount == 0:
                nome = produtos[item["produto_id"]]["nome"]
                raise ValidationError(f"Estoque insuficiente para {nome}", sucesso=False)

    return {"pedido_id": pedido_id, "total": total}


def listar(db: sqlite3.Connection, usuario_id: int | None = None) -> list[dict]:
    if usuario_id is None:
        rows = db.execute("SELECT id, usuario_id, status, total, criado_em FROM pedidos ORDER BY id").fetchall()
    else:
        rows = db.execute(
            "SELECT id, usuario_id, status, total, criado_em FROM pedidos WHERE usuario_id = ? ORDER BY id",
            (usuario_id,),
        ).fetchall()

    pedidos = {
        row["id"]: {
            "id": row["id"],
            "usuario_id": row["usuario_id"],
            "status": row["status"],
            "total": row["total"],
            "criado_em": row["criado_em"],
            "itens": [],
        }
        for row in rows
    }
    if not pedidos:
        return []

    itens = db.execute(
        """
        SELECT i.pedido_id, i.produto_id, i.quantidade, i.preco_unitario,
               COALESCE(p.nome, 'Desconhecido') AS produto_nome
        FROM itens_pedido i
        LEFT JOIN produtos p ON p.id = i.produto_id
        WHERE i.pedido_id IN (SELECT value FROM json_each(?))
        ORDER BY i.id
        """,
        (json.dumps(list(pedidos)),),
    )
    for item in itens:
        pedidos[item["pedido_id"]]["itens"].append(
            {
                "produto_id": item["produto_id"],
                "produto_nome": item["produto_nome"],
                "quantidade": item["quantidade"],
                "preco_unitario": item["preco_unitario"],
            }
        )
    return list(pedidos.values())


def atualizar_status(db: sqlite3.Connection, pedido_id: int, novo_status: str) -> bool:
    with db:
        cursor = db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
    return cursor.rowcount > 0
