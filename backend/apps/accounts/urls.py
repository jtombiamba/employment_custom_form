from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.views import (
    ChildDetailView,
    ChildListCreateView,
    LoginView,
    LogoutView,
    MeView,
    RefreshTokenView,
    RegisterView,
    SessionView,
    TopupView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", RefreshTokenView.as_view(), name="auth-refresh"),
    path("session/", SessionView.as_view(), name="auth-session"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("topup/", TopupView.as_view(), name="auth-topup"),
    path("children/", ChildListCreateView.as_view(), name="child-list-create"),
    path("children/<uuid:id>/", ChildDetailView.as_view(), name="child-detail"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
]
