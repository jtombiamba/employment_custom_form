from django.urls import path

from apps.responses import pdf_views, views

urlpatterns = [
    # Public (token-based, no auth)
    path("forms/t/<str:token>/", views.PublicFormView.as_view(), name="public-form"),
    path(
        "forms/t/<str:token>/submit/",
        views.PublicSubmitView.as_view(),
        name="public-submit",
    ),
    path(
        "forms/t/<str:token>/my-response/",
        views.PublicMyResponseView.as_view(),
        name="public-my-response",
    ),
    path(
        "forms/t/<str:token>/pdf/",
        pdf_views.PublicResponsePDFView.as_view(),
        name="public-response-pdf",
    ),
]
