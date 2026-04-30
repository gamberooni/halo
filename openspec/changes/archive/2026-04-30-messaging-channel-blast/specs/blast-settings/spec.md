## ADDED Requirements

### Requirement: MetaSettings exposes configurable rate limits for blast dispatch
The system SHALL add the following fields to `MetaSettings` in `src/booking_agent/integrations/meta/settings.py`:

```python
blast_messages_per_second: float = 20.0
whatsapp_burst_limit: int = 80
messenger_burst_limit: int = 200
instagram_burst_limit: int = 200
whatsapp_template_daily_limit: int = 1000
```

`blast_messages_per_second` is the operative field: the dispatch loop sleeps `1.0 / blast_messages_per_second` seconds between sends. The `*_burst_limit` fields are informational — they document the known Meta API ceilings and MAY be used in future to auto-cap `blast_messages_per_second` if set above the platform limit. `whatsapp_template_daily_limit` is used at compose time to warn staff if the estimated recipient count approaches the per-phone-number daily cap.

These fields SHALL be configurable via environment variables using the standard `BOOKING_AGENT__META__` prefix:
```
BOOKING_AGENT__META__BLAST_MESSAGES_PER_SECOND=40
BOOKING_AGENT__META__WHATSAPP_TEMPLATE_DAILY_LIMIT=2000
```

#### Scenario: Dispatch sleep derived from blast_messages_per_second
- **WHEN** `settings.meta.blast_messages_per_second = 10.0`
- **THEN** the dispatch loop sleeps `0.1s` between each recipient send (not the hardcoded `0.05s`)

#### Scenario: Default rate is 20 msg/s
- **WHEN** `BOOKING_AGENT__META__BLAST_MESSAGES_PER_SECOND` is not set
- **THEN** `settings.meta.blast_messages_per_second` defaults to `20.0`

#### Scenario: Compose-time warning when recipient count approaches daily limit
- **WHEN** the estimated recipient count for a WhatsApp blast is >= 80% of `whatsapp_template_daily_limit`
- **THEN** `BlastService.create_blast()` includes a warning string in the returned warnings list: "Recipient count (N) approaches WhatsApp template daily limit (M)"

### Requirement: StorageSettings configures the S3/GCS media storage backend
The system SHALL define `StorageSettings(BaseModel)` in `src/booking_agent/integrations/storage/settings.py`:

```python
class StorageSettings(BaseModel):
    provider: Literal["s3", "gcs"]
    bucket: str
    region: str | None = None                   # required for S3
    access_key_id: str | None = None             # S3 access key; None = use IAM role
    secret_access_key: str | None = None         # S3 secret
    credentials_json: str | None = None          # GCS service account JSON string
    public_base_url: str                         # e.g. "https://cdn.example.com" or S3 bucket URL
```

`storage: StorageSettings | None = None` SHALL be added to the root `Settings` class. If `settings.storage` is `None`, any feature requiring media upload (`POST /blasts/media`) SHALL return 503.

Configuration is via the `BOOKING_AGENT__STORAGE__` prefix:
```
BOOKING_AGENT__STORAGE__PROVIDER=s3
BOOKING_AGENT__STORAGE__BUCKET=my-blasts-bucket
BOOKING_AGENT__STORAGE__REGION=ap-southeast-1
BOOKING_AGENT__STORAGE__ACCESS_KEY_ID=AKIA...
BOOKING_AGENT__STORAGE__SECRET_ACCESS_KEY=...
BOOKING_AGENT__STORAGE__PUBLIC_BASE_URL=https://my-blasts-bucket.s3.ap-southeast-1.amazonaws.com
```

For GCS:
```
BOOKING_AGENT__STORAGE__PROVIDER=gcs
BOOKING_AGENT__STORAGE__BUCKET=my-blasts-bucket
BOOKING_AGENT__STORAGE__CREDENTIALS_JSON={"type":"service_account",...}
BOOKING_AGENT__STORAGE__PUBLIC_BASE_URL=https://storage.googleapis.com/my-blasts-bucket
```

#### Scenario: S3 provider with explicit credentials
- **WHEN** `StorageSettings(provider="s3", bucket="b", region="ap-southeast-1", access_key_id="AK", secret_access_key="SK", public_base_url="https://...")` is created
- **THEN** `StorageClient` initialises an `aioboto3` session with explicit credentials

#### Scenario: S3 provider with IAM role
- **WHEN** `StorageSettings(provider="s3", bucket="b", region="ap-southeast-1", public_base_url="https://...")` is created (no access_key_id)
- **THEN** `StorageClient` initialises `aioboto3` without credentials (uses IAM instance role)

#### Scenario: GCS provider with service account
- **WHEN** `StorageSettings(provider="gcs", bucket="b", credentials_json="{...}", public_base_url="https://...")` is created
- **THEN** `StorageClient` initialises `google-cloud-storage` using the service account JSON

#### Scenario: Feature unavailable when storage not configured
- **WHEN** `settings.storage` is `None`
- **THEN** `POST /blasts/media` returns HTTP 503 with `{"detail": "Storage not configured"}` and the rich media upload UI is hidden in the admin dashboard

### Requirement: StorageClient uploads files and returns public URLs
The system SHALL define `StorageClient(@dataclass)` in `src/booking_agent/integrations/storage/client.py` with method `upload_file(key: str, data: bytes, content_type: str) -> str` that:
1. Uploads `data` to the configured bucket at `key`
2. Sets the object's content type to `content_type`
3. Returns the public URL: `f"{settings.storage.public_base_url}/{key}"`

Files SHALL be stored with public read access (or pre-signed URL if bucket is private — decision deferred to implementation).

#### Scenario: S3 upload returns public URL
- **WHEN** `upload_file("blasts/media/abc.jpg", b"...", "image/jpeg")` is called with S3 provider
- **THEN** the file is uploaded to S3 and `"https://.../blasts/media/abc.jpg"` is returned

#### Scenario: GCS upload returns public URL
- **WHEN** `upload_file("blasts/media/abc.jpg", b"...", "image/jpeg")` is called with GCS provider
- **THEN** the file is uploaded to GCS and `"https://storage.googleapis.com/{bucket}/blasts/media/abc.jpg"` is returned
