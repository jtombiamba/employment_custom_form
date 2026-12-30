"""Background email tasks for the accounts app.

Handlers are registered with the durable job outbox (:mod:`apps.jobs`) so a
"Contact Us" submission is delivered even if the mail server is briefly down.
"""

import logging

from django.conf import settings
from django.core.mail import send_mail

from apps.jobs.handlers import register

logger = logging.getLogger(__name__)


@register("accounts.send_contact_message")
def send_contact_message(*, name: str, email: str, subject: str, message: str) -> None:
    """Email a contact-form submission to the configured ``CONTACT_EMAIL``."""
    body = f"Nom : {name}\nEmail : {email}\n\n{message}"
    send_mail(
        subject=f"[Contact] {subject}",
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[settings.CONTACT_EMAIL],
        fail_silently=False,
    )
    logger.info("Contact message sent from=%s subject=%s", email, subject)
