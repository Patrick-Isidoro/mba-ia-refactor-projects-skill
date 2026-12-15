"""Validação de formato da entrada HTTP, compartilhada entre criação e atualização."""
from __future__ import annotations

import re
from datetime import datetime

from utils.constants import (
    COLOR_PATTERN,
    DATE_FORMAT,
    DEFAULT_PRIORITY,
    DEFAULT_TASK_STATUS,
    EMAIL_PATTERN,
    MIN_PASSWORD_LENGTH,
    PRIORITY_MAX,
    PRIORITY_MIN,
    ROLES,
    TAG_SEPARATOR,
    TASK_STATUSES,
    TITLE_MAX_LENGTH,
    TITLE_MIN_LENGTH,
)
from utils.errors import ValidationError

INVALID_DATA_MESSAGE = 'Dados inválidos'


def require_payload(data) -> dict:
    if not data or not isinstance(data, dict):
        raise ValidationError(INVALID_DATA_MESSAGE)
    return data


def validate_title(value) -> str:
    if not value:
        raise ValidationError('Título é obrigatório')
    if not isinstance(value, str):
        raise ValidationError('Título inválido')
    if len(value) < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if len(value) > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')
    return value


def validate_status(value) -> str:
    if value not in TASK_STATUSES:
        raise ValidationError('Status inválido')
    return value


def validate_priority(value) -> int:
    is_int = isinstance(value, int) and not isinstance(value, bool)
    if not is_int or not PRIORITY_MIN <= value <= PRIORITY_MAX:
        raise ValidationError(f'Prioridade deve ser entre {PRIORITY_MIN} e {PRIORITY_MAX}')
    return value


def parse_due_date(value, error_message: str) -> datetime | None:
    if not value:
        return None
    if not isinstance(value, str):
        raise ValidationError(error_message)
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValidationError(error_message) from None


def normalize_tags(value) -> str | None:
    if value is None or value == '':
        return None
    if isinstance(value, list) and all(isinstance(tag, str) for tag in value):
        return TAG_SEPARATOR.join(value)
    if isinstance(value, str):
        return value
    raise ValidationError('Tags inválidas')


def validate_optional_id(value, field: str) -> int | None:
    if value is None or value == '' or value == 0:
        return None
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValidationError(f'{field} inválido')
    return value


def validate_task_payload(data, partial: bool) -> dict:
    """Normaliza o payload de task. Em `partial` (PUT) só valida os campos presentes."""
    data = require_payload(data)
    fields: dict = {}

    if not partial or 'title' in data:
        fields['title'] = validate_title(data.get('title'))
    if not partial:
        fields['description'] = data.get('description', '')
        fields['status'] = validate_status(data.get('status', DEFAULT_TASK_STATUS))
        fields['priority'] = validate_priority(data.get('priority', DEFAULT_PRIORITY))
    else:
        if 'description' in data:
            fields['description'] = data['description']
        if 'status' in data:
            fields['status'] = validate_status(data['status'])
        if 'priority' in data:
            fields['priority'] = validate_priority(data['priority'])

    for key in ('user_id', 'category_id'):
        if not partial or key in data:
            fields[key] = validate_optional_id(data.get(key), key)

    date_message = 'Formato de data inválido' if partial else 'Formato de data inválido. Use YYYY-MM-DD'
    if not partial or 'due_date' in data:
        fields['due_date'] = parse_due_date(data.get('due_date'), date_message)
    if not partial or 'tags' in data:
        fields['tags'] = normalize_tags(data.get('tags'))
    return fields


def validate_name(value) -> str:
    if not value or not isinstance(value, str) or not value.strip():
        raise ValidationError('Nome é obrigatório')
    return value


def validate_email(value) -> str:
    if not isinstance(value, str) or not re.match(EMAIL_PATTERN, value):
        raise ValidationError('Email inválido')
    return value


def validate_password(value, message: str) -> str:
    if not isinstance(value, str) or len(value) < MIN_PASSWORD_LENGTH:
        raise ValidationError(message)
    return value


def validate_role(value) -> str:
    if value not in ROLES:
        raise ValidationError('Role inválido')
    return value


def validate_active(value) -> bool:
    if not isinstance(value, bool):
        raise ValidationError('Campo active deve ser booleano')
    return value


def validate_color(value) -> str:
    if not isinstance(value, str) or not re.match(COLOR_PATTERN, value):
        raise ValidationError('Cor inválida. Use o formato #RRGGBB')
    return value


def parse_int_param(value: str, field: str) -> int | None:
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError(f'Parâmetro {field} inválido') from None
