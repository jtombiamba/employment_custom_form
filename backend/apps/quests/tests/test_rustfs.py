"""Integration test against a real RustFS (S3-compatible) image.

Run with the RustFS container up (docker compose) or point TEST_RUSTFS_ENDPOINT
at any S3-compatible endpoint. The test is skipped when RustFS is unreachable.

    docker run -d --rm -p 9000:9000 -e RUSTFS_ACCESS_KEY=minioadmin \
        -e RUSTFS_SECRET_KEY=minioadmin rustfs/rustfs:latest
    pytest apps/quests/tests/test_rustfs.py
"""

import os

import boto3
import pytest
from botocore.client import Config

ENDPOINT = os.getenv("TEST_RUSTFS_ENDPOINT", "http://localhost:9000")
ACCESS_KEY = os.getenv("TEST_RUSTFS_ACCESS_KEY", "minioadmin")
SECRET_KEY = os.getenv("TEST_RUSTFS_SECRET_KEY", "minioadmin")
BUCKET = "quests-test-bucket"


def _client():
    return boto3.client(
        "s3",
        endpoint_url=ENDPOINT,
        aws_access_key_id=ACCESS_KEY,
        aws_secret_access_key=SECRET_KEY,
        region_name="us-east-1",
        config=Config(signature_version="s3v4"),
    )


def _is_reachable():
    try:
        _client().list_buckets()
        return True
    except Exception:  # noqa: BLE001
        return False


pytestmark = pytest.mark.skipif(
    not _is_reachable(), reason="RustFS image not reachable"
)


def test_rustfs_upload_download_roundtrip():
    client = _client()
    client.create_bucket(Bucket=BUCKET)

    key = "tts/sample.mp3"
    client.put_object(Bucket=BUCKET, Key=key, Body=b"fake-mp3-bytes")

    obj = client.get_object(Bucket=BUCKET, Key=key)
    assert obj["Body"].read() == b"fake-mp3-bytes"

    names = [
        o["Key"] for o in client.list_objects_v2(Bucket=BUCKET).get("Contents", [])
    ]
    assert key in names

    client.delete_object(Bucket=BUCKET, Key=key)
    client.delete_bucket(Bucket=BUCKET)
