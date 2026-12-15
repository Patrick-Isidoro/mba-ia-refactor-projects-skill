from __future__ import annotations

from sqlalchemy import func, select

from database import db
from utils.constants import DEFAULT_CATEGORY_COLOR
from utils.time import utcnow


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_CATEGORY_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    # Ao apagar a categoria, as tasks ficam sem categoria (category_id = NULL), nunca órfãs.
    tasks = db.relationship('Task', back_populates='category', passive_deletes=True)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }

    def apply(self, fields: dict) -> None:
        for name, value in fields.items():
            setattr(self, name, value)

    def delete(self) -> None:
        """Desassocia as tasks e remove a categoria na mesma unidade de trabalho."""
        from models.task import Task

        Task.detach_category(self.id)
        db.session.delete(self)

    @classmethod
    def get(cls, category_id: int) -> Category | None:
        return db.session.get(cls, category_id)

    @classmethod
    def list_all(cls) -> list[Category]:
        return list(db.session.scalars(select(cls).order_by(cls.id)))

    @classmethod
    def count(cls) -> int:
        return db.session.scalar(select(func.count(cls.id))) or 0
