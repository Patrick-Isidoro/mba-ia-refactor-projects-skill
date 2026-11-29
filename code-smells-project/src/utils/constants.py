from enum import Enum

API_VERSION = "1.0.0"

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"
NOME_PRODUTO_MIN = 2
NOME_PRODUTO_MAX = 200

TIPO_USUARIO_PADRAO = "cliente"
TIPO_USUARIO_ADMIN = "admin"


class PedidoStatus(str, Enum):
    PENDENTE = "pendente"
    APROVADO = "aprovado"
    ENVIADO = "enviado"
    ENTREGUE = "entregue"
    CANCELADO = "cancelado"


STATUS_PEDIDO_VALIDOS = tuple(status.value for status in PedidoStatus)

# (faturamento mínimo exclusivo, taxa de desconto), da faixa mais alta para a mais baixa
FAIXAS_DESCONTO = ((10_000, 0.10), (5_000, 0.05), (1_000, 0.02))
