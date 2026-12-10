from django.contrib import admin

from .models import Quest


@admin.register(Quest)
class QuestAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "target_grade", "subject", "status", "updated_at")
    list_filter = ("target_grade", "subject", "status")
    search_fields = ("title", "description")
    readonly_fields = ("share_pin", "published_at")
