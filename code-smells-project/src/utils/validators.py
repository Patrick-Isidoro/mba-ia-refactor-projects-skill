"""Validação de formato da entrada. Mensagens preservadas do contrato original quando existiam."""
import re

from src.utils.constants import (
    CATEGORIA_PADRAO,
    CATEGORIAS_VALIDAS,
    NOME_PRODUTO_MAX,
    NOME_PRODUTO_MIN,
    STATUS_PEDIDO_VALIDOS,
)
from src.utils.errors import ValidationError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_number(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _is_positive_int(valor) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool) and valor > 0


def exigir_corpo(dados) -> dict:
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    return dados


def validar_produto(dados) -> dict:
    dados = exigir_corpo(dados)
    for campo, mensagem in (
        ("nome", "Nome é obrigatório"),
        ("preco", "Preço é obrigatório"),
        ("estoque", "Estoque é obrigatório"),
    ):
        if campo not in dados:
            raise ValidationError(mensagem)

    nome = dados["nome"]
    descricao = dados.get("descricao") or ""
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not isinstance(nome, str):
        raise ValidationError("Nome deve ser texto")
    if not isinstance(descricao, str):
        raise ValidationError("Descrição deve ser texto")
    if not _is_number(preco):
        raise ValidationError("Preço deve ser numérico")
    if isinstance(estoque, bool) or not isinstance(estoque, int):
        raise ValidationError("Estoque deve ser um número inteiro")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < NOME_PRODUTO_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_PRODUTO_MAX:
        raise ValidationError("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(list(CATEGORIAS_VALIDAS)))

    return {"nome": nome, "descricao": descricao, "preco": preco, "estoque": estoque, "categoria": categoria}


def validar_filtro_preco(valor, campo: str) -> float | None:
    if valor in (None, ""):
        return None
    try:
        return float(valor)
    except (TypeError, ValueError):
        raise ValidationError(f"{campo} inválido") from None


def validar_usuario(dados) -> dict:
    dados = exigir_corpo(dados)
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not all(isinstance(v, str) and v for v in (nome, email, senha)):
        raise ValidationError("Nome, email e senha são obrigatórios")
    if not _EMAIL_RE.match(email):
        raise ValidationError("Email inválido")
    return {"nome": nome, "email": email, "senha": senha}


def validar_login(dados) -> tuple[str, str]:
    dados = dados if isinstance(dados, dict) else {}
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not (isinstance(email, str) and email and isinstance(senha, str) and senha):
        raise ValidationError("Email e senha são obrigatórios")
    return email, senha


def validar_pedido(dados) -> tuple[int, list[dict]]:
    dados = exigir_corpo(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens") or []

    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not _is_positive_int(usuario_id):
        raise ValidationError("Usuario ID inválido")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens inválidos")

    normalizados = []
    for item in itens:
        if not (
            isinstance(item, dict)
            and _is_positive_int(item.get("produto_id"))
            and _is_positive_int(item.get("quantidade"))
        ):
            raise ValidationError("Item inválido: produto_id e quantidade devem ser inteiros positivos")
        normalizados.append({"produto_id": item["produto_id"], "quantidade": item["quantidade"]})
    return usuario_id, normalizados


def validar_status_pedido(dados) -> str:
    status = dados.get("status", "") if isinstance(dados, dict) else ""
    if status not in STATUS_PEDIDO_VALIDOS:
        raise ValidationError("Status inválido")
    return status
