"""Relatório de vendas: agregação em uma query e regra de desconto."""
import sqlite3

from src.utils.constants import FAIXAS_DESCONTO, PedidoStatus


def calcular_desconto(faturamento: float) -> float:
    for limite, taxa in FAIXAS_DESCONTO:
        if faturamento > limite:
            return faturamento * taxa
    return 0.0


def relatorio_vendas(db: sqlite3.Connection) -> dict:
    row = db.execute(
        """SELECT COUNT(*) AS total_pedidos,
                  COALESCE(SUM(total), 0) AS faturamento,
                  COALESCE(SUM(status = ?), 0) AS pendentes,
                  COALESCE(SUM(status = ?), 0) AS aprovados,
                  COALESCE(SUM(status = ?), 0) AS cancelados
           FROM pedidos""",
        (PedidoStatus.PENDENTE.value, PedidoStatus.APROVADO.value, PedidoStatus.CANCELADO.value),
    ).fetchone()

    total_pedidos = row["total_pedidos"]
    faturamento = row["faturamento"]
    desconto = calcular_desconto(faturamento)
    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": row["pendentes"],
        "pedidos_aprovados": row["aprovados"],
        "pedidos_cancelados": row["cancelados"],
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }


def contagens(db: sqlite3.Connection) -> dict:
    row = db.execute(
        """SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
                  (SELECT COUNT(*) FROM usuarios) AS usuarios,
                  (SELECT COUNT(*) FROM pedidos) AS pedidos"""
    ).fetchone()
    return {"produtos": row["produtos"], "usuarios": row["usuarios"], "pedidos": row["pedidos"]}
