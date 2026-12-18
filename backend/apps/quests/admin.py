from django.contrib import admin

from apps.quests.models import (
    Attempt,
    Challenge,
    ChallengeOption,
    Playthrough,
    Quest,
    QuestVersion,
    TokenUsage,
)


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
    readonly_fields = ("published_at",)


@admin.register(QuestVersion)
class QuestVersionAdmin(admin.ModelAdmin):
    list_display = ("quest", "version_number", "status", "published_at", "share_pin")
    list_filter = ("status",)
    search_fields = ("quest__title", "share_pin")
    readonly_fields = ("share_pin", "published_at")
    inlines = (ChallengeInline,)


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ("topic", "quest_version", "input_type", "subject", "order_index")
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


@admin.register(TokenUsage)
class TokenUsageAdmin(admin.ModelAdmin):
    list_display = (
        "capability",
        "provider",
        "challenge",
        "total_tokens",
        "estimated_chars",
        "created_at",
    )
    list_filter = ("capability", "provider")
    search_fields = ("challenge__display_text", "challenge__topic")
