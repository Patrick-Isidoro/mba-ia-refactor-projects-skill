"""Pedidos: escrita transacional com baixa de estoque atômica (T-09) e leitura sem N+1 (T-11)."""
import sqlite3
from collections import OrderedDict

from src.models import produto_model
from src.utils.constants import PedidoStatus
from src.utils.errors import BusinessRuleError, NotFoundError


def _quantidades_por_produto(itens: list[dict]) -> "OrderedDict[int, int]":
    quantidades: OrderedDict[int, int] = OrderedDict()
    for item in itens:
        quantidades[item["produto_id"]] = quantidades.get(item["produto_id"], 0) + item["quantidade"]
    return quantidades


def calcular_total(produtos: dict[int, dict], itens: list[dict]) -> float:
    return sum(produtos[item["produto_id"]]["preco"] * item["quantidade"] for item in itens)


def criar(db: sqlite3.Connection, usuario_id: int, itens: list[dict]) -> dict:
    """Valida estoque, grava pedido + itens e baixa o estoque numa única transação."""
    quantidades = _quantidades_por_produto(itens)
    with db:
        db.execute("BEGIN IMMEDIATE")
        produtos = produto_model.buscar_por_ids(db, list(quantidades))
        for produto_id, quantidade in quantidades.items():
            produto = produtos.get(produto_id)
            if produto is None:
                raise BusinessRuleError("Produto " + str(produto_id) + " não encontrado")
            if produto["estoque"] < quantidade:
                raise BusinessRuleError("Estoque insuficiente para " + produto["nome"])

        total = calcular_total(produtos, itens)
        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, PedidoStatus.PENDENTE.value, total),
        ).lastrowid
        db.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [(pedido_id, item["produto_id"], item["quantidade"], produtos[item["produto_id"]]["preco"])
             for item in itens],
        )
        for produto_id, quantidade in quantidades.items():
            baixa = db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (quantidade, produto_id, quantidade),
            )
            if baixa.rowcount != 1:  # rollback automático pelo `with db`
                raise BusinessRuleError("Estoque insuficiente para " + produtos[produto_id]["nome"])
    return {"pedido_id": pedido_id, "total": total}


def listar(db: sqlite3.Connection, usuario_id: int | None = None) -> list[dict]:
    """Pedidos com itens em uma única query (LEFT JOIN), no mesmo formato da versão legada."""
    sql = """
        SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
               i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
               pr.nome AS produto_nome
        FROM pedidos p
        LEFT JOIN itens_pedido i ON i.pedido_id = p.id
        LEFT JOIN produtos pr ON pr.id = i.produto_id
    """
    params: tuple = ()
    if usuario_id is not None:
        sql += " WHERE p.usuario_id = ?"
        params = (usuario_id,)
    sql += " ORDER BY p.id, i.id"

    pedidos: OrderedDict[int, dict] = OrderedDict()
    for row in db.execute(sql, params).fetchall():
        pedido = pedidos.get(row["id"])
        if pedido is None:
            pedido = pedidos[row["id"]] = {
                "id": row["id"],
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            }
        if row["item_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] if row["produto_nome"] is not None else "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def atualizar_status(db: sqlite3.Connection, pedido_id: int, novo_status: str) -> str:
    """Aplica a transição de status. Cancelar devolve o estoque uma única vez. Retorna o status anterior."""
    cancelado = PedidoStatus.CANCELADO.value
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT status FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        if row is None:
            raise NotFoundError("Pedido não encontrado")
        anterior = row["status"]
        if anterior == cancelado and novo_status != cancelado:
            raise BusinessRuleError("Pedido cancelado não pode mudar de status")

        db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
        if novo_status == cancelado and anterior != cancelado:
            db.execute(
                """
                UPDATE produtos
                SET estoque = estoque + (
                    SELECT SUM(i.quantidade) FROM itens_pedido i
                    WHERE i.pedido_id = ? AND i.produto_id = produtos.id
                )
                WHERE id IN (SELECT produto_id FROM itens_pedido WHERE pedido_id = ?)
                """,
                (pedido_id, pedido_id),
            )
    return anterior
