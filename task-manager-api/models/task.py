from datetime import datetime

from sqlalchemy.orm import joinedload

from database import db
from utils.constants import CLOSED_STATUSES, DEFAULT_PRIORITY, DEFAULT_STATUS, DONE_STATUS
from utils.time import utcnow


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', back_populates='tasks')
    category = db.relationship('Category', back_populates='tasks')

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }

    def is_overdue(self, now: datetime | None = None) -> bool:
        now = now or utcnow()
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

    def apply(self, fields: dict) -> None:
        for name, value in fields.items():
            setattr(self, name, value)

    # ---- consultas ---------------------------------------------------------

    @staticmethod
    def overdue_filter(now: datetime):
        return db.and_(
            Task.due_date.is_not(None),
            Task.due_date < now,
            Task.status.not_in(CLOSED_STATUSES),
        )

    @classmethod
    def list_with_relations(cls) -> list['Task']:
        query = db.select(cls).options(joinedload(cls.user), joinedload(cls.category)).order_by(cls.id)
        return list(db.session.scalars(query).unique())

    @classmethod
    def list_by_user(cls, user_id: int) -> list['Task']:
        return list(db.session.scalars(db.select(cls).filter_by(user_id=user_id).order_by(cls.id)))

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None) -> list['Task']:
        query = db.select(cls)
        if text:
            pattern = f'%{text}%'
            query = query.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return list(db.session.scalars(query.order_by(cls.id)))

    @classmethod
    def count(cls, *conditions) -> int:
        return db.session.scalar(db.select(db.func.count(cls.id)).where(*conditions))

    @classmethod
    def count_by(cls, column) -> dict:
        rows = db.session.execute(db.select(column, db.func.count(cls.id)).group_by(column)).all()
        return {key: total for key, total in rows}

    @classmethod
    def overdue(cls, now: datetime) -> list['Task']:
        return list(db.session.scalars(db.select(cls).where(cls.overdue_filter(now)).order_by(cls.id)))

    @classmethod
    def completion_by_user(cls) -> dict:
        """{user_id: (total, concluídas)} numa única query."""
        done = db.func.sum(db.case((cls.status == DONE_STATUS, 1), else_=0))
        rows = db.session.execute(
            db.select(cls.user_id, db.func.count(cls.id), done).where(cls.user_id.is_not(None)).group_by(cls.user_id)
        ).all()
        return {user_id: (total, int(completed or 0)) for user_id, total, completed in rows}


def completion_rate(done: int, total: int) -> float:
    return round((done / total) * 100, 2) if total > 0 else 0
