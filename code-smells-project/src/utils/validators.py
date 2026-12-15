"""Validação de formato da entrada (T-12). Mensagens preservadas do contrato original."""
import re

from src.utils.constants import (
    CATEGORIA_PADRAO,
    CATEGORIAS_VALIDAS,
    NOME_PRODUTO_MAX,
    NOME_PRODUTO_MIN,
    STATUS_VALIDOS,
)
from src.utils.errors import ValidationError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_int(valor) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def _is_number(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def exigir_objeto(dados) -> dict:
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    return dados


def validar_produto(dados) -> dict:
    dados = exigir_objeto(dados)
    for campo, mensagem in (
        ("nome", "Nome é obrigatório"),
        ("preco", "Preço é obrigatório"),
        ("estoque", "Estoque é obrigatório"),
    ):
        if campo not in dados:
            raise ValidationError(mensagem)

    nome = dados["nome"]
    descricao = dados.get("descricao", "") or ""
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not isinstance(nome, str):
        raise ValidationError("Nome deve ser texto")
    if not isinstance(descricao, str):
        raise ValidationError("Descrição deve ser texto")
    if not _is_number(preco):
        raise ValidationError("Preço deve ser numérico")
    if not _is_int(estoque):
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

    return {
        "nome": nome,
        "descricao": descricao,
        "preco": preco,
        "estoque": estoque,
        "categoria": categoria,
    }


def validar_filtros_busca(args) -> dict:
    filtros = {
        "termo": args.get("q", ""),
        "categoria": args.get("categoria") or None,
        "preco_min": None,
        "preco_max": None,
    }
    for chave in ("preco_min", "preco_max"):
        bruto = args.get(chave)
        if bruto:
            try:
                filtros[chave] = float(bruto)
            except ValueError:
                raise ValidationError(f"{chave} deve ser numérico") from None
    return filtros


def validar_novo_usuario(dados) -> dict:
    dados = exigir_objeto(dados)
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not all(isinstance(v, str) for v in (nome, email, senha)) or not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    email = email.strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValidationError("Email inválido")
    return {"nome": nome, "email": email, "senha": senha}


def validar_login(dados) -> dict:
    dados = dados if isinstance(dados, dict) else {}
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not isinstance(email, str) or not isinstance(senha, str) or not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")
    return {"email": email.strip().lower(), "senha": senha}


def validar_pedido(dados) -> dict:
    dados = exigir_objeto(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])

    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not _is_int(usuario_id) or usuario_id < 1:
        raise ValidationError("Usuario ID inválido")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens deve ser uma lista")

    normalizados = []
    for item in itens:
        if (
            not isinstance(item, dict)
            or not _is_int(item.get("produto_id"))
            or not _is_int(item.get("quantidade"))
            or item["produto_id"] < 1
            or item["quantidade"] < 1
        ):
            raise ValidationError("Cada item precisa de produto_id e quantidade inteiros maiores que zero")
        normalizados.append({"produto_id": item["produto_id"], "quantidade": item["quantidade"]})

    return {"usuario_id": usuario_id, "itens": normalizados}


def validar_status(dados) -> str:
    dados = dados if isinstance(dados, dict) else {}
    novo_status = dados.get("status", "")
    if novo_status not in STATUS_VALIDOS:
        raise ValidationError("Status inválido")
    return novo_status
