from database import db
from utils.errors import NotFoundError
from utils.validators import is_int


def get_or_404(model, entity_id, message):
    entity = db.session.get(model, entity_id) if is_int(entity_id) else None
    if entity is None:
        raise NotFoundError(message)
    return entity
