from __future__ import annotations

from models import report
from models.user import User
from utils.errors import NotFoundError


class ReportController:
    def summary(self) -> dict:
        return report.summary_report()

    def user_report(self, user_id: int) -> dict:
        user = User.get(user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')
        return report.user_report(user)
