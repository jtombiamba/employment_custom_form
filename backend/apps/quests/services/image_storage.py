"""Handwriting image storage helpers (opt-in, GDPR-gated).

Photos are only written when ``settings.STORE_HANDWRITING_IMAGES`` is enabled;
the write itself is best-effort and never fails the answer request.
"""

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages


def _ensure_bucket() -> None:
    """Create the S3/RustFS bucket if it does not exist yet (idempotent).

    No-op for file-system storage (tests).
    """
    from botocore.exceptions import ClientError

    storage = storages["handwriting"]
    if not hasattr(storage, "connection"):
        return
    try:
        storage.connection.create_bucket(Bucket=storage.bucket_name)
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code not in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
            raise


def store_handwriting_image(key: str, data: bytes) -> str:
    """Store handwriting image bytes and return the object key."""
    _ensure_bucket()
    return storages["handwriting"].save(key, ContentFile(data))


def handwriting_url(key: str) -> str:
    """Return the public URL for a stored handwriting image key."""
    cdn = getattr(settings, "MEDIA_CDN_URL", "")
    if cdn:
        return f"{cdn.rstrip('/')}/{key}"
    return storages["handwriting"].url(key)
