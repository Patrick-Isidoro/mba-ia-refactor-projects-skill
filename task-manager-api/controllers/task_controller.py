import logging

from database import db
from models.category import Category
from models.task import Task, completion_rate
from models.user import User
from utils.constants import TASK_STATUSES
from utils.errors import NotFoundError
from utils.time import utcnow
from utils.validators import parse_optional_int_arg, validate_task_create, validate_task_update

logger = logging.getLogger(__name__)


def _get_task(task_id: int) -> Task:
    task = db.session.get(Task, task_id)
    if task is None:
        raise NotFoundError('Task não encontrada')
    return task


def _ensure_references(fields: dict) -> None:
    if fields.get('user_id') and db.session.get(User, fields['user_id']) is None:
        raise NotFoundError('Usuário não encontrado')
    if fields.get('category_id') and db.session.get(Category, fields['category_id']) is None:
        raise NotFoundError('Categoria não encontrada')


def list_tasks() -> list[dict]:
    now = utcnow()
    result = []
    for task in Task.list_with_relations():
        data = task.to_dict()
        data['overdue'] = task.is_overdue(now)
        data['user_name'] = task.user.name if task.user else None
        data['category_name'] = task.category.name if task.category else None
        result.append(data)
    return result


def get_task(task_id: int) -> dict:
    task = _get_task(task_id)
    return {**task.to_dict(), 'overdue': task.is_overdue()}


def create_task(data) -> dict:
    fields = validate_task_create(data)
    _ensure_references(fields)
    task = Task()
    task.apply(fields)
    db.session.add(task)
    db.session.commit()
    logger.info('Task criada: %s', task.id)
    return task.to_dict()


def update_task(task_id: int, data) -> dict:
    task = _get_task(task_id)
    fields = validate_task_update(data)
    _ensure_references(fields)
    task.apply(fields)
    task.updated_at = utcnow()
    db.session.commit()
    logger.info('Task atualizada: %s', task.id)
    return task.to_dict()


def delete_task(task_id: int) -> dict:
    task = _get_task(task_id)
    db.session.delete(task)
    db.session.commit()
    logger.info('Task deletada: %s', task_id)
    return {'message': 'Task deletada com sucesso'}


def search_tasks(args) -> list[dict]:
    tasks = Task.search(
        text=args.get('q', ''),
        status=args.get('status', ''),
        priority=parse_optional_int_arg(args.get('priority', ''), 'Prioridade inválida'),
        user_id=parse_optional_int_arg(args.get('user_id', ''), 'user_id inválido'),
    )
    return [task.to_dict() for task in tasks]


def task_stats() -> dict:
    by_status = Task.count_by(Task.status)
    total = sum(by_status.values())
    stats = {'total': total}
    stats.update({status: by_status.get(status, 0) for status in TASK_STATUSES})
    stats['overdue'] = Task.count(Task.overdue_filter(utcnow()))
    stats['completion_rate'] = completion_rate(stats['done'], total)
    return stats
