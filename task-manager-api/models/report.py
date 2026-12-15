"""Regras de domínio dos relatórios: agregações feitas no banco (GROUP BY), sem N+1."""
from __future__ import annotations

from datetime import timedelta

from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import (
    PRIORITY_LABELS,
    RECENT_ACTIVITY_DAYS,
    STATUS_CANCELLED,
    STATUS_DONE,
    STATUS_IN_PROGRESS,
    STATUS_PENDING,
    TASK_STATUSES,
)
from utils.time import utcnow


def completion_rate(done: int, total: int) -> float:
    return round((done / total) * 100, 2) if total > 0 else 0


def status_breakdown(*conditions) -> dict[str, int]:
    counts = Task.count_by_status(*conditions)
    return {status: counts.get(status, 0) for status in TASK_STATUSES}


def task_stats() -> dict:
    now = utcnow()
    by_status = status_breakdown()
    total = Task.count()
    return {
        'total': total,
        **by_status,
        'overdue': Task.count(Task.overdue_clause(now)),
        'completion_rate': completion_rate(by_status[STATUS_DONE], total),
    }


def summary_report() -> dict:
    now = utcnow()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    by_priority = Task.count_by_priority()
    overdue_tasks = Task.list_overdue(now)

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': Task.count(),
            'total_users': User.count(),
            'total_categories': Category.count(),
        },
        'tasks_by_status': status_breakdown(),
        'tasks_by_priority': {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [task.to_overdue_dict(now) for task in overdue_tasks],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count(Task.created_at >= since),
            'tasks_completed_last_7_days': Task.count(Task.done_clause(), Task.updated_at >= since),
        },
        'user_productivity': [
            {
                'user_id': user_id,
                'user_name': user_name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': completion_rate(completed, total),
            }
            for user_id, user_name, total, completed in Task.productivity_by_user()
        ],
    }


def user_report(user: User) -> dict:
    owned = Task.user_id == user.id
    by_status = status_breakdown(owned)
    total = Task.count(owned)
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            'done': by_status[STATUS_DONE],
            'pending': by_status[STATUS_PENDING],
            'in_progress': by_status[STATUS_IN_PROGRESS],
            'cancelled': by_status[STATUS_CANCELLED],
            'overdue': Task.count(owned, Task.overdue_clause(utcnow())),
            'high_priority': Task.count(owned, Task.high_priority_clause()),
            'completion_rate': completion_rate(by_status[STATUS_DONE], total),
        },
    }
