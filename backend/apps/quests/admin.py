from django.contrib import admin

from .models import Attempt, Challenge, ChallengeOption, Playthrough, Quest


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


@admin.register(Playthrough)
class PlaythroughAdmin(admin.ModelAdmin):
    list_display = ("quest", "child_name", "status", "score", "created_at")
    list_filter = ("status",)
    search_fields = ("child_name",)


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("challenge", "playthrough", "is_correct", "points_awarded")
    list_filter = ("is_correct",)
