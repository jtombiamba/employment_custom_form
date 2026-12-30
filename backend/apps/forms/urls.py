from django.urls import path

from apps.forms import views
from apps.responses import pdf_views
from apps.responses import views as responses_views

urlpatterns = [
    # Forms
    path("", views.FormListCreateView.as_view(), name="form-list-create"),
    path("<uuid:id>/", views.FormDetailView.as_view(), name="form-detail"),
    # Form versions
    path(
        "<uuid:form_id>/versions/",
        views.FormVersionListView.as_view(),
        name="form-version-list",
    ),
    path(
        "<uuid:form_id>/versions/new/",
        views.FormVersionCreateView.as_view(),
        name="form-version-create",
    ),
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/",
        views.FormVersionDetailView.as_view(),
        name="form-version-detail",
    ),
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/validate/",
        views.FormVersionValidateView.as_view(),
        name="form-version-validate",
    ),
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/unvalidate/",
        views.FormVersionUnvalidateView.as_view(),
        name="form-version-unvalidate",
    ),
    # Questions
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/questions/",
        views.QuestionListCreateView.as_view(),
        name="question-list-create",
    ),
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/questions/<uuid:question_id>/",
        views.QuestionDetailView.as_view(),
        name="question-detail",
    ),
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/questions/reorder/",
        views.QuestionReorderView.as_view(),
        name="question-reorder",
    ),
    # Manager responses (authenticated)
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/send/",
        responses_views.SendFormView.as_view(),
        name="form-send",
    ),
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/responses/",
        responses_views.ResponseListView.as_view(),
        name="response-list",
    ),
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/responses/<uuid:response_id>/",
        responses_views.ResponseDetailView.as_view(),
        name="response-detail",
    ),
    path(
        "<uuid:form_id>/versions/<uuid:version_id>/responses/<uuid:response_id>/pdf/",
        pdf_views.ManagerResponsePDFView.as_view(),
        name="manager-response-pdf",
    ),
]
