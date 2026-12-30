from django.urls import path

from apps.quests import views

urlpatterns = [
    path("", views.QuestListCreateView.as_view(), name="quest-list-create"),
    path("generate/", views.QuestGenerateView.as_view(), name="quest-generate"),
    path("usage/", views.UsageSummaryView.as_view(), name="quest-usage-summary"),
    path("<uuid:id>/", views.QuestDetailView.as_view(), name="quest-detail"),
    path("<uuid:id>/report/", views.QuestReportView.as_view(), name="quest-report"),
    path(
        "<uuid:id>/links/",
        views.QuestShareLinksView.as_view(),
        name="quest-share-links",
    ),
    path(
        "<uuid:id>/playthroughs/<uuid:playthrough_id>/report/",
        views.PlaythroughReportView.as_view(),
        name="playthrough-report",
    ),
    path(
        "<uuid:quest_id>/versions/",
        views.QuestVersionListView.as_view(),
        name="quest-version-list",
    ),
    path(
        "<uuid:quest_id>/versions/new/",
        views.QuestVersionCreateView.as_view(),
        name="quest-version-create",
    ),
    path(
        "<uuid:quest_id>/versions/<uuid:version_id>/",
        views.QuestVersionDetailView.as_view(),
        name="quest-version-detail",
    ),
    path(
        "<uuid:quest_id>/versions/<uuid:version_id>/publish/",
        views.QuestVersionPublishView.as_view(),
        name="quest-version-publish",
    ),
    path(
        "<uuid:quest_id>/versions/<uuid:version_id>/challenges/",
        views.ChallengeListCreateView.as_view(),
        name="challenge-list-create",
    ),
    path(
        "<uuid:quest_id>/versions/<uuid:version_id>/challenges/reorder/",
        views.ChallengeReorderView.as_view(),
        name="challenge-reorder",
    ),
    path(
        "<uuid:quest_id>/versions/<uuid:version_id>/challenges/<uuid:challenge_id>/",
        views.ChallengeDetailView.as_view(),
        name="challenge-detail",
    ),
]
