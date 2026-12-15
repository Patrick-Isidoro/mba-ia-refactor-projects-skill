from __future__ import annotations

import logging

from database import commit, db
from models.task import Task
from models.user import User
from utils.constants import ROLE_USER
from utils.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError
from utils.validators import (
    require_payload,
    validate_active,
    validate_email,
    validate_name,
    validate_password,
    validate_role,
)

logger = logging.getLogger(__name__)

USER_NOT_FOUND = 'Usuário não encontrado'
PRIVILEGED_FIELDS = ('role', 'active')


class UserController:
    # ---- leitura -----------------------------------------------------------
    def list_users(self) -> list[dict]:
        return [
            {**user.to_dict(), 'task_count': task_count}
            for user, task_count in User.list_with_task_counts()
        ]

    def get_user(self, user_id: int) -> dict:
        user = self._get_or_404(user_id)
        return {**user.to_dict(), 'tasks': [task.to_dict() for task in Task.list_by_user(user_id)]}

    def get_user_tasks(self, user_id: int) -> list[dict]:
        self._get_or_404(user_id)
        return [task.to_user_task_dict() for task in Task.list_by_user(user_id)]

    # ---- escrita -----------------------------------------------------------
    def create_user(self, actor: User | None, data) -> dict:
        data = require_payload(data)
        name, email, password = data.get('name'), data.get('email'), data.get('password')
        role = data.get('role', ROLE_USER)
        if not name:
            raise ValidationError('Nome é obrigatório')
        if not email:
            raise ValidationError('Email é obrigatório')
        if not password:
            raise ValidationError('Senha é obrigatória')
        validate_name(name)
        validate_email(email)
        validate_password(password, 'Senha deve ter no mínimo 8 caracteres')
        if User.find_by_email(email):
            raise ConflictError('Email já cadastrado')
        validate_role(role)
        if role != ROLE_USER:
            self._ensure_admin(actor, 'Apenas admin cria usuários com role diferente de user')

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        commit()
        logger.info('Usuário criado: %s', user.id)
        return user.to_dict()

    def update_user(self, actor: User, user_id: int, data) -> dict:
        user = self._get_or_404(user_id)
        data = require_payload(data)
        if any(field in data for field in PRIVILEGED_FIELDS):
            self._ensure_admin(actor, 'Apenas admin altera role/active')

        if 'name' in data:
            user.name = validate_name(data['name'])
        if 'email' in data:
            email = validate_email(data['email'])
            existing = User.find_by_email(email)
            if existing and existing.id != user_id:
                raise ConflictError('Email já cadastrado')
            user.email = email
        if 'password' in data:
            user.set_password(validate_password(data['password'], 'Senha muito curta'))
        if 'role' in data:
            user.role = validate_role(data['role'])
        if 'active' in data:
            user.active = validate_active(data['active'])

        commit()
        return user.to_dict()

    def delete_user(self, user_id: int) -> dict:
        user = self._get_or_404(user_id)
        db.session.delete(user)  # tasks removidas pelo cascade do relacionamento, na mesma transação
        commit()
        logger.info('Usuário deletado: %s', user_id)
        return {'message': 'Usuário deletado com sucesso'}

    # ---- auxiliares --------------------------------------------------------
    @staticmethod
    def _get_or_404(user_id: int) -> User:
        user = User.get(user_id)
        if user is None:
            raise NotFoundError(USER_NOT_FOUND)
        return user

    @staticmethod
    def _ensure_admin(actor: User | None, message: str) -> None:
        if actor is None:
            raise UnauthorizedError('Autenticação necessária')
        if not actor.is_admin():
            raise ForbiddenError(message)
