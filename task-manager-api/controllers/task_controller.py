import logging

from controllers.common import get_or_404
from database import db
from models.category import Category
from models.task import Task, completion_rate
from models.user import User
from utils.constants import TASK_STATUSES
from utils.time import utcnow
from utils.validators import validate_task_create, validate_task_search, validate_task_update

logger = logging.getLogger(__name__)

TASK_NOT_FOUND = 'Task não encontrada'
USER_NOT_FOUND = 'Usuário não encontrado'
CATEGORY_NOT_FOUND = 'Categoria não encontrada'


class TaskController:
    def __init__(self, notifier):
        self._notifier = notifier

    def list_tasks(self):
        now = utcnow()
        result = []
        for task in Task.list_with_relations():
            data = task.to_dict()
            data['overdue'] = task.is_overdue(now)
            data['user_name'] = task.user.name if task.user else None
            data['category_name'] = task.category.name if task.category else None
            result.append(data)
        return result

    def get_task(self, task_id):
        task = get_or_404(Task, task_id, TASK_NOT_FOUND)
        data = task.to_dict()
        data['overdue'] = task.is_overdue()
        return data

    def create_task(self, payload):
        fields = validate_task_create(payload)
        assignee = self._resolve_references(fields)
        task = Task(**fields)
        db.session.add(task)
        db.session.commit()
        logger.info('Task criada: id=%s', task.id)
        if assignee:
            self._notifier.notify_task_assigned(assignee, task)
        return task.to_dict()

    def update_task(self, task_id, payload):
        task = get_or_404(Task, task_id, TASK_NOT_FOUND)
        fields = validate_task_update(payload)
        assignee = self._resolve_references(fields)
        previous_user_id = task.user_id
        task.apply(fields)
        db.session.commit()
        logger.info('Task atualizada: id=%s', task.id)
        if assignee and assignee.id != previous_user_id:
            self._notifier.notify_task_assigned(assignee, task)
        return task.to_dict()

    def delete_task(self, task_id):
        task = get_or_404(Task, task_id, TASK_NOT_FOUND)
        db.session.delete(task)
        db.session.commit()
        logger.info('Task deletada: id=%s', task_id)
        return {'message': 'Task deletada com sucesso'}

    def search_tasks(self, args):
        filters = validate_task_search(args)
        return [task.to_dict() for task in Task.search(**filters)]

    def stats(self):
        by_status = Task.count_grouped_by(Task.status)
        total = Task.count()
        done = by_status.get('done', 0)
        stats = {status: by_status.get(status, 0) for status in TASK_STATUSES}
        stats.update({
            'total': total,
            'overdue': Task.count_overdue(utcnow()),
            'completion_rate': completion_rate(done, total),
        })
        return stats

    @staticmethod
    def _resolve_references(fields):
        """Garante que user/categoria referenciados existem; devolve o usuário atribuído, se houver."""
        assignee = None
        if fields.get('user_id'):
            assignee = get_or_404(User, fields['user_id'], USER_NOT_FOUND)
        if fields.get('category_id'):
            get_or_404(Category, fields['category_id'], CATEGORY_NOT_FOUND)
        return assignee
