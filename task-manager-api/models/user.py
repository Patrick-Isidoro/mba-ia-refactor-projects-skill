import hashlib
import hmac
import re

from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.time import utcnow

# Hashes gravados pela versão antiga (MD5 hex, sem sal). Aceitos só para migrar no próximo login.
_LEGACY_MD5_PATTERN = re.compile(r'^[0-9a-f]{32}$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default='user')
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    tasks = db.relationship('Task', back_populates='user', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def has_legacy_password_hash(self):
        return bool(_LEGACY_MD5_PATTERN.match(self.password or ''))

    def check_password(self, raw_password):
        if self.has_legacy_password_hash():
            legacy_digest = hashlib.md5(raw_password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy_digest)
        return check_password_hash(self.password, raw_password)

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalar(select(cls).where(cls.email == email))

    @classmethod
    def list_all(cls):
        return db.session.scalars(select(cls).order_by(cls.id)).all()
