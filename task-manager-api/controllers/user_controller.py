import logging

from database import db
from models.task import Task
from models.user import User
from utils.constants import DEFAULT_ROLE
from utils.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from utils.time import utcnow
from utils.validators import validate_user_create, validate_user_update

logger = logging.getLogger(__name__)

PRIVILEGED_FIELDS = ('role', 'active')


def _get_user(user_id: int) -> User:
    user = db.session.get(User, user_id)
    if user is None:
        raise NotFoundError('Usuário não encontrado')
    return user


def _require_admin(actor, message: str) -> None:
    if actor is None:
        raise UnauthorizedError(message)
    if not actor.is_admin():
        raise ForbiddenError('Apenas admin altera role/active')


def _ensure_email_available(email: str, owner_id: int | None = None) -> None:
    existing = User.find_by_email(email)
    if existing and existing.id != owner_id:
        raise ConflictError('Email já cadastrado')


def list_users() -> list[dict]:
    return [{**user.to_dict(), 'task_count': count} for user, count in User.list_with_task_counts()]


def get_user(user_id: int) -> dict:
    user = _get_user(user_id)
    return {**user.to_dict(), 'tasks': [task.to_dict() for task in Task.list_by_user(user_id)]}


def create_user(data, actor) -> dict:
    fields = validate_user_create(data)
    _ensure_email_available(fields['email'])
    if fields['role'] != DEFAULT_ROLE:
        _require_admin(actor, 'Autenticação necessária para definir role')
    user = User(name=fields['name'], email=fields['email'], role=fields['role'])
    user.set_password(fields['password'])
    db.session.add(user)
    db.session.commit()
    logger.info('Usuário criado: %s', user.id)
    return user.to_dict()


def update_user(user_id: int, data, actor) -> dict:
    user = _get_user(user_id)
    fields = validate_user_update(data)
    if any(name in fields and fields[name] != getattr(user, name) for name in PRIVILEGED_FIELDS):
        _require_admin(actor, 'Autenticação necessária para alterar role/active')
    if 'email' in fields:
        _ensure_email_available(fields['email'], owner_id=user_id)
    password = fields.pop('password', None)
    if password is not None:
        user.set_password(password)
    for name, value in fields.items():
        setattr(user, name, value)
    db.session.commit()
    return user.to_dict()


def delete_user(user_id: int) -> dict:
    user = _get_user(user_id)
    db.session.delete(user)  # tasks removidas pelo cascade do relacionamento, na mesma transação
    db.session.commit()
    logger.info('Usuário deletado: %s', user_id)
    return {'message': 'Usuário deletado com sucesso'}


def list_user_tasks(user_id: int) -> list[dict]:
    _get_user(user_id)
    now = utcnow()
    return [
        {
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'status': task.status,
            'priority': task.priority,
            'created_at': str(task.created_at),
            'due_date': str(task.due_date) if task.due_date else None,
            'overdue': task.is_overdue(now),
        }
        for task in Task.list_by_user(user_id)
    ]
