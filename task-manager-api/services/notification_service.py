from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Callable

from config.settings import SmtpSettings

logger = logging.getLogger(__name__)


class NotificationService:
    """Envio de e-mail. Configuração e fábrica SMTP são injetadas (testes usam um fake)."""

    def __init__(self, settings: SmtpSettings, smtp_factory: Callable[..., smtplib.SMTP] = smtplib.SMTP):
        self._settings = settings
        self._smtp_factory = smtp_factory

    def send_email(self, to: str, subject: str, body: str) -> bool:
        if not self._settings.enabled:
            logger.debug('SMTP desabilitado; e-mail "%s" não enviado', subject)
            return False
        message = EmailMessage()
        message['From'] = self._settings.sender
        message['To'] = to
        message['Subject'] = subject
        message.set_content(body)
        try:
            with self._smtp_factory(self._settings.host, self._settings.port, timeout=10) as server:
                if self._settings.use_tls:
                    server.starttls()
                if self._settings.user:
                    server.login(self._settings.user, self._settings.password)
                server.send_message(message)
        except (smtplib.SMTPException, OSError):
            logger.exception('Falha ao enviar e-mail "%s"', subject)
            return False
        logger.info('E-mail "%s" enviado', subject)
        return True

    def notify_task_assigned(self, user, task) -> bool:
        subject = f'Nova task atribuída: {task.title}'
        body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
                f'Prioridade: {task.priority}\nStatus: {task.status}')
        return self.send_email(user.email, subject, body)

    def notify_task_overdue(self, user, task) -> bool:
        subject = f'Task atrasada: {task.title}'
        body = f"Olá {user.name},\n\nA task '{task.title}' está atrasada!\n\nData limite: {task.due_date}"
        return self.send_email(user.email, subject, body)
