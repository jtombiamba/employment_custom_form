"""Global DRF exception handler mapping AI provider failures to HTTP errors."""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from apps.accounts.services.credits import (
    InsufficientCreditsError,
    TopupCooldownError,
)
from apps.quests.services.providers.base import (
    AIProviderError,
)

_AI_ERROR_DETAIL = "Erreur du service d'IA. Veuillez réessayer plus tard."


def custom_exception_handler(exc, context):
    """Map domain exceptions (credits, AI providers) to HTTP responses."""
    if isinstance(exc, InsufficientCreditsError):
        return Response(
            {"detail": exc.detail, "code": exc.default_code},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    if isinstance(exc, TopupCooldownError):
        return Response(
            {
                "detail": exc.detail,
                "code": exc.default_code,
                "retry_after": exc.retry_after,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    response = exception_handler(exc, context)
    if response is not None:
        return response

    if isinstance(exc, AIProviderError):
        return Response(
            {"detail": _AI_ERROR_DETAIL},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return None
