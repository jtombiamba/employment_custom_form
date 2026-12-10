from django.contrib import admin

from .models import Challenge, ChallengeOption, Quest


class ChallengeOptionInline(admin.TabularInline):
    model = ChallengeOption
    extra = 0


class ChallengeInline(admin.TabularInline):
    model = Challenge
    extra = 0
    show_change_link = True


@admin.register(Quest)
class QuestAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "target_grade", "subject", "status", "updated_at")
    list_filter = ("target_grade", "subject", "status")
    search_fields = ("title", "description")
    readonly_fields = ("share_pin", "published_at")
    inlines = (ChallengeInline,)


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ("topic", "quest", "input_type", "subject", "order_index")
    list_filter = ("input_type", "subject")
    search_fields = ("display_text", "topic")
    inlines = (ChallengeOptionInline,)
