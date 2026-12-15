"""Entry point mantido: `python app.py`. Toda a montagem fica em src/app.py (create_app)."""
import logging

from src.app import create_app

app = create_app()

if __name__ == "__main__":
    settings = app.config["SETTINGS"]
    logging.getLogger(__name__).info("Servidor iniciado em http://%s:%s", settings.host, settings.port)
    app.run(host=settings.host, port=settings.port, debug=settings.debug)
