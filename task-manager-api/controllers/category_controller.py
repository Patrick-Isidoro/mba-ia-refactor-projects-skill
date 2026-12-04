from database import db
from models.category import Category
from utils.constants import DEFAULT_COLOR
from utils.errors import NotFoundError
from utils.validators import validate_category_create, validate_category_update


def _get_category(category_id: int) -> Category:
    category = db.session.get(Category, category_id)
    if category is None:
        raise NotFoundError('Categoria não encontrada')
    return category


def list_categories() -> list[dict]:
    return [{**category.to_dict(), 'task_count': count} for category, count in Category.list_with_task_counts()]


def create_category(data) -> dict:
    category = Category(**validate_category_create(data, DEFAULT_COLOR))
    db.session.add(category)
    db.session.commit()
    return category.to_dict()


def update_category(category_id: int, data) -> dict:
    category = _get_category(category_id)
    for name, value in validate_category_update(data).items():
        setattr(category, name, value)
    db.session.commit()
    return category.to_dict()


def delete_category(category_id: int) -> dict:
    category = _get_category(category_id)
    db.session.delete(category)  # tasks ficam com category_id = NULL
    db.session.commit()
    return {'message': 'Categoria deletada'}
