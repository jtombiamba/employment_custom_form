"""Domain exceptions for the public quest play flow, each with an error code.

Views translate these into HTTP responses carrying a machine-readable ``code``
so the frontend can react without parsing French message strings.
"""


class PublicQuestError(Exception):
    """Base user-facing error with an HTTP status and an API error code."""

    code = "PUBLIC_QUEST_ERROR"
    status_code = 400

    def __init__(
        self,
        detail: str,
        *,
        code: str | None = None,
        status_code: int | None = None,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code


class ImageRequiredError(PublicQuestError):
    code = "IMAGE_REQUIRED"
    status_code = 400


class ImageTooLargeError(PublicQuestError):
    code = "IMAGE_TOO_LARGE"
    status_code = 413
