from __future__ import annotations

import logging

from database import commit, db
from models import report
from models.category import Category
from models.task import Task
from models.user import User
from services.notification_service import NotificationService
from utils.errors import ForbiddenError, NotFoundError
from utils.time import utcnow
from utils.validators import parse_int_param, validate_task_payload

logger = logging.getLogger(__name__)

TASK_NOT_FOUND = 'Task não encontrada'


class TaskController:
    def __init__(self, notifier: NotificationService):
        self._notifier = notifier

    # ---- leitura -----------------------------------------------------------
    def list_tasks(self) -> list[dict]:
        return [task.to_list_item() for task in Task.list_with_relations()]

    def get_task(self, task_id: int) -> dict:
        return self._get_or_404(task_id).to_dict_with_overdue()

    def search(self, args) -> list[dict]:
        tasks = Task.search(
            text=args.get('q', ''),
            status=args.get('status', ''),
            priority=parse_int_param(args.get('priority', ''), 'priority'),
            user_id=parse_int_param(args.get('user_id', ''), 'user_id'),
        )
        return [task.to_dict() for task in tasks]

    def stats(self) -> dict:
        return report.task_stats()

    # ---- escrita -----------------------------------------------------------
    def create_task(self, actor: User, data) -> dict:
        fields = validate_task_payload(data, partial=False)
        self._ensure_can_assign(actor, fields['user_id'])
        assignee = self._resolve_references(fields)

        task = Task()
        task.apply(fields)
        db.session.add(task)
        commit()
        logger.info('Task criada: %s', task.id)
        if assignee is not None:
            self._notifier.notify_task_assigned(assignee, task)
        return task.to_dict()

    def update_task(self, actor: User, task_id: int, data) -> dict:
        task = self._get_or_404(task_id)
        self._ensure_can_edit(actor, task)
        fields = validate_task_payload(data, partial=True)
        if 'user_id' in fields:
            self._ensure_can_assign(actor, fields['user_id'])
        assignee = self._resolve_references(fields)

        reassigned = 'user_id' in fields and fields['user_id'] != task.user_id
        task.apply(fields)
        task.updated_at = utcnow()
        commit()
        logger.info('Task atualizada: %s', task.id)
        if reassigned and assignee is not None:
            self._notifier.notify_task_assigned(assignee, task)
        return task.to_dict()

    def delete_task(self, task_id: int) -> dict:
        task = self._get_or_404(task_id)
        db.session.delete(task)
        commit()
        logger.info('Task deletada: %s', task_id)
        return {'message': 'Task deletada com sucesso'}

    # ---- auxiliares --------------------------------------------------------
    @staticmethod
    def _get_or_404(task_id: int) -> Task:
        task = Task.get(task_id)
        if task is None:
            raise NotFoundError(TASK_NOT_FOUND)
        return task

    @staticmethod
    def _resolve_references(fields: dict) -> User | None:
        assignee = None
        if fields.get('user_id'):
            assignee = User.get(fields['user_id'])
            if assignee is None:
                raise NotFoundError('Usuário não encontrado')
        if fields.get('category_id') and Category.get(fields['category_id']) is None:
            raise NotFoundError('Categoria não encontrada')
        return assignee

    @staticmethod
    def _ensure_can_assign(actor: User, user_id: int | None) -> None:
        if user_id is not None and user_id != actor.id and not actor.can_manage_tasks_of_others():
            raise ForbiddenError('Apenas admin ou manager atribuem tasks a outros usuários')

    @staticmethod
    def _ensure_can_edit(actor: User, task: Task) -> None:
        if task.user_id != actor.id and not actor.can_manage_tasks_of_others():
            raise ForbiddenError('Apenas o responsável pela task, admin ou manager podem alterá-la')
