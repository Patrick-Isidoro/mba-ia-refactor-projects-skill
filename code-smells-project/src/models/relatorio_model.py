"""Agregações de vendas e regra de desconto por faixa de faturamento."""
import sqlite3

from src.utils.constants import FAIXAS_DESCONTO, PedidoStatus


def calcular_desconto(faturamento: float) -> float:
    for limite, taxa in FAIXAS_DESCONTO:
        if faturamento > limite:
            return faturamento * taxa
    return 0


def relatorio_vendas(db: sqlite3.Connection) -> dict:
    row = db.execute(
        """
        SELECT COUNT(*) AS total_pedidos,
               COALESCE(SUM(total), 0) AS faturamento,
               COUNT(CASE WHEN status = :pendente THEN 1 END) AS pendentes,
               COUNT(CASE WHEN status = :aprovado THEN 1 END) AS aprovados,
               COUNT(CASE WHEN status = :cancelado THEN 1 END) AS cancelados
        FROM pedidos
        """,
        {
            "pendente": PedidoStatus.PENDENTE.value,
            "aprovado": PedidoStatus.APROVADO.value,
            "cancelado": PedidoStatus.CANCELADO.value,
        },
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


def contar_registros(db: sqlite3.Connection) -> dict:
    row = db.execute(
        """
        SELECT (SELECT COUNT(*) FROM produtos WHERE ativo = 1) AS produtos,
               (SELECT COUNT(*) FROM usuarios) AS usuarios,
               (SELECT COUNT(*) FROM pedidos) AS pedidos
        """
    ).fetchone()
    return {"produtos": row["produtos"], "usuarios": row["usuarios"], "pedidos": row["pedidos"]}
