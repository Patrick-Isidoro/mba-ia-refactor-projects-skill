import logging

from controllers.common import get_or_404
from database import db
from models.category import Category
from models.task import Task
from utils.validators import validate_category_create, validate_category_update

logger = logging.getLogger(__name__)

CATEGORY_NOT_FOUND = 'Categoria não encontrada'


class CategoryController:
    def list_categories(self):
        task_counts = Task.count_grouped_by(Task.category_id)
        result = []
        for category in Category.list_all():
            data = category.to_dict()
            data['task_count'] = task_counts.get(category.id, 0)
            result.append(data)
        return result

    def create_category(self, payload):
        category = Category(**validate_category_create(payload))
        db.session.add(category)
        db.session.commit()
        logger.info('Categoria criada: id=%s', category.id)
        return category.to_dict()

    def update_category(self, category_id, payload):
        category = get_or_404(Category, category_id, CATEGORY_NOT_FOUND)
        for name, value in validate_category_update(payload).items():
            setattr(category, name, value)
        db.session.commit()
        return category.to_dict()

    def delete_category(self, category_id):
        category = get_or_404(Category, category_id, CATEGORY_NOT_FOUND)
        Task.unassign_category(category_id)  # tasks ficam sem categoria, na mesma transação
        db.session.delete(category)
        db.session.commit()
        logger.info('Categoria deletada: id=%s', category_id)
        return {'message': 'Categoria deletada'}
