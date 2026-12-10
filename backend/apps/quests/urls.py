from django.urls import path

from . import views

urlpatterns = [
    path("", views.QuestListCreateView.as_view(), name="quest-list-create"),
    path("generate/", views.QuestGenerateView.as_view(), name="quest-generate"),
    path("<uuid:id>/", views.QuestDetailView.as_view(), name="quest-detail"),
    path("<uuid:id>/publish/", views.QuestPublishView.as_view(), name="quest-publish"),
    path("<uuid:id>/report/", views.QuestReportView.as_view(), name="quest-report"),
    path(
        "<uuid:quest_id>/challenges/",
        views.ChallengeListCreateView.as_view(),
        name="challenge-list-create",
    ),
    path(
        "<uuid:quest_id>/challenges/reorder/",
        views.ChallengeReorderView.as_view(),
        name="challenge-reorder",
    ),
    path(
        "<uuid:quest_id>/challenges/<uuid:challenge_id>/",
        views.ChallengeDetailView.as_view(),
        name="challenge-detail",
    ),
]
