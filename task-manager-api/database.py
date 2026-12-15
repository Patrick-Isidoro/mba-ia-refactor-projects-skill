import sqlite3

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()


@event.listens_for(Engine, 'connect')
def _enable_sqlite_foreign_keys(dbapi_connection, _record):
    """SQLite só aplica FOREIGN KEY com o PRAGMA ligado em cada conexão."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute('PRAGMA foreign_keys=ON')
        cursor.close()


def init_db(app) -> None:
    db.init_app(app)
    import models  # noqa: F401  registra as tabelas no metadata antes do create_all

    with app.app_context():
        db.create_all()


def commit() -> None:
    """Commit único da unidade de trabalho; desfaz tudo se falhar."""
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
