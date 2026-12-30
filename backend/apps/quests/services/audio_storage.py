"""Audio storage helpers for generated TTS narration."""

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages


def ensure_audio_bucket() -> None:
    """Create the S3/RustFS bucket if it does not exist yet (idempotent).

    No-op for file-system storage (tests).
    """
    from botocore.exceptions import ClientError

    storage = storages["audio"]
    if not hasattr(storage, "connection"):
        return
    try:
        storage.connection.create_bucket(Bucket=storage.bucket_name)
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code not in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
            raise


def store_audio(key: str, data: bytes) -> str:
    """Store audio bytes and return the object key."""
    ensure_audio_bucket()
    storage = storages["audio"]
    return storage.save(key, ContentFile(data))


def audio_url(key: str) -> str:
    """Return the public URL for a stored audio key."""
    cdn = getattr(settings, "MEDIA_CDN_URL", "")
    if cdn:
        return f"{cdn.rstrip('/')}/{key}"
    return storages["audio"].url(key)
