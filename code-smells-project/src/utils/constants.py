"""Constantes de domínio nomeadas."""
from enum import Enum

VERSAO_API = "1.0.0"

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"
NOME_PRODUTO_MIN = 2
NOME_PRODUTO_MAX = 200


class PedidoStatus(str, Enum):
    PENDENTE = "pendente"
    APROVADO = "aprovado"
    ENVIADO = "enviado"
    ENTREGUE = "entregue"
    CANCELADO = "cancelado"


STATUS_VALIDOS = frozenset(status.value for status in PedidoStatus)


class TipoUsuario(str, Enum):
    ADMIN = "admin"
    CLIENTE = "cliente"


# (faturamento mínimo exclusivo, taxa de desconto), do maior para o menor
FAIXAS_DESCONTO = ((10_000, 0.10), (5_000, 0.05), (1_000, 0.02))
