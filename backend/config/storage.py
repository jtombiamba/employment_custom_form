"""Custom storage backends for RustFS/S3 media."""

from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage
from storages.utils import clean_name


class RustFSStorage(S3Boto3Storage):
    """S3 storage that signs browser-facing URLs against a public endpoint.

    The backend talks to RustFS on an internal Docker hostname
    (``RUSTFS_ENDPOINT``), but presigned URLs handed to the browser must use a
    host the browser can resolve (``RUSTFS_PUBLIC_ENDPOINT``). Otherwise the
    browser fails with ``ERR_NAME_NOT_RESOLVED``.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.public_endpoint_url = (
            getattr(settings, "RUSTFS_PUBLIC_ENDPOINT", "") or self.endpoint_url
        )
        self._public_client = None

    def _get_public_client(self):
        if self._public_client is None:
            session = self._create_session()
            self._public_client = session.client(
                "s3",
                region_name=self.region_name,
                use_ssl=self.use_ssl,
                endpoint_url=self.public_endpoint_url,
                config=self.client_config,
                verify=self.verify,
            )
        return self._public_client

    def url(self, name, parameters=None, expire=None, http_method=None):
        if (
            not self.public_endpoint_url
            or self.public_endpoint_url == self.endpoint_url
            or not self.querystring_auth
        ):
            return super().url(
                name, parameters=parameters, expire=expire, http_method=http_method
            )

        name = self._normalize_name(clean_name(name))
        params = parameters.copy() if parameters else {}
        if expire is None:
            expire = self.querystring_expire
        params["Bucket"] = self.bucket.name
        params["Key"] = name
        return self._get_public_client().generate_presigned_url(
            "get_object", Params=params, ExpiresIn=expire, HttpMethod=http_method
        )
