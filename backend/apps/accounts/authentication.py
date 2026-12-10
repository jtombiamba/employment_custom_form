from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class CookieJWTAuthentication(BaseAuthentication):
    """Authenticate using the refresh token stored in an HttpOnly cookie.

    Returns the user and the validated ``RefreshToken`` instance (as
    ``request.auth``) so views can mint a fresh access token from it.
    """

    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.AUTH_COOKIE_NAME)
        if not raw_token:
            return None

        try:
            token = RefreshToken(raw_token)
        except TokenError as exc:
            raise AuthenticationFailed("Invalid or expired refresh token.") from exc

        user = User.objects.filter(id=token["user_id"]).first()
        if user is None:
            raise AuthenticationFailed("User not found.")
        if not user.is_active:
            raise AuthenticationFailed("User is inactive.")

        return (user, token)

    def authenticate_header(self, request):
        return "Bearer"
