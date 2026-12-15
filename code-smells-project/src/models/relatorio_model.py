"""Relatório de vendas: agregações com GROUP BY (T-11) e regra de desconto (T-07)."""
import sqlite3

from src.utils.constants import PedidoStatus

# (faturamento acima de, taxa de desconto), da maior faixa para a menor.
DESCONTO_FAIXAS = ((10_000, 0.10), (5_000, 0.05), (1_000, 0.02))


def calcular_desconto(faturamento: float) -> float:
    for limite, taxa in DESCONTO_FAIXAS:
        if faturamento > limite:
            return faturamento * taxa
    return 0


def relatorio_vendas(db: sqlite3.Connection) -> dict:
    totais = db.execute(
        "SELECT COUNT(*) AS total_pedidos, COALESCE(SUM(total), 0) AS faturamento FROM pedidos"
    ).fetchone()
    por_status = dict(db.execute("SELECT status, COUNT(*) FROM pedidos GROUP BY status").fetchall())

    total_pedidos = totais["total_pedidos"]
    faturamento = totais["faturamento"]
    desconto = calcular_desconto(faturamento)
    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": por_status.get(PedidoStatus.PENDENTE.value, 0),
        "pedidos_aprovados": por_status.get(PedidoStatus.APROVADO.value, 0),
        "pedidos_cancelados": por_status.get(PedidoStatus.CANCELADO.value, 0),
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }


def contagens(db: sqlite3.Connection) -> dict:
    row = db.execute(
        """
        SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
               (SELECT COUNT(*) FROM usuarios) AS usuarios,
               (SELECT COUNT(*) FROM pedidos)  AS pedidos
        """
    ).fetchone()
    return {"produtos": row["produtos"], "usuarios": row["usuarios"], "pedidos": row["pedidos"]}
