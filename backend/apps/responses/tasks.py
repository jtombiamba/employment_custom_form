from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import strip_tags

from apps.jobs.handlers import register
from apps.responses.models import IntervieweeToken


@register("responses.send_invitation_email")
def send_invitation_email(token_id, raw_token):
    """Send a single form invitation email to an interviewee.

    The token is re-fetched from the database so the email reflects current
    form/expiry state; ``raw_token`` (the magic-link secret) is carried in the
    job payload because it cannot be reconstructed from the stored hash.
    """
    token = IntervieweeToken.objects.select_related(
        "form_send__form_version__form"
    ).get(id=token_id)
    form_version = token.form_send.form_version
    form_url = f"{settings.FRONTEND_URL or 'http://localhost:3000'}/forms/t/{raw_token}"

    context = {
        "form_title": form_version.form.title,
        "form_description": form_version.form.description,
        "form_url": form_url,
        "expires_at": token.form_send.expires_at.isoformat(),
    }

    html_message = render_to_string("emails/form_invitation.html", context)
    plain_message = strip_tags(html_message)

    send_mail(
        subject=f"You've been invited to complete: {form_version.form.title}",
        message=plain_message,
        html_message=html_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[token.email],
        fail_silently=False,
    )


@register("responses.send_manager_notification")
def send_manager_notification(
    manager_email, form_title, interviewee_email, submitted_at
):
    """Notify the manager that their form has been answered."""
    context = {
        "form_title": form_title,
        "interviewee_email": interviewee_email,
        "submitted_at": submitted_at,
    }

    html_message = render_to_string("emails/response_notification.html", context)
    plain_message = strip_tags(html_message)

    send_mail(
        subject=f"Your form '{form_title}' has been answered",
        message=plain_message,
        html_message=html_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[manager_email],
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
