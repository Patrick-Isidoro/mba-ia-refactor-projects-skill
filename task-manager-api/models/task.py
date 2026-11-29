from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload

from database import db
from utils.constants import CLOSED_TASK_STATUSES, HIGH_PRIORITY_MAX
from utils.time import utcnow


def completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default='pending')
    priority = db.Column(db.Integer, default=3)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', back_populates='tasks')
    category = db.relationship('Category', back_populates='tasks')

    # --- regras de domínio -------------------------------------------------

    def is_overdue(self, now=None):
        now = now or utcnow()
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_TASK_STATUSES)

    def apply(self, fields):
        for name, value in fields.items():
            setattr(self, name, value)
        self.updated_at = utcnow()

    # --- serialização ------------------------------------------------------

    def to_dict(self):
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

    def to_summary_dict(self):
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

    # --- consultas ---------------------------------------------------------

    @classmethod
    def list_with_relations(cls):
        statement = select(cls).options(joinedload(cls.user), joinedload(cls.category)).order_by(cls.id)
        return db.session.scalars(statement).all()

    @classmethod
    def list_by_user(cls, user_id):
        return db.session.scalars(select(cls).where(cls.user_id == user_id).order_by(cls.id)).all()

    @classmethod
    def search(cls, query='', status='', priority=None, user_id=None):
        statement = select(cls).order_by(cls.id)
        if query:
            pattern = f'%{query}%'
            statement = statement.where(or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            statement = statement.where(cls.status == status)
        if priority is not None:
            statement = statement.where(cls.priority == priority)
        if user_id is not None:
            statement = statement.where(cls.user_id == user_id)
        return db.session.scalars(statement).all()

    @classmethod
    def _overdue_filter(cls, now):
        return (cls.due_date.is_not(None), cls.due_date < now, cls.status.not_in(CLOSED_TASK_STATUSES))

    @classmethod
    def list_overdue(cls, now):
        return db.session.scalars(select(cls).where(*cls._overdue_filter(now)).order_by(cls.id)).all()

    @classmethod
    def count(cls, *conditions):
        return db.session.scalar(select(func.count(cls.id)).where(*conditions))

    @classmethod
    def count_overdue(cls, now, user_id=None):
        conditions = list(cls._overdue_filter(now))
        if user_id is not None:
            conditions.append(cls.user_id == user_id)
        return cls.count(*conditions)

    @classmethod
    def count_high_priority(cls, user_id):
        return cls.count(cls.user_id == user_id, cls.priority <= HIGH_PRIORITY_MAX)

    @classmethod
    def count_grouped_by(cls, column, *conditions):
        statement = select(column, func.count(cls.id)).where(*conditions).group_by(column)
        return dict(db.session.execute(statement).all())

    @classmethod
    def unassign_category(cls, category_id):
        db.session.execute(db.update(cls).where(cls.category_id == category_id).values(category_id=None))
