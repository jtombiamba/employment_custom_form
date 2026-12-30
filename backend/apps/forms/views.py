from django.db import models
from django.db.models import Count
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.forms.models import Form, FormVersion, Question
from apps.forms.permissions import IsFormOwner, IsVersionDraftOrOwner
from apps.forms.serializers import (
    FormCreateSerializer,
    FormSerializer,
    FormUpdateSerializer,
    FormVersionCreateSerializer,
    FormVersionSerializer,
    QuestionReorderSerializer,
    QuestionSerializer,
    QuestionWriteSerializer,
)


class FormListCreateView(generics.ListCreateAPIView):
    permission_classes = (IsAuthenticated,)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return FormCreateSerializer
        return FormSerializer

    def get_queryset(self):
        return (
            Form.objects.filter(
                owner_id=self.request.user.id,
                is_archived=False,
            )
            .annotate(versions_count=Count("versions"))
            .prefetch_related("versions__questions__choices")
        )


class FormDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (IsAuthenticated, IsFormOwner)
    serializer_class = FormSerializer
    lookup_field = "id"
    lookup_url_kwarg = "id"

    def get_queryset(self):
        return (
            Form.objects.filter(owner_id=self.request.user.id)
            .annotate(versions_count=Count("versions"))
            .prefetch_related("versions__questions__choices")
        )

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return FormUpdateSerializer
        return FormSerializer

    def perform_destroy(self, instance):
        instance.is_archived = True
        instance.save()


class FormVersionListView(generics.ListAPIView):
    permission_classes = (IsAuthenticated, IsFormOwner)
    serializer_class = FormVersionSerializer

    def get_queryset(self):
        return FormVersion.objects.filter(
            form_id=self.kwargs["form_id"]
        ).prefetch_related("questions__choices")


class FormVersionCreateView(APIView):
    permission_classes = (IsAuthenticated, IsFormOwner)

    def post(self, request, form_id):
        form = generics.get_object_or_404(Form, id=form_id, owner_id=request.user.id)
        version = FormVersion.objects.create(form=form)
        serializer = FormVersionCreateSerializer(version)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class FormVersionDetailView(generics.RetrieveAPIView):
    permission_classes = (IsAuthenticated, IsFormOwner)
    serializer_class = FormVersionSerializer
    lookup_field = "id"
    lookup_url_kwarg = "version_id"

    def get_queryset(self):
        return (
            FormVersion.objects.filter(form_id=self.kwargs["form_id"])
            .select_related("form")
            .prefetch_related("questions__choices")
        )


class FormVersionValidateView(APIView):
    permission_classes = (IsAuthenticated, IsFormOwner, IsVersionDraftOrOwner)

    def post(self, request, form_id, version_id):
        version = generics.get_object_or_404(
            FormVersion.objects.prefetch_related("questions__choices"),
            id=version_id,
            form_id=form_id,
        )
        if version.status != "draft":
            raise PermissionDenied("Only draft versions can be validated.")

        # Build schema snapshot
        questions = version.questions.all()
        snapshot = {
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
            ]
        }

        version.schema_snapshot = snapshot
        version.status = "validated"
        version.validated_at = timezone.now()
        version.save()

        return Response(FormVersionSerializer(version).data, status=status.HTTP_200_OK)


class FormVersionUnvalidateView(APIView):
    """Revert a validated version back to draft so it can be edited again."""

    permission_classes = (IsAuthenticated, IsFormOwner, IsVersionDraftOrOwner)

    def post(self, request, form_id, version_id):
        version = generics.get_object_or_404(
            FormVersion.objects.prefetch_related("questions__choices"),
            id=version_id,
            form_id=form_id,
        )
        if version.status == "published":
            raise PermissionDenied("Published versions cannot be reopened.")
        if version.status != "validated":
            raise PermissionDenied("Only validated versions can be reopened.")

        version.status = "draft"
        version.validated_at = None
        version.schema_snapshot = None
        version.save()

        return Response(FormVersionSerializer(version).data, status=status.HTTP_200_OK)


class QuestionListCreateView(generics.ListCreateAPIView):
    permission_classes = (IsAuthenticated, IsFormOwner, IsVersionDraftOrOwner)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return QuestionWriteSerializer
        return QuestionSerializer

    def get_queryset(self):
        return Question.objects.filter(
            form_version_id=self.kwargs["version_id"]
        ).prefetch_related("choices")

    def perform_create(self, serializer):
        version = generics.get_object_or_404(FormVersion, id=self.kwargs["version_id"])
        if version.status != "draft":
            raise PermissionDenied("Only draft versions can be modified.")
        # Auto-set order_index
        max_order = Question.objects.filter(form_version=version).aggregate(
            max_order=models.Max("order_index")
        )["max_order"]
        serializer.save(form_version=version, order_index=(max_order or 0) + 1)


class QuestionDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (IsAuthenticated, IsFormOwner, IsVersionDraftOrOwner)
    serializer_class = QuestionSerializer
    lookup_field = "id"
    lookup_url_kwarg = "question_id"

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return QuestionWriteSerializer
        return QuestionSerializer

    def get_queryset(self):
        return (
            Question.objects.filter(form_version_id=self.kwargs["version_id"])
            .select_related("form_version__form")
            .prefetch_related("choices")
        )


class QuestionReorderView(APIView):
    permission_classes = (IsAuthenticated, IsFormOwner, IsVersionDraftOrOwner)

    def post(self, request, form_id, version_id):
        version = generics.get_object_or_404(
            FormVersion, id=version_id, form_id=form_id
        )
        if version.status != "draft":
            raise PermissionDenied("Only draft versions can be modified.")
        serializer = QuestionReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        question_ids = serializer.validated_data["question_ids"]
        questions = list(
            Question.objects.filter(
                form_version=version, id__in=question_ids
            ).values_list("id", flat=True)
        )

        # Validate all IDs are present (compare UUIDs consistently)
        if set(questions) != set(question_ids):
            raise ValidationError("Some question IDs are invalid or missing.")

        # Update order
        for idx, q_id in enumerate(question_ids):
            Question.objects.filter(id=q_id).update(order_index=idx)

        return Response({"message": "Questions reordered"}, status=status.HTTP_200_OK)
