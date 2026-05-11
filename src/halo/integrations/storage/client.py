from __future__ import annotations

import os
from dataclasses import dataclass

from halo.integrations.storage.settings import StorageSettings

from halo.integrations.storage.exceptions import StorageClientError


@dataclass
class StorageClient:
    settings: StorageSettings

    async def upload_file(self, key: str, data: bytes, content_type: str) -> str:
        if self.settings.provider == "s3":
            return await self._upload_s3(key, data, content_type)
        elif self.settings.provider == "gcs":
            return await self._upload_gcs(key, data, content_type)
        raise StorageClientError(f"Unsupported provider: {self.settings.provider}")

    async def _upload_s3(self, key: str, data: bytes, content_type: str) -> str:
        try:
            import aioboto3
        except ImportError:
            raise StorageClientError(
                "aioboto3 is required for S3 storage. Install with: pip install aioboto3"
            ) from None

        session = aioboto3.Session(
            aws_access_key_id=self.settings.access_key_id,
            aws_secret_access_key=self.settings.secret_access_key,
            region_name=self.settings.region,
        )
        async with session.client("s3") as s3:
            await s3.put_object(
                Bucket=self.settings.bucket,
                Key=key,
                Body=data,
                ContentType=content_type,
            )

        if self.settings.public_base_url:
            return f"{self.settings.public_base_url.rstrip('/')}/{key}"
        region_part = f"-{self.settings.region}" if self.settings.region else ""
        return f"https://{self.settings.bucket}.s3{region_part}.amazonaws.com/{key}"

    async def _upload_gcs(self, key: str, data: bytes, content_type: str) -> str:
        normalized = os.path.normpath(key)
        if normalized != key or normalized.startswith(".."):
            raise StorageClientError(f"Invalid key: {key}")
        try:
            from google.cloud import storage
        except ImportError:
            raise StorageClientError(
                "google-cloud-storage is required for GCS storage. "
                "Install with: pip install google-cloud-storage"
            ) from None

        import json

        if self.settings.credentials_json:
            credentials_info = json.loads(self.settings.credentials_json)
            client = storage.Client.from_service_account_info(credentials_info)
        else:
            client = storage.Client()

        bucket = client.bucket(self.settings.bucket)
        blob = bucket.blob(key)
        blob.upload_from_string(data, content_type=content_type)

        if self.settings.public_base_url:
            return f"{self.settings.public_base_url.rstrip('/')}/{key}"
        return f"https://storage.googleapis.com/{self.settings.bucket}/{key}"
