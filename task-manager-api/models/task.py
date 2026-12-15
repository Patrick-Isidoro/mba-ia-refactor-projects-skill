from __future__ import annotations

from datetime import datetime

from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.orm import joinedload

from database import db
from utils.constants import (
    CLOSED_TASK_STATUSES,
    DEFAULT_PRIORITY,
    DEFAULT_TASK_STATUS,
    HIGH_PRIORITY_MAX,
    STATUS_DONE,
    TAG_SEPARATOR,
)
from utils.time import utcnow


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_TASK_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', back_populates='tasks')
    category = db.relationship('Category', back_populates='tasks')

    # ---- regras de domínio -------------------------------------------------
    def is_overdue(self, now: datetime | None = None) -> bool:
        now = now or utcnow()
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_TASK_STATUSES)

    def apply(self, fields: dict) -> None:
        for name, value in fields.items():
            setattr(self, name, value)

    # ---- serialização ------------------------------------------------------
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
            'tags': self.tags.split(TAG_SEPARATOR) if self.tags else [],
        }

    def to_dict_with_overdue(self) -> dict:
        return {**self.to_dict(), 'overdue': self.is_overdue()}

    def to_list_item(self) -> dict:
        """Formato de GET /tasks: task + atraso + nomes do responsável e da categoria."""
        return {
            **self.to_dict_with_overdue(),
            'user_name': self.user.name if self.user else None,
            'category_name': self.category.name if self.category else None,
        }

    def to_user_task_dict(self) -> dict:
        """Formato reduzido de GET /users/<id>/tasks."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(),
        }

    def to_overdue_dict(self, now: datetime) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'due_date': str(self.due_date),
            'days_overdue': (now - self.due_date).days,
        }

    # ---- consultas ---------------------------------------------------------
    @staticmethod
    def overdue_clause(now: datetime):
        return and_(
            Task.due_date.isnot(None),
            Task.due_date < now,
            Task.status.notin_(CLOSED_TASK_STATUSES),
        )

    @classmethod
    def get(cls, task_id: int) -> Task | None:
        return db.session.get(cls, task_id)

    @classmethod
    def list_with_relations(cls) -> list[Task]:
        stmt = select(cls).options(joinedload(cls.user), joinedload(cls.category)).order_by(cls.id)
        return list(db.session.scalars(stmt).unique())

    @classmethod
    def list_by_user(cls, user_id: int) -> list[Task]:
        return list(db.session.scalars(select(cls).where(cls.user_id == user_id).order_by(cls.id)))

    @classmethod
    def search(cls, text: str = '', status: str = '', priority: int | None = None,
               user_id: int | None = None) -> list[Task]:
        stmt = select(cls)
        if text:
            pattern = f'%{text}%'  # valor vai como parâmetro ligado pelo ORM
            stmt = stmt.where(or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return list(db.session.scalars(stmt.order_by(cls.id)))

    @classmethod
    def count(cls, *conditions) -> int:
        stmt = select(func.count(cls.id))
        if conditions:
            stmt = stmt.where(*conditions)
        return db.session.scalar(stmt) or 0

    @classmethod
    def count_by_status(cls, *conditions) -> dict[str, int]:
        stmt = select(cls.status, func.count(cls.id))
        if conditions:
            stmt = stmt.where(*conditions)
        return dict(db.session.execute(stmt.group_by(cls.status)).all())

    @classmethod
    def productivity_by_user(cls) -> list[tuple[int, str, int, int]]:
        """(user_id, nome, total, concluídas) para todos os usuários, inclusive sem tasks."""
        from models.user import User

        done = func.coalesce(func.sum(case((cls.status == STATUS_DONE, 1), else_=0)), 0)
        stmt = (
            select(User.id, User.name, func.count(cls.id), done)
            .outerjoin(cls, cls.user_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
        )
        return [tuple(row) for row in db.session.execute(stmt).all()]

    @classmethod
    def count_by_priority(cls) -> dict[int, int]:
        stmt = select(cls.priority, func.count(cls.id)).group_by(cls.priority)
        return dict(db.session.execute(stmt).all())

    @classmethod
    def count_by_category(cls) -> dict[int, int]:
        stmt = select(cls.category_id, func.count(cls.id)).group_by(cls.category_id)
        return dict(db.session.execute(stmt).all())

    @classmethod
    def list_overdue(cls, now: datetime) -> list[Task]:
        return list(db.session.scalars(select(cls).where(cls.overdue_clause(now)).order_by(cls.id)))

    @classmethod
    def high_priority_clause(cls):
        return cls.priority <= HIGH_PRIORITY_MAX

    @classmethod
    def done_clause(cls):
        return cls.status == STATUS_DONE

    @classmethod
    def detach_category(cls, category_id: int) -> None:
        db.session.execute(update(cls).where(cls.category_id == category_id).values(category_id=None))
