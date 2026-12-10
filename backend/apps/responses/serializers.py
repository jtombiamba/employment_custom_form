from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from rest_framework import serializers

from .models import Answer, FormSend, IntervieweeToken, Response


class SendFormSerializer(serializers.Serializer):
    emails = serializers.CharField(
        help_text="Semicolon-separated email addresses (max 10)"
    )

    def validate_emails(self, value):
        raw_emails = [e.strip() for e in value.split(";") if e.strip()]
        if len(raw_emails) > 10:
            raise serializers.ValidationError("Maximum 10 interviewees allowed.")
        if not raw_emails:
            raise serializers.ValidationError("At least one email is required.")

        cleaned_emails = []
        for email in raw_emails:
            try:
                validate_email(email)
            except DjangoValidationError:
                raise serializers.ValidationError(f"Invalid email: {email}")
            cleaned_emails.append(email)
        return cleaned_emails


class PublicFormSerializer(serializers.Serializer):
    """Serializer for the public form view — returns form + questions."""

    form_id = serializers.UUIDField()
    form_title = serializers.CharField()
    form_description = serializers.CharField()
    version_number = serializers.IntegerField()
    questions = serializers.SerializerMethodField()

    def get_questions(self, obj):
        return obj["questions"]


class AnswerSerializer(serializers.ModelSerializer):
    question_title = serializers.CharField(source="question.title", read_only=True)

    class Meta:
        model = Answer
        fields = ("id", "question_id", "question_title", "value")
        read_only_fields = ("id",)


class ResponseSerializer(serializers.ModelSerializer):
    answers = AnswerSerializer(many=True, read_only=True)
    interviewee_email = serializers.SerializerMethodField()

    class Meta:
        model = Response
        fields = ("id", "submitted_at", "response_data", "answers", "interviewee_email")
        read_only_fields = ("id", "submitted_at")

    def get_interviewee_email(self, obj):
        return obj.interview_token.email


class ResponseSubmitSerializer(serializers.Serializer):
    answers = serializers.DictField(
        child=serializers.CharField(allow_blank=True),
        help_text="Mapping of question_id (str) to answer value (str)",
    )


class ResponseDetailSerializer(serializers.ModelSerializer):
    answers = AnswerSerializer(many=True, read_only=True)

    class Meta:
        model = Response
        fields = ("id", "submitted_at", "response_data", "answers")
        read_only_fields = ("id", "submitted_at")
