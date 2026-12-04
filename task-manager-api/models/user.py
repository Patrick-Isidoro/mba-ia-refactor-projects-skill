import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.constants import ADMIN_ROLE, DEFAULT_ROLE
from utils.time import utcnow

_LEGACY_MD5 = re.compile(r'^[0-9a-f]{32}$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    tasks = db.relationship('Task', back_populates='user', cascade='all, delete-orphan')

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, raw_password: str) -> None:
        self.password = generate_password_hash(raw_password)

    def has_legacy_password(self) -> bool:
        return bool(_LEGACY_MD5.match(self.password or ''))

    def check_password(self, raw_password: str) -> bool:
        if self.has_legacy_password():
            legacy = hashlib.md5(raw_password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy)
        return check_password_hash(self.password, raw_password)

    def is_admin(self) -> bool:
        return self.role == ADMIN_ROLE

    @classmethod
    def find_by_email(cls, email: str):
        return db.session.scalar(db.select(cls).filter_by(email=email))

    @classmethod
    def list_with_task_counts(cls) -> list[tuple['User', int]]:
        from models.task import Task
        task_count = db.func.count(Task.id)
        query = (
            db.select(cls, task_count)
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        )
        return [(user, count) for user, count in db.session.execute(query).all()]
