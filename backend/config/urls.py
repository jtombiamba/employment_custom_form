from django.contrib import admin
from django.urls import include, path

from apps.accounts.views import ContactView
from apps.metrics.views import metrics_view

urlpatterns = [
    path("metrics", metrics_view, name="metrics"),
    path("admin/", admin.site.urls),
    path("api/contact/", ContactView.as_view(), name="contact"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/forms/", include("apps.forms.urls")),
    path("api/quests/", include("apps.quests.urls")),
    path("api/public/", include("apps.responses.urls")),
    path("api/public/", include("apps.quests.public_urls")),
]
