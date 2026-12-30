"""Pagination configuration for quest list endpoints."""

from rest_framework.pagination import PageNumberPagination


class QuestPagination(PageNumberPagination):
    """Page-numbered pagination for the quest list."""

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50
