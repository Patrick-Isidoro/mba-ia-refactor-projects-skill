from database import db
from utils.constants import DEFAULT_COLOR
from utils.time import utcnow


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    # tasks sobrevivem à exclusão da categoria: o ORM grava category_id = NULL
    tasks = db.relationship('Task', back_populates='category')

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }

    @classmethod
    def list_with_task_counts(cls) -> list[tuple['Category', int]]:
        from models.task import Task
        task_count = db.func.count(Task.id)
        query = (
            db.select(cls, task_count)
            .outerjoin(Task, Task.category_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        )
        return [(category, count) for category, count in db.session.execute(query).all()]
