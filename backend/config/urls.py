from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/forms/", include("apps.forms.urls")),
    path("api/quests/", include("apps.quests.urls")),
    path("api/public/", include("apps.responses.urls")),
    path("api/public/", include("apps.quests.public_urls")),
]
