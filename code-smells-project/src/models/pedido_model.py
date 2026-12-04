"""Pedidos: criação transacional, baixa/devolução de estoque e transições de status."""
import sqlite3

from src.utils.constants import PedidoStatus
from src.utils.errors import NotFoundError, ValidationError

LISTAGEM_SQL = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    {where}
    ORDER BY p.id, i.id
"""


def _erro_pedido(mensagem: str) -> ValidationError:
    return ValidationError(mensagem, com_sucesso=True)


def _carregar_produtos(db: sqlite3.Connection, produto_ids: set[int]) -> dict[int, sqlite3.Row]:
    placeholders = ",".join("?" * len(produto_ids))
    rows = db.execute(
        f"SELECT id, nome, preco, estoque FROM produtos WHERE id IN ({placeholders})", tuple(produto_ids)
    )
    return {row["id"]: row for row in rows}


def criar(db: sqlite3.Connection, usuario_id: int, itens: list[dict]) -> dict:
    db.execute("BEGIN IMMEDIATE")
    try:
        produtos = _carregar_produtos(db, {item["produto_id"] for item in itens})
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise _erro_pedido(f"Produto {item['produto_id']} não encontrado")
            if produto["estoque"] < item["quantidade"]:
                raise _erro_pedido(f"Estoque insuficiente para {produto['nome']}")

        total = sum(produtos[item["produto_id"]]["preco"] * item["quantidade"] for item in itens)
        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, PedidoStatus.PENDENTE.value, total),
        ).lastrowid
        db.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [(pedido_id, i["produto_id"], i["quantidade"], produtos[i["produto_id"]]["preco"]) for i in itens],
        )
        for item in itens:
            # Baixa condicional: protege contra estoque negativo mesmo com itens repetidos.
            baixa = db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (item["quantidade"], item["produto_id"], item["quantidade"]),
            )
            if baixa.rowcount == 0:
                raise _erro_pedido(f"Estoque insuficiente para {produtos[item['produto_id']]['nome']}")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"pedido_id": pedido_id, "total": total}


def _agrupar(rows) -> list[dict]:
    pedidos: dict[int, dict] = {}
    for row in rows:
        pedido = pedidos.setdefault(row["id"], {
            "id": row["id"],
            "usuario_id": row["usuario_id"],
            "status": row["status"],
            "total": row["total"],
            "criado_em": row["criado_em"],
            "itens": [],
        })
        if row["produto_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] or "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def listar(db: sqlite3.Connection) -> list[dict]:
    return _agrupar(db.execute(LISTAGEM_SQL.format(where="")))


def listar_por_usuario(db: sqlite3.Connection, usuario_id: int) -> list[dict]:
    return _agrupar(db.execute(LISTAGEM_SQL.format(where="WHERE p.usuario_id = ?"), (usuario_id,)))


def atualizar_status(db: sqlite3.Connection, pedido_id: int, novo_status: str) -> None:
    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute("SELECT status FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        if row is None:
            raise NotFoundError("Pedido não encontrado")
        status_atual = row["status"]
        cancelado = PedidoStatus.CANCELADO.value
        if status_atual == cancelado and novo_status != cancelado:
            raise ValidationError("Pedido cancelado não pode mudar de status")
        if novo_status == cancelado and status_atual != cancelado:
            # Cancelamento devolve ao estoque o que o pedido reservou.
            db.execute(
                """UPDATE produtos SET estoque = estoque + (
                       SELECT SUM(i.quantidade) FROM itens_pedido i
                       WHERE i.pedido_id = ? AND i.produto_id = produtos.id)
                   WHERE id IN (SELECT produto_id FROM itens_pedido WHERE pedido_id = ?)""",
                (pedido_id, pedido_id),
            )
        db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
        db.commit()
    except Exception:
        db.rollback()
        raise
