from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class StorageSettings(BaseModel):
    provider: Literal["s3", "gcs"]
    bucket: str
    region: str | None = None
    access_key_id: str | None = None
    secret_access_key: str | None = None
    credentials_json: str | None = None
    public_base_url: str = ""
