from rest_framework import serializers

from apps.forms.models import Choice, Form, FormVersion, Question


class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ("id", "order_index", "label", "value")
        read_only_fields = ("id",)


class ChoiceWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ("order_index", "label", "value")


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = (
            "id",
            "form_version_id",
            "order_index",
            "question_type",
            "title",
            "label",
            "is_required",
            "extra_config",
            "choices",
        )
        read_only_fields = ("id",)


class QuestionWriteSerializer(serializers.ModelSerializer):
    choices = ChoiceWriteSerializer(many=True, required=False)

    class Meta:
        model = Question
        fields = (
            "id",
            "form_version_id",
            "order_index",
            "question_type",
            "title",
            "label",
            "is_required",
            "extra_config",
            "choices",
        )
        read_only_fields = ("id", "form_version_id")

    def create(self, validated_data):
        choices_data = validated_data.pop("choices", [])
        question = Question.objects.create(**validated_data)
        for choice_data in choices_data:
            Choice.objects.create(question=question, **choice_data)
        return question

    def update(self, instance, validated_data):
        choices_data = validated_data.pop("choices", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if choices_data is not None:
            instance.choices.all().delete()
            for choice_data in choices_data:
                Choice.objects.create(question=instance, **choice_data)

        return instance


class FormVersionSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = FormVersion
        fields = (
            "id",
            "form_id",
            "version_number",
            "schema_snapshot",
            "status",
            "validated_at",
            "created_at",
            "questions",
        )
        read_only_fields = ("id", "created_at", "validated_at")


class FormVersionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = FormVersion
        fields = ("id",)


class FormSerializer(serializers.ModelSerializer):
    versions_count = serializers.SerializerMethodField()
    latest_version = serializers.SerializerMethodField()

    class Meta:
        model = Form
        fields = (
            "id",
            "owner_id",
            "title",
            "description",
            "is_archived",
            "created_at",
            "updated_at",
            "versions_count",
            "latest_version",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def get_versions_count(self, obj):
        count = getattr(obj, "versions_count", None)
        return count if count is not None else obj.versions.count()

    def get_latest_version(self, obj):
        versions = list(obj.versions.all())
        if versions:
            return FormVersionSerializer(versions[0]).data
        return None


class FormCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Form
        fields = ("title", "description")

    def create(self, validated_data):
        validated_data["owner_id"] = self.context["request"].user.id
        return super().create(validated_data)


class FormUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Form
        fields = ("title", "description", "is_archived")


class QuestionReorderSerializer(serializers.Serializer):
    question_ids = serializers.ListField(child=serializers.UUIDField())
