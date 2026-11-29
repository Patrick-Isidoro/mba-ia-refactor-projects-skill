from datetime import timedelta

from controllers.common import get_or_404
from models.category import Category
from models.task import Task, completion_rate
from models.user import User
from utils.constants import PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, TASK_STATUSES
from utils.time import utcnow


class ReportController:
    def summary(self):
        now = utcnow()
        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        by_status = Task.count_grouped_by(Task.status)
        by_priority = Task.count_grouped_by(Task.priority)
        overdue_tasks = Task.list_overdue(now)
        users = User.list_all()

        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': Task.count(),
                'total_users': len(users),
                'total_categories': Category.count(),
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
                'tasks_completed_last_7_days': Task.count(Task.status == 'done', Task.updated_at >= since),
            },
            'user_productivity': self._user_productivity(users),
        }

    def user_report(self, user_id):
        user = get_or_404(User, user_id, 'Usuário não encontrado')
        by_status = Task.count_grouped_by(Task.status, Task.user_id == user_id)
        total = sum(by_status.values())
        done = by_status.get('done', 0)
        statistics = {status: by_status.get(status, 0) for status in TASK_STATUSES}
        statistics.update({
            'total_tasks': total,
            'overdue': Task.count_overdue(utcnow(), user_id=user_id),
            'high_priority': Task.count_high_priority(user_id),
            'completion_rate': completion_rate(done, total),
        })
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': statistics,
        }

    @staticmethod
    def _user_productivity(users):
        totals = Task.count_grouped_by(Task.user_id)
        completed = Task.count_grouped_by(Task.user_id, Task.status == 'done')
        productivity = []
        for user in users:
            total = totals.get(user.id, 0)
            done = completed.get(user.id, 0)
            productivity.append({
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': done,
                'completion_rate': completion_rate(done, total),
            })
        return productivity
