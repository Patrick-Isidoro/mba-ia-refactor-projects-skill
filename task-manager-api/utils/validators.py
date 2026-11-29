"""Validação e normalização de payloads; fonte única para criação e atualização."""
from datetime import datetime

from utils.constants import (
    COLOR_PATTERN,
    DEFAULT_COLOR,
    DEFAULT_PRIORITY,
    DEFAULT_ROLE,
    DEFAULT_TASK_STATUS,
    DUE_DATE_FORMAT,
    EMAIL_PATTERN,
    PASSWORD_MIN_LENGTH,
    PRIORITY_MAX,
    PRIORITY_MIN,
    TASK_STATUSES,
    TITLE_MAX_LENGTH,
    TITLE_MIN_LENGTH,
    USER_ROLES,
)
from utils.errors import ValidationError

CREATE_DATE_ERROR = 'Formato de data inválido. Use YYYY-MM-DD'
UPDATE_DATE_ERROR = 'Formato de data inválido'


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def require_payload(data):
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data


# --- tasks ---------------------------------------------------------------

def _check_title(title):
    if not isinstance(title, str):
        raise ValidationError('Título inválido')
    if len(title) < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def _check_status(status):
    if status not in TASK_STATUSES:
        raise ValidationError('Status inválido')
    return status


def _check_priority(priority):
    if not is_int(priority) or not PRIORITY_MIN <= priority <= PRIORITY_MAX:
        raise ValidationError(f'Prioridade deve ser entre {PRIORITY_MIN} e {PRIORITY_MAX}')
    return priority


def _parse_due_date(value, error_message):
    if not value:
        return None
    try:
        return datetime.strptime(value, DUE_DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(error_message) from None


def _normalize_tags(tags):
    if isinstance(tags, list):
        if not all(isinstance(tag, str) for tag in tags):
            raise ValidationError('Tags inválidas')
        return ','.join(tags)
    if tags is None or isinstance(tags, str):
        return tags
    raise ValidationError('Tags inválidas')


def validate_task_create(data):
    data = require_payload(data)
    title = data.get('title')
    if not title:
        raise ValidationError('Título é obrigatório')
    return {
        'title': _check_title(title),
        'description': data.get('description', ''),
        'status': _check_status(data.get('status', DEFAULT_TASK_STATUS)),
        'priority': _check_priority(data.get('priority', DEFAULT_PRIORITY)),
        'user_id': data.get('user_id'),
        'category_id': data.get('category_id'),
        'due_date': _parse_due_date(data.get('due_date'), CREATE_DATE_ERROR),
        'tags': _normalize_tags(data.get('tags')) if data.get('tags') else None,
    }


def validate_task_update(data):
    data = require_payload(data)
    fields = {}
    if 'title' in data:
        fields['title'] = _check_title(data['title'])
    if 'description' in data:
        fields['description'] = data['description']
    if 'status' in data:
        fields['status'] = _check_status(data['status'])
    if 'priority' in data:
        fields['priority'] = _check_priority(data['priority'])
    if 'user_id' in data:
        fields['user_id'] = data['user_id']
    if 'category_id' in data:
        fields['category_id'] = data['category_id']
    if 'due_date' in data:
        fields['due_date'] = _parse_due_date(data['due_date'], UPDATE_DATE_ERROR)
    if 'tags' in data:
        fields['tags'] = _normalize_tags(data['tags'])
    return fields


def validate_task_search(args):
    filters = {'query': args.get('q', ''), 'status': args.get('status', '')}
    for name in ('priority', 'user_id'):
        raw = args.get(name, '')
        try:
            filters[name] = int(raw) if raw else None
        except ValueError:
            raise ValidationError(f'Parâmetro {name} inválido') from None
    return filters


# --- users -----------------------------------------------------------------

def _check_email(email):
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email):
        raise ValidationError('Email inválido')
    return email


def _check_name(name):
    if not name or not isinstance(name, str):
        raise ValidationError('Nome é obrigatório')
    return name


def check_role(role):
    if role not in USER_ROLES:
        raise ValidationError('Role inválido')
    return role


def validate_user_create(data):
    data = require_payload(data)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    _check_name(name)
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    _check_email(email)
    if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
        raise ValidationError(f'Senha deve ter no mínimo {PASSWORD_MIN_LENGTH} caracteres')
    return {'name': name, 'email': email, 'password': password, 'role': data.get('role', DEFAULT_ROLE)}


def validate_user_update(data):
    data = require_payload(data)
    fields = {}
    if 'name' in data:
        fields['name'] = _check_name(data['name'])
    if 'email' in data:
        fields['email'] = _check_email(data['email'])
    if 'password' in data:
        password = data['password']
        if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
            raise ValidationError('Senha muito curta')
        fields['password'] = password
    if 'role' in data:
        fields['role'] = check_role(data['role'])
    if 'active' in data:
        if not isinstance(data['active'], bool):
            raise ValidationError('Campo active inválido')
        fields['active'] = data['active']
    return fields


def validate_login(data):
    data = require_payload(data)
    email, password = data.get('email'), data.get('password')
    if not email or not password or not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError('Email e senha são obrigatórios')
    return email, password


# --- categories --------------------------------------------------------------

def _check_color(color):
    if not isinstance(color, str) or not COLOR_PATTERN.match(color):
        raise ValidationError('Cor inválida')
    return color


def validate_category_create(data):
    data = require_payload(data)
    return {
        'name': _check_name(data.get('name')),
        'description': data.get('description', ''),
        'color': _check_color(data.get('color', DEFAULT_COLOR)),
    }


def validate_category_update(data):
    # Contrato original aceita corpo {} (nada muda); só corpo ausente/não-objeto é inválido
    if not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    fields = {}
    if 'name' in data:
        fields['name'] = _check_name(data['name'])
    if 'description' in data:
        fields['description'] = data['description']
    if 'color' in data:
        fields['color'] = _check_color(data['color'])
    return fields
