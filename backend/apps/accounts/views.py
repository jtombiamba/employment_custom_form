import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.authentication import CookieJWTAuthentication
from apps.accounts.models import Child
from apps.accounts.serializers import (
    ChildSerializer,
    ContactSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)
from apps.accounts.services.credits import topup
from apps.jobs.service import enqueue
from apps.jobs.tasks import run_due_jobs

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


class ContactView(APIView):
    """Accept a "Contact Us" submission and deliver it via email.

    Delivery is queued on the durable job outbox so a transient mail-server
    failure never loses the message or blocks the HTTP response.
    """

    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = ContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            enqueue(
                "accounts.send_contact_message",
                {
                    "name": data["name"],
                    "email": data["email"],
                    "subject": data["subject"],
                    "message": data["message"],
                },
            )
        transaction.on_commit(lambda: run_due_jobs.delay())

        return Response(
            {"message": "Message envoyé avec succès"},
            status=status.HTTP_201_CREATED,
        )


class TopupView(APIView):
    """Reset the caller's credit balance (beta: no payment, 24h cooldown)."""

    permission_classes = (IsAuthenticated,)

    def post(self, request):
        topup(request.user)
        return Response(UserSerializer(request.user).data)


class ChildListCreateView(generics.ListCreateAPIView):
    """List and create the authenticated parent's children."""

    serializer_class = ChildSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Child.objects.filter(parent=self.request.user, is_active=True)

    def perform_create(self, serializer):
        serializer.save(parent=self.request.user)


class ChildDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Rename or soft-delete a child (deletion keeps historical reports)."""

    serializer_class = ChildSerializer
    permission_classes = (IsAuthenticated,)
    lookup_field = "id"
    lookup_url_kwarg = "id"

    def get_queryset(self):
        return Child.objects.filter(parent=self.request.user, is_active=True)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active"])
