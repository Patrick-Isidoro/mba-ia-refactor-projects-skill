from enum import Enum

API_VERSAO = "1.0.0"

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"

NOME_PRODUTO_MIN = 2
NOME_PRODUTO_MAX = 200

TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"

# Marca de conta sem senha utilizável (seed sem senha configurada no ambiente).
SENHA_INUTILIZAVEL = "!"


class PedidoStatus(str, Enum):
    PENDENTE = "pendente"
    APROVADO = "aprovado"
    ENVIADO = "enviado"
    ENTREGUE = "entregue"
    CANCELADO = "cancelado"


STATUS_VALIDOS = frozenset(status.value for status in PedidoStatus)
