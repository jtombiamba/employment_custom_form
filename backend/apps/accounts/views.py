import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.authentication import CookieJWTAuthentication
from apps.accounts.serializers import (
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)
from apps.accounts.services.credits import topup

User = get_user_model()

logger = logging.getLogger(__name__)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = (AllowAny,)


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        data = response.data
        if "refresh" in data:
            response.set_cookie(
                settings.AUTH_COOKIE_NAME,
                data["refresh"],
                max_age=settings.AUTH_COOKIE_MAX_AGE,
                httponly=True,
                secure=settings.AUTH_COOKIE_SECURE,
                samesite=settings.AUTH_COOKIE_SAMESITE,
                path=settings.AUTH_COOKIE_PATH,
            )
        return response


class RefreshTokenView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            return Response(
                {"error": "Refresh token is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh)
            access_token = token.access_token
            return Response({"access": str(access_token)})
        except TokenError:
            return Response(
                {"error": "Invalid or expired refresh token"},
                status=status.HTTP_401_UNAUTHORIZED,
            )


class SessionView(APIView):
    """Restore a session from the refresh-token cookie.

    Returns a fresh access token plus the user so the frontend can resume
    an authenticated session after a page refresh.
    """

    authentication_classes = (CookieJWTAuthentication,)
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        refresh = request.auth
        return Response(
            {
                "access": str(refresh.access_token),
                "user": UserSerializer(request.user).data,
            }
        )


class LogoutView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        response = Response(
            {"message": "Successfully logged out"}, status=status.HTTP_200_OK
        )
        refresh_token = request.data.get("refresh") or request.COOKIES.get(
            settings.AUTH_COOKIE_NAME
        )

        try:
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
        except TokenError as exc:
            logger.warning("Failed to blacklist refresh token: %s", exc)

        response.delete_cookie(
            settings.AUTH_COOKIE_NAME,
            path=settings.AUTH_COOKIE_PATH,
        )
        return response


class MeView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class TopupView(APIView):
    """Reset the caller's credit balance (beta: no payment, 24h cooldown)."""

    permission_classes = (IsAuthenticated,)

    def post(self, request):
        topup(request.user)
        return Response(UserSerializer(request.user).data)
