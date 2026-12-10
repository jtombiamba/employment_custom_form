from rest_framework import serializers

from .models import Challenge, ChallengeOption, Quest


class QuestSerializer(serializers.ModelSerializer):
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
            "share_pin",
            "published_at",
            "is_archived",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "share_pin",
            "published_at",
        )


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
            "share_pin",
            "published_at",
            "is_archived",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "share_pin",
            "published_at",
        )

    def create(self, validated_data):
        validated_data["owner_id"] = self.context["request"].user.id
        return super().create(validated_data)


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

    class Meta:
        model = Challenge
        fields = (
            "id",
            "quest_id",
            "order_index",
            "subject",
            "topic",
            "input_type",
            "display_text",
            "spoken_text",
            "audio_url",
            "hint_text",
            "expected_answer",
            "accepted_aliases",
            "recognition_mode",
            "points",
            "options",
        )
        read_only_fields = ("id", "quest_id", "audio_url")


class ChallengeWriteSerializer(serializers.ModelSerializer):
    options = ChallengeOptionWriteSerializer(many=True, required=False)

    class Meta:
        model = Challenge
        fields = (
            "id",
            "quest_id",
            "order_index",
            "subject",
            "topic",
            "input_type",
            "display_text",
            "spoken_text",
            "audio_url",
            "hint_text",
            "expected_answer",
            "accepted_aliases",
            "recognition_mode",
            "points",
            "options",
        )
        read_only_fields = ("id", "quest_id")

    def create(self, validated_data):
        options_data = validated_data.pop("options", [])
        challenge = Challenge.objects.create(**validated_data)
        for option_data in options_data:
            ChallengeOption.objects.create(challenge=challenge, **option_data)
        return challenge

    def update(self, instance, validated_data):
        options_data = validated_data.pop("options", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if options_data is not None:
            instance.options.all().delete()
            for option_data in options_data:
                ChallengeOption.objects.create(challenge=instance, **option_data)

        return instance


class ChallengeReorderSerializer(serializers.Serializer):
    challenge_ids = serializers.ListField(child=serializers.UUIDField())


class QuestGenerateSerializer(serializers.Serializer):
    grade = serializers.ChoiceField(choices=[g[0] for g in Quest.GRADE_CHOICES])
    subject = serializers.ChoiceField(
        choices=["math", "reading", "mixed"], default="math"
    )
    topic = serializers.CharField(required=False, allow_blank=True, default="")
    count = serializers.IntegerField(min_value=1, max_value=15, default=5)
