import re
from datetime import datetime

from utils.constants import (
    COLOR_PATTERN, DATE_FORMAT, DEFAULT_PRIORITY, DEFAULT_ROLE, DEFAULT_STATUS, EMAIL_PATTERN,
    MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH, ROLES,
    TASK_STATUSES,
)
from utils.errors import ValidationError


def require_payload(data) -> dict:
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _optional_id(value, message: str):
    if value in (None, ''):
        return None
    if not _is_int(value):
        raise ValidationError(message)
    return value


# ---- tasks -------------------------------------------------------------------

def _title(value) -> str:
    if not value or not isinstance(value, str) or not value.strip():
        raise ValidationError('Título é obrigatório')
    title = value.strip()
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def _status(value) -> str:
    if value not in TASK_STATUSES:
        raise ValidationError('Status inválido')
    return value


def _priority(value) -> int:
    if not _is_int(value) or not MIN_PRIORITY <= value <= MAX_PRIORITY:
        raise ValidationError('Prioridade deve ser entre 1 e 5')
    return value


def _due_date(value):
    if not value:
        return None
    if not isinstance(value, str):
        raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')


def _tags(value):
    if value is None or value == '':
        return None
    if isinstance(value, list):
        return ','.join(str(tag) for tag in value)
    if isinstance(value, str):
        return value
    raise ValidationError('Tags inválidas')


_TASK_FIELDS = {
    'title': _title,
    'description': lambda value: value,
    'status': _status,
    'priority': _priority,
    'user_id': lambda value: _optional_id(value, 'user_id inválido'),
    'category_id': lambda value: _optional_id(value, 'category_id inválido'),
    'due_date': _due_date,
    'tags': _tags,
}


def validate_task_create(data) -> dict:
    data = require_payload(data)
    payload = {
        'title': data.get('title'),
        'description': data.get('description', ''),
        'status': data.get('status', DEFAULT_STATUS),
        'priority': data.get('priority', DEFAULT_PRIORITY),
        'user_id': data.get('user_id'),
        'category_id': data.get('category_id'),
        'due_date': data.get('due_date'),
        'tags': data.get('tags'),
    }
    return {name: _TASK_FIELDS[name](value) for name, value in payload.items()}


def validate_task_update(data) -> dict:
    data = require_payload(data)
    return {name: check(data[name]) for name, check in _TASK_FIELDS.items() if name in data}


def parse_optional_int_arg(value: str, message: str):
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError(message)


# ---- users -------------------------------------------------------------------

def _email(value) -> str:
    if not isinstance(value, str) or not re.match(EMAIL_PATTERN, value):
        raise ValidationError('Email inválido')
    return value


def _role(value) -> str:
    if value not in ROLES:
        raise ValidationError('Role inválido')
    return value


def validate_user_create(data) -> dict:
    data = require_payload(data)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    _email(email)
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError('Senha deve ter no mínimo 4 caracteres')
    return {'name': name, 'email': email, 'password': password, 'role': _role(data.get('role', DEFAULT_ROLE))}


def validate_user_update(data) -> dict:
    data = require_payload(data)
    result = {}
    if 'name' in data:
        if not data['name'] or not isinstance(data['name'], str):
            raise ValidationError('Nome é obrigatório')
        result['name'] = data['name']
    if 'email' in data:
        result['email'] = _email(data['email'])
    if 'password' in data:
        if not isinstance(data['password'], str) or len(data['password']) < MIN_PASSWORD_LENGTH:
            raise ValidationError('Senha muito curta')
        result['password'] = data['password']
    if 'role' in data:
        result['role'] = _role(data['role'])
    if 'active' in data:
        if not isinstance(data['active'], bool):
            raise ValidationError('Active deve ser booleano')
        result['active'] = data['active']
    return result


def validate_login(data) -> tuple[str, str]:
    data = require_payload(data)
    email, password = data.get('email'), data.get('password')
    if not email or not password or not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError('Email e senha são obrigatórios')
    return email, password


# ---- categories --------------------------------------------------------------

def _color(value) -> str:
    if not isinstance(value, str) or not re.match(COLOR_PATTERN, value):
        raise ValidationError('Cor inválida. Use o formato #RRGGBB')
    return value


def validate_category_create(data, default_color: str) -> dict:
    data = require_payload(data)
    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    return {
        'name': data['name'],
        'description': data.get('description', ''),
        'color': _color(data.get('color', default_color)),
    }


def validate_category_update(data) -> dict:
    data = require_payload(data)
    result = {}
    if 'name' in data:
        if not data['name']:
            raise ValidationError('Nome é obrigatório')
        result['name'] = data['name']
    if 'description' in data:
        result['description'] = data['description']
    if 'color' in data:
        result['color'] = _color(data['color'])
    return result
