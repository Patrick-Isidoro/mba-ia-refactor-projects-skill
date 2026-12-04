from datetime import timedelta

from database import db
from models.category import Category
from models.task import Task, completion_rate
from models.user import User
from utils.constants import (
    DONE_STATUS, HIGH_PRIORITY_THRESHOLD, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, TASK_STATUSES,
)
from utils.errors import NotFoundError
from utils.time import utcnow


def summary_report() -> dict:
    now = utcnow()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    by_status = Task.count_by(Task.status)
    by_priority = Task.count_by(Task.priority)
    overdue_tasks = Task.overdue(now)
    completion = Task.completion_by_user()

    user_productivity = []
    for user in db.session.scalars(db.select(User).order_by(User.id)):
        total, completed = completion.get(user.id, (0, 0))
        user_productivity.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': completion_rate(completed, total),
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': sum(by_status.values()),
            'total_users': db.session.scalar(db.select(db.func.count(User.id))),
            'total_categories': db.session.scalar(db.select(db.func.count(Category.id))),
        },
        'tasks_by_status': {status: by_status.get(status, 0) for status in TASK_STATUSES},
        'tasks_by_priority': {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [
                {
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (now - task.due_date).days,
                }
                for task in overdue_tasks
            ],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count(Task.created_at >= since),
            'tasks_completed_last_7_days': Task.count(Task.status == DONE_STATUS, Task.updated_at >= since),
        },
        'user_productivity': user_productivity,
    }


def user_report(user_id: int) -> dict:
    user = db.session.get(User, user_id)
    if user is None:
        raise NotFoundError('Usuário não encontrado')

    now = utcnow()
    tasks = Task.list_by_user(user_id)
    by_status = {status: sum(1 for task in tasks if task.status == status) for status in TASK_STATUSES}
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': len(tasks),
            **by_status,
            'overdue': sum(1 for task in tasks if task.is_overdue(now)),
            'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_THRESHOLD),
            'completion_rate': completion_rate(by_status[DONE_STATUS], len(tasks)),
        },
    }
