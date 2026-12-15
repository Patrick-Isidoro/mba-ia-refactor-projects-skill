from flask import current_app


def controller(nome: str):
    """Controllers são instanciados e injetados pelo composition root (src/app.py)."""
    return current_app.extensions["controllers"][nome]
