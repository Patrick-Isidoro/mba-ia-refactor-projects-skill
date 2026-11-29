"""Entry point: mantém `python app.py` funcionando. A aplicação é montada em src/app.py."""
import logging

from src.app import create_app

app = create_app()

if __name__ == "__main__":
    settings = app.config["SETTINGS"]
    logging.getLogger(__name__).info("Servidor iniciado em http://%s:%s", settings.host, settings.port)
    app.run(host=settings.host, port=settings.port, debug=settings.debug)
