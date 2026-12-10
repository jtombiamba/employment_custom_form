from rest_framework import serializers

from .models import Quest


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
