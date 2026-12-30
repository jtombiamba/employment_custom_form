from typing import Any

from django.conf import settings
from rest_framework import serializers

from apps.metrics.metrics import (
    record_challenge_created,
    record_quest_created,
    record_quest_version_created,
)
from apps.quests.models import Challenge, ChallengeOption, Quest, QuestVersion
from apps.quests.selectors import get_tts_total_tokens


class ChallengeOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChallengeOption
        fields = ("id", "order_index", "label", "value", "icon")
        read_only_fields = ("id",)


class ChallengeOptionWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChallengeOption
        fields = ("order_index", "label", "value", "icon")


class ChallengeSerializer(serializers.ModelSerializer):
    options = ChallengeOptionSerializer(many=True, read_only=True)
    tts_tokens = serializers.SerializerMethodField()

    class Meta:
        model = Challenge
        fields = (
            "id",
            "quest_version_id",
            "order_index",
            "subject",
            "topic",
            "input_type",
            "display_text",
            "spoken_text",
            "audio_url",
            "hint_text",
            "hint_audio_url",
            "show_letter_boxes",
            "expected_answer",
            "accepted_aliases",
            "recognition_mode",
            "points",
            "options",
            "tts_tokens",
        )
        read_only_fields = ("id", "quest_version_id", "audio_url", "hint_audio_url")

    def get_tts_tokens(self, obj: Challenge) -> int:
        cached = getattr(obj, "tts_total", None)
        if cached is not None:
            return cached
        return get_tts_total_tokens(obj)


class ChallengeWriteSerializer(serializers.ModelSerializer):
    options = ChallengeOptionWriteSerializer(many=True, required=False)
    display_text = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    spoken_text = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    hint_text = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )

    class Meta:
        model = Challenge
        fields = (
            "id",
            "quest_version_id",
            "order_index",
            "subject",
            "topic",
            "input_type",
            "display_text",
            "spoken_text",
            "audio_url",
            "hint_text",
            "hint_audio_url",
            "show_letter_boxes",
            "expected_answer",
            "accepted_aliases",
            "recognition_mode",
            "points",
            "options",
        )
        read_only_fields = ("id", "quest_version_id")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if attrs.get("input_type") == "dictee":
            display_text = (attrs.get("display_text") or "").strip()
            spoken_text = (attrs.get("spoken_text") or "").strip()

            if not spoken_text:
                spoken_text = display_text
            if not display_text:
                display_text = spoken_text
            if display_text != spoken_text:
                raise serializers.ValidationError(
                    "Pour une dictée, le texte affiché et le texte lu "
                    "doivent être identiques."
                )

            attrs["display_text"] = display_text
            attrs["spoken_text"] = spoken_text
            attrs.setdefault("recognition_mode", "word_text")
        return attrs

    def create(self, validated_data: dict[str, Any]) -> Challenge:
        options_data = validated_data.pop("options", [])
        challenge = Challenge.objects.create(**validated_data)
        for option_data in options_data:
            ChallengeOption.objects.create(challenge=challenge, **option_data)
        record_challenge_created(challenge.input_type)
        return challenge

    def update(self, instance: Challenge, validated_data: dict[str, Any]) -> Challenge:
        options_data = validated_data.pop("options", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if options_data is not None:
            instance.options.all().delete()
            for option_data in options_data:
                ChallengeOption.objects.create(challenge=instance, **option_data)

        return instance


class QuestVersionSerializer(serializers.ModelSerializer):
    challenges = ChallengeSerializer(many=True, read_only=True)

    class Meta:
        model = QuestVersion
        fields = (
            "id",
            "quest_id",
            "version_number",
            "status",
            "published_at",
            "created_at",
            "updated_at",
            "challenges",
        )
        read_only_fields = (
            "id",
            "quest_id",
            "published_at",
            "created_at",
            "updated_at",
        )


class QuestVersionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestVersion
        fields = ("id",)


class QuestSerializer(serializers.ModelSerializer):
    versions_count = serializers.SerializerMethodField()
    latest_version = serializers.SerializerMethodField()

    class Meta:
        model = Quest
        fields = (
            "id",
            "owner_id",
            "title",
            "description",
            "target_grade",
            "subject",
            "theme",
            "settings",
            "status",
            "published_at",
            "is_archived",
            "created_at",
            "updated_at",
            "versions_count",
            "latest_version",
        )
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "published_at",
        )

    def get_versions_count(self, obj: Quest) -> int:
        count = getattr(obj, "versions_count", None)
        return count if count is not None else obj.versions.count()

    def get_latest_version(self, obj: Quest) -> dict[str, Any] | None:
        versions = list(obj.versions.all())
        if versions:
            return QuestVersionSerializer(versions[0]).data
        return None


class QuestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quest
        fields = (
            "id",
            "owner_id",
            "title",
            "description",
            "target_grade",
            "subject",
            "theme",
            "settings",
            "status",
            "published_at",
            "is_archived",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "published_at",
        )

    def create(self, validated_data: dict[str, Any]) -> Quest:
        validated_data["owner_id"] = self.context["request"].user.id
        quest = super().create(validated_data)
        QuestVersion.objects.create(quest=quest)
        record_quest_created()
        record_quest_version_created()
        return quest


class QuestUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quest
        fields = (
            "title",
            "description",
            "target_grade",
            "subject",
            "theme",
            "settings",
            "is_archived",
        )


class ChallengeReorderSerializer(serializers.Serializer):
    challenge_ids = serializers.ListField(child=serializers.UUIDField())


class QuestGenerateSerializer(serializers.Serializer):
    grade = serializers.ChoiceField(choices=[g[0] for g in Quest.GRADE_CHOICES])
    subject = serializers.ChoiceField(
        choices=["math", "reading", "mixed"], default="math"
    )
    topic = serializers.CharField(required=False, allow_blank=True, default="")
    count = serializers.IntegerField(min_value=1, default=5)

    def validate_count(self, value: int) -> int:
        if value > settings.QUESTS_MAX_CHALLENGES:
            raise serializers.ValidationError(
                f"Nombre maximum de défis par génération : "
                f"{settings.QUESTS_MAX_CHALLENGES}."
            )
        return value


class QuestPublishSerializer(serializers.Serializer):
    """Select the children who receive a share link when publishing."""

    child_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        allow_empty=False,
        help_text="Children to mint a per-child share link for.",
    )
