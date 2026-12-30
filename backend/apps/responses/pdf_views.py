import hashlib

from django.template.loader import render_to_string
from rest_framework import generics
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response as DRFResponse
from rest_framework.views import APIView
from weasyprint import HTML

from apps.forms.models import Form, FormVersion
from apps.responses.models import IntervieweeToken, Response


def _generate_pdf_html(
    response_obj: Response, form_title: str, version_number: int
) -> str:
    """Render the response as HTML for PDF generation."""
    answers = []
    for answer in response_obj.answers.select_related("question").order_by(
        "question__order_index"
    ):
        answers.append(
            {
                "question_label": answer.question.title
                or f"Question {answer.question.order_index + 1}",
                "value": answer.value,
            }
        )

    return render_to_string(
        "pdf/response_template.html",
        {
            "form_title": form_title,
            "interviewee_email": response_obj.interview_token.email,
            "submitted_at": response_obj.submitted_at.strftime("%Y-%m-%d %H:%M:%S"),
            "version_number": version_number,
            "answers": answers,
        },
    )


def _generate_pdf(pdf_html: str) -> bytes:
    """Generate PDF bytes from HTML using WeasyPrint."""
    return HTML(string=pdf_html).write_pdf()


def _make_filename(form_title: str, email: str) -> str:
    """Create a sanitized filename for the PDF."""
    safe_title = "".join(c if c.isalnum() or c in " _-" else "_" for c in form_title)[
        :50
    ]
    safe_email = email.split("@")[0][:30]
    return f"{safe_title}_{safe_email}.pdf"


class ManagerResponsePDFView(APIView):
    """Manager downloads PDF of a specific response."""

    permission_classes = (IsAuthenticated,)

    def get(self, request, form_id, version_id, response_id):
        form = generics.get_object_or_404(Form, id=form_id, owner_id=request.user.id)
        version = generics.get_object_or_404(FormVersion, id=version_id, form=form)
        response_obj = generics.get_object_or_404(
            Response.objects.select_related("interview_token"),
            id=response_id,
            interview_token__form_send__form_version=version,
        )

        pdf_html = _generate_pdf_html(response_obj, form.title, version.version_number)
        pdf_bytes = _generate_pdf(pdf_html)
        filename = _make_filename(form.title, response_obj.interview_token.email)

        return DRFResponse(
            pdf_bytes,
            content_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )


class PublicResponsePDFView(APIView):
    """Interviewee downloads PDF of their own submitted response."""

    permission_classes = (AllowAny,)

    def get(self, request, token):
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        try:
            interview_token = IntervieweeToken.objects.select_related(
                "form_send__form_version__form"
            ).get(token_hash=token_hash)
        except IntervieweeToken.DoesNotExist:
            raise NotFound("Invalid invitation link.")

        if interview_token.status != "completed":
            raise PermissionDenied("No submitted response found.")

        response_obj = interview_token.responses.select_related(
            "interview_token"
        ).first()
        if not response_obj:
            raise NotFound("No response data found.")

        version = interview_token.form_send.form_version
        pdf_html = _generate_pdf_html(
            response_obj, version.form.title, version.version_number
        )
        pdf_bytes = _generate_pdf(pdf_html)
        filename = _make_filename(version.form.title, interview_token.email)

        return DRFResponse(
            pdf_bytes,
            content_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
