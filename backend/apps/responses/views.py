import hashlib
import secrets
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response as DRFResponse
from rest_framework.views import APIView

from apps.forms.models import Form, FormVersion
from apps.jobs.service import enqueue
from apps.jobs.tasks import run_due_jobs
from apps.responses.models import Answer, FormSend, IntervieweeToken, Response
from apps.responses.serializers import (
    ResponseDetailSerializer,
    ResponseSerializer,
    ResponseSubmitSerializer,
    SendFormSerializer,
)


class SendFormView(APIView):
    """Send a validated form version to interviewees via email."""

    permission_classes = (IsAuthenticated,)

    def post(self, request, form_id, version_id):
        version = generics.get_object_or_404(
            FormVersion.objects.select_related("form"),
            id=version_id,
            form_id=form_id,
        )
        if version.status != "validated":
            raise PermissionDenied("Only validated versions can be sent.")
        if version.form.owner_id != request.user.id:
            raise PermissionDenied("You can only send your own forms.")

        serializer = SendFormSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        emails = serializer.validated_data["emails"]

        with transaction.atomic():
            form_send = FormSend.objects.create(
                form_version=version,
                sent_by=request.user,
                expires_at=timezone.now() + timedelta(weeks=1),
            )

            for email in emails:
                raw_token = secrets.token_urlsafe(32)
                token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
                token = IntervieweeToken.objects.create(
                    form_send=form_send,
                    email=email,
                    token_hash=token_hash,
                )
                # One durable, idempotent job per recipient, committed atomically
                # with the token so no invitation is queued for a rolled-back
                # transaction and each recipient can be retried independently.
                enqueue(
                    "responses.send_invitation_email",
                    {"token_id": str(token.id), "raw_token": raw_token},
                    dedupe_key=f"invite:{token.id}",
                )

            # Update version status
            version.status = "published"
            version.save()

        transaction.on_commit(lambda: run_due_jobs.delay())

        return DRFResponse(
            {"message": f"Form sent to {len(emails)} interviewee(s)"},
            status=status.HTTP_201_CREATED,
        )


class PublicFormView(APIView):
    """Public endpoint: interviewee accesses form via token."""

    permission_classes = (AllowAny,)

    def get(self, request, token):
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        try:
            interview_token = IntervieweeToken.objects.select_related(
                "form_send__form_version__form"
            ).get(token_hash=token_hash)
        except IntervieweeToken.DoesNotExist:
            raise NotFound("Invalid invitation link.")

        if interview_token.status == "expired":
            raise PermissionDenied("This invitation link has expired.")
        if interview_token.status == "completed":
            raise PermissionDenied("You have already submitted this form.")
        if interview_token.form_send.expires_at < timezone.now():
            interview_token.status = "expired"
            interview_token.save()
            raise PermissionDenied("This invitation link has expired.")

        version = interview_token.form_send.form_version
        questions = version.questions.all().prefetch_related("choices")

        return DRFResponse(
            {
                "form_id": str(version.form.id),
                "form_title": version.form.title,
                "form_description": version.form.description,
                "version_number": version.version_number,
                "questions": [
                    {
                        "id": str(q.id),
                        "order_index": q.order_index,
                        "question_type": q.question_type,
                        "title": q.title,
                        "label": q.label,
                        "is_required": q.is_required,
                        "extra_config": q.extra_config,
                        "choices": [
                            {
                                "id": str(c.id),
                                "order_index": c.order_index,
                                "label": c.label,
                                "value": c.value,
                            }
                            for c in q.choices.all()
                        ],
                    }
                    for q in questions
                ],
            }
        )


class PublicSubmitView(APIView):
    """Public endpoint: interviewee submits form responses."""

    permission_classes = (AllowAny,)

    def post(self, request, token):
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        try:
            interview_token = IntervieweeToken.objects.select_related(
                "form_send__form_version__form"
            ).get(token_hash=token_hash)
        except IntervieweeToken.DoesNotExist:
            raise NotFound("Invalid invitation link.")

        if interview_token.status != "pending":
            raise PermissionDenied("This form has already been submitted or expired.")
        if interview_token.form_send.expires_at < timezone.now():
            interview_token.status = "expired"
            interview_token.save()
            raise PermissionDenied("This invitation link has expired.")

        serializer = ResponseSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        answers_data = serializer.validated_data["answers"]

        version = interview_token.form_send.form_version
        questions = {str(q.id): q for q in version.questions.all()}

        # Validate required questions
        for q_id, question in questions.items():
            if (
                question.is_required
                and q_id in answers_data
                and not answers_data[q_id].strip()
            ):
                raise ValidationError(
                    {"answers": f"Question '{question.title}' is required."}
                )

        with transaction.atomic():
            response = Response.objects.create(
                interview_token=interview_token,
                response_data=answers_data,
            )
            for q_id, value in answers_data.items():
                if q_id in questions:
                    Answer.objects.create(
                        response=response,
                        question=questions[q_id],
                        value=value,
                    )

            interview_token.status = "completed"
            interview_token.completed_at = timezone.now()
            interview_token.save()

            # Durable manager notification, committed atomically with the
            # response and deduped by response id.
            enqueue(
                "responses.send_manager_notification",
                {
                    "manager_email": version.form.owner.email,
                    "form_title": version.form.title,
                    "interviewee_email": interview_token.email,
                    "submitted_at": response.submitted_at.isoformat(),
                },
                dedupe_key=f"notify:{response.id}",
            )

        transaction.on_commit(lambda: run_due_jobs.delay())

        return DRFResponse(
            {"message": "Response submitted successfully"},
            status=status.HTTP_201_CREATED,
        )


class PublicMyResponseView(APIView):
    """Public endpoint: interviewee views their own submitted response."""

    permission_classes = (AllowAny,)

    def get(self, request, token):
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        try:
            interview_token = IntervieweeToken.objects.select_related(
                "form_send__form_version"
            ).get(token_hash=token_hash)
        except IntervieweeToken.DoesNotExist:
            raise NotFound("Invalid invitation link.")

        if interview_token.status != "completed":
            raise PermissionDenied("No submitted response found.")

        response = (
            interview_token.responses.select_related("interview_token")
            .prefetch_related("answers__question")
            .first()
        )
        if not response:
            raise NotFound("No response data found.")

        return DRFResponse(ResponseDetailSerializer(response).data)


class ResponseListView(generics.ListAPIView):
    """Manager views all responses for a form version."""

    permission_classes = (IsAuthenticated,)
    serializer_class = ResponseSerializer

    def get_queryset(self):
        form_id = self.kwargs["form_id"]
        version_id = self.kwargs["version_id"]

        # Verify ownership
        form = generics.get_object_or_404(
            Form, id=form_id, owner_id=self.request.user.id
        )
        version = generics.get_object_or_404(FormVersion, id=version_id, form=form)

        return (
            Response.objects.filter(interview_token__form_send__form_version=version)
            .select_related("interview_token")
            .prefetch_related("answers__question")
        )


class ResponseDetailView(generics.RetrieveAPIView):
    """Manager views a specific response."""

    permission_classes = (IsAuthenticated,)
    serializer_class = ResponseDetailSerializer
    lookup_field = "id"
    lookup_url_kwarg = "response_id"

    def get_queryset(self):
        form_id = self.kwargs["form_id"]
        version_id = self.kwargs["version_id"]

        form = generics.get_object_or_404(
            Form, id=form_id, owner_id=self.request.user.id
        )
        version = generics.get_object_or_404(FormVersion, id=version_id, form=form)

        return (
            Response.objects.filter(interview_token__form_send__form_version=version)
            .select_related("interview_token")
            .prefetch_related("answers__question")
        )
