from django.urls import path

from apps.quests import public_views

urlpatterns = [
    path(
        "quests/<str:pin>/",
        public_views.PublicQuestView.as_view(),
        name="public-quest",
    ),
    path(
        "quests/<str:pin>/playthroughs/",
        public_views.PublicPlaythroughCreateView.as_view(),
        name="public-playthrough-create",
    ),
    path(
        "playthroughs/<uuid:playthrough_id>/attempts/",
        public_views.PublicAttemptSubmitView.as_view(),
        name="public-attempt-submit",
    ),
    path(
        "playthroughs/<uuid:playthrough_id>/skip/",
        public_views.PublicAttemptSkipView.as_view(),
        name="public-attempt-skip",
    ),
    path(
        "playthroughs/<uuid:playthrough_id>/complete/",
        public_views.PublicPlaythroughCompleteView.as_view(),
        name="public-playthrough-complete",
    ),
]
