import hashlib
import secrets
from datetime import timedelta

from django.utils import timezone
from django.db import transaction
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from celery import shared_task

from .models import Answer, FormSend, IntervieweeToken, Response


@shared_task
def send_invitation_emails(invitations):
    """Send form invitation emails to interviewees.

    Each invitation dict contains:
    - email: interviewee email
    - token: raw token for the magic link
    - form_title: title of the form
    - form_description: description of the form
    - expires_at: ISO format expiry date
    """
    for invite in invitations:
        form_url = f"{settings.FRONTEND_URL or 'http://localhost:3000'}/forms/t/{invite['token']}"

        context = {
            "form_title": invite["form_title"],
            "form_description": invite["form_description"],
            "form_url": form_url,
            "expires_at": invite["expires_at"],
        }

        html_message = render_to_string("emails/form_invitation.html", context)
        plain_message = strip_tags(html_message)

        send_mail(
            subject=f"You've been invited to complete: {invite['form_title']}",
            message=plain_message,
            html_message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[invite["email"]],
            fail_silently=False,
        )


@shared_task
def send_manager_notification(notification_data):
    """Notify the manager that their form has been answered."""
    context = {
        "form_title": notification_data["form_title"],
        "interviewee_email": notification_data["interviewee_email"],
        "submitted_at": notification_data["submitted_at"],
    }

    html_message = render_to_string("emails/response_notification.html", context)
    plain_message = strip_tags(html_message)

    send_mail(
        subject=f"Your form '{notification_data['form_title']}' has been answered",
        message=plain_message,
        html_message=html_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[notification_data["manager_email"]],
        fail_silently=False,
    )


@shared_task
def expire_old_tokens():
    """Periodic task: expire tokens past their expires_at date."""
    now = timezone.now()
    expired = IntervieweeToken.objects.filter(
        status="pending",
        form_send__expires_at__lt=now,
    ).update(status="expired")
    if expired:
        return f"Expired {expired} tokens"
    return "No tokens to expire"
