from __future__ import annotations

import hashlib
import hmac
import re

from sqlalchemy import func, select
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.constants import ROLE_ADMIN, ROLE_USER, TASK_ASSIGNER_ROLES
from utils.time import utcnow

_LEGACY_MD5_HASH = re.compile(r'^[0-9a-f]{32}$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=ROLE_USER)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    tasks = db.relationship('Task', back_populates='user', cascade='all, delete-orphan')

    def to_dict(self) -> dict:
        """Serialização pública: nunca inclui o hash da senha."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    # ---- credenciais -------------------------------------------------------
    def set_password(self, raw: str) -> None:
        self.password = generate_password_hash(raw)

    @property
    def has_legacy_password_hash(self) -> bool:
        return bool(self.password and _LEGACY_MD5_HASH.match(self.password))

    def check_password(self, raw: str) -> bool:
        if self.has_legacy_password_hash:
            # Migração: hashes MD5 antigos são aceitos uma vez e regravados no login (ver AuthController).
            legacy = hashlib.md5(raw.encode()).hexdigest()
            return hmac.compare_digest(legacy, self.password)
        return check_password_hash(self.password, raw)

    # ---- papéis ------------------------------------------------------------
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    def can_manage_tasks_of_others(self) -> bool:
        return self.role in TASK_ASSIGNER_ROLES

    # ---- consultas ---------------------------------------------------------
    @classmethod
    def get(cls, user_id: int) -> User | None:
        return db.session.get(cls, user_id)

    @classmethod
    def find_by_email(cls, email: str) -> User | None:
        return db.session.scalar(select(cls).where(cls.email == email))

    @classmethod
    def list_with_task_counts(cls) -> list[tuple[User, int]]:
        from models.task import Task

        stmt = (
            select(cls, func.count(Task.id))
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        )
        return list(db.session.execute(stmt).all())

    @classmethod
    def count(cls) -> int:
        return db.session.scalar(select(func.count(cls.id))) or 0
