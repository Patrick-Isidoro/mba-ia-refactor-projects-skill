import logging

from controllers.common import get_or_404
from database import db
from models.task import Task
from models.user import User
from utils.errors import ConflictError
from utils.validators import check_role, validate_user_create, validate_user_update

logger = logging.getLogger(__name__)

USER_NOT_FOUND = 'Usuário não encontrado'
EMAIL_TAKEN = 'Email já cadastrado'


class UserController:
    def list_users(self):
        task_counts = Task.count_grouped_by(Task.user_id)
        result = []
        for user in User.list_all():
            data = user.to_dict()
            data['task_count'] = task_counts.get(user.id, 0)
            result.append(data)
        return result

    def get_user(self, user_id):
        user = get_or_404(User, user_id, USER_NOT_FOUND)
        data = user.to_dict()
        data['tasks'] = [task.to_dict() for task in Task.list_by_user(user_id)]
        return data

    def create_user(self, payload):
        fields = validate_user_create(payload)
        if User.find_by_email(fields['email']):
            raise ConflictError(EMAIL_TAKEN)
        check_role(fields['role'])
        user = User(name=fields['name'], email=fields['email'], role=fields['role'])
        user.set_password(fields['password'])
        db.session.add(user)
        db.session.commit()
        logger.info('Usuário criado: id=%s', user.id)
        return user.to_dict()

    def update_user(self, user_id, payload):
        user = get_or_404(User, user_id, USER_NOT_FOUND)
        fields = validate_user_update(payload)
        if 'email' in fields:
            existing = User.find_by_email(fields['email'])
            if existing and existing.id != user.id:
                raise ConflictError(EMAIL_TAKEN)
        password = fields.pop('password', None)
        if password is not None:
            user.set_password(password)
        for name, value in fields.items():
            setattr(user, name, value)
        db.session.commit()
        logger.info('Usuário atualizado: id=%s', user.id)
        return user.to_dict()

    def delete_user(self, user_id):
        user = get_or_404(User, user_id, USER_NOT_FOUND)
        db.session.delete(user)  # tasks removidas pelo cascade de User.tasks, na mesma transação
        db.session.commit()
        logger.info('Usuário deletado: id=%s', user_id)
        return {'message': 'Usuário deletado com sucesso'}

    def list_user_tasks(self, user_id):
        get_or_404(User, user_id, USER_NOT_FOUND)
        return [task.to_summary_dict() for task in Task.list_by_user(user_id)]
