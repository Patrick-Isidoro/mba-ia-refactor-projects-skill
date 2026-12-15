from __future__ import annotations

from database import commit, db
from models.category import Category
from models.task import Task
from utils.constants import DEFAULT_CATEGORY_COLOR
from utils.errors import NotFoundError, ValidationError
from utils.validators import require_payload, validate_color, validate_name

CATEGORY_NOT_FOUND = 'Categoria não encontrada'


class CategoryController:
    def list_categories(self) -> list[dict]:
        counts = Task.count_by_category()
        return [
            {**category.to_dict(), 'task_count': counts.get(category.id, 0)}
            for category in Category.list_all()
        ]

    def create_category(self, data) -> dict:
        data = require_payload(data)
        if not data.get('name'):
            raise ValidationError('Nome é obrigatório')
        category = Category()
        category.apply({
            'name': validate_name(data['name']),
            'description': data.get('description', ''),
            'color': validate_color(data.get('color', DEFAULT_CATEGORY_COLOR)),
        })
        db.session.add(category)
        commit()
        return category.to_dict()

    def update_category(self, category_id: int, data) -> dict:
        category = self._get_or_404(category_id)
        data = require_payload(data)
        fields = {}
        if 'name' in data:
            fields['name'] = validate_name(data['name'])
        if 'description' in data:
            fields['description'] = data['description']
        if 'color' in data:
            fields['color'] = validate_color(data['color'])
        category.apply(fields)
        commit()
        return category.to_dict()

    def delete_category(self, category_id: int) -> dict:
        category = self._get_or_404(category_id)
        category.delete()
        commit()
        return {'message': 'Categoria deletada'}

    @staticmethod
    def _get_or_404(category_id: int) -> Category:
        category = Category.get(category_id)
        if category is None:
            raise NotFoundError(CATEGORY_NOT_FOUND)
        return category
