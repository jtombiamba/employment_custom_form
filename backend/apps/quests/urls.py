from django.urls import path

from . import views

urlpatterns = [
    path("", views.QuestListCreateView.as_view(), name="quest-list-create"),
    path("<uuid:id>/", views.QuestDetailView.as_view(), name="quest-detail"),
]
