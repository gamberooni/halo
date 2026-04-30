## ADDED Requirements

### Requirement: Blast message_type is extended to support all rich media formats
The system SHALL support the following `message_type` values on `Blast`:

| Value | Description | Supported platforms |
|---|---|---|
| `text` | Free-form text body | Messenger, Instagram (within 24h window) |
| `template` | WhatsApp/Meta approved message template | All platforms |
| `image` | Image attachment with optional caption | All platforms |
| `video` | Video attachment with optional caption | All platforms |
| `document` | File/PDF attachment with filename | All platforms |
| `template_media` | WhatsApp template with an image header component | WhatsApp only |
| `interactive` | Message with quick-reply or URL action buttons | All platforms (format differs per platform) |
| `carousel` | Multi-card generic template | Messenger, Instagram only |

Platform validation SHALL be enforced at `BlastService.create_blast()` — attempting to create a `carousel` blast for WhatsApp SHALL raise a `ValueError`.

#### Scenario: carousel blast for WhatsApp is rejected
- **WHEN** `create_blast(platform=WHATSAPP, message_type="carousel", ...)` is called
- **THEN** a `ValueError("Carousel is not supported on WhatsApp")` is raised

#### Scenario: text blast for WhatsApp is rejected
- **WHEN** `create_blast(platform=WHATSAPP, message_type="text", ...)` is called
- **THEN** a `ValueError("Free-form text is not supported for WhatsApp proactive blasts. Use 'template' instead.")` is raised

### Requirement: MetaClient.send_image sends image attachments across platforms
The system SHALL implement `send_image(platform, recipient_id, media_url_or_id, caption, token, phone_number_id)` on `MetaClient`.

- **WhatsApp**: POST to `/{phone_number_id}/messages` with body `{"messaging_product": "whatsapp", "to": recipient_id, "type": "image", "image": {"id": media_id} or {"link": media_url}, "caption": caption}`
- **Messenger/Instagram**: POST to `/me/messages` with body `{"recipient": {"id": recipient_id}, "message": {"attachment": {"type": "image", "payload": {"url": media_url, "is_reusable": true}}, "text": caption}}`

The method SHALL accept either a `media_id` (if pre-uploaded to Meta) or a `media_url` (public URL). If both are provided, `media_id` takes precedence for WhatsApp; `media_url` takes precedence for Messenger/Instagram. The method SHALL return the `message_id` from the API response.

#### Scenario: WhatsApp image with media_id
- **WHEN** `send_image(platform=WHATSAPP, media_id="mid123", caption="Check this out", ...)` is called
- **THEN** the WhatsApp messages API is called with `"image": {"id": "mid123"}`

#### Scenario: Messenger image with media_url
- **WHEN** `send_image(platform=MESSENGER, media_url="https://...", caption="See our menu", ...)` is called
- **THEN** the Messenger messages API is called with `"attachment": {"type": "image", "payload": {"url": "https://..."}}`

### Requirement: MetaClient.send_video sends video attachments across platforms
The system SHALL implement `send_video(platform, recipient_id, media_url_or_id, caption, token, phone_number_id)` with the same platform-specific routing pattern as `send_image`, using `"type": "video"` for WhatsApp and `"attachment": {"type": "video", ...}` for Messenger/Instagram.

#### Scenario: WhatsApp video with media_id
- **WHEN** `send_video(platform=WHATSAPP, media_id="mid456", ...)` is called
- **THEN** the API is called with `"video": {"id": "mid456"}`

### Requirement: MetaClient.send_document sends file attachments across platforms
The system SHALL implement `send_document(platform, recipient_id, media_url_or_id, filename, token, phone_number_id)`.

- **WhatsApp**: `"type": "document"` with `"filename"` field
- **Messenger/Instagram**: `"attachment": {"type": "file", "payload": {"url": media_url}}`

#### Scenario: WhatsApp document with filename
- **WHEN** `send_document(platform=WHATSAPP, media_id="mid789", filename="menu.pdf", ...)` is called
- **THEN** the API is called with `"document": {"id": "mid789", "filename": "menu.pdf"}`

### Requirement: MetaClient.send_interactive sends button messages across platforms
The system SHALL implement `send_interactive(platform, recipient_id, body_text, buttons, token, phone_number_id)`.

`buttons` is a list of dicts with schema:
```json
{"label": "string", "type": "quick_reply" | "url", "url": "string | null"}
```

**WhatsApp** (up to 3 buttons):
- If `type=quick_reply`: use `interactive.type=button` with `action.buttons[].type="reply"`, `reply.id`, `reply.title`
- If `type=url` (1 CTA only): use `interactive.type=cta_url` with `action.name="cta_url"`, `action.parameters.display_text`, `action.parameters.url`

**Messenger/Instagram** (up to 3 buttons):
- `quick_replies` template with `content_type="text"` items for `quick_reply`
- `buttons` template with `type="web_url"` for `url` type

The method SHALL raise `MetaClientError` if more than 3 buttons are provided for WhatsApp.

#### Scenario: WhatsApp quick-reply buttons
- **WHEN** `send_interactive(platform=WHATSAPP, body_text="Choose:", buttons=[{"label": "Yes", "type": "quick_reply"}, {"label": "No", "type": "quick_reply"}], ...)` is called
- **THEN** the API is called with `interactive.type="button"` and two `action.buttons` entries

#### Scenario: Messenger URL button
- **WHEN** `send_interactive(platform=MESSENGER, buttons=[{"label": "Book Now", "type": "url", "url": "https://..."}], ...)` is called
- **THEN** the Messenger API is called with a `buttons` template containing one web_url button

### Requirement: MetaClient.send_carousel sends multi-card messages for Messenger and Instagram
The system SHALL implement `send_carousel(platform, recipient_id, cards, token)`.

`cards` is a list of dicts with schema:
```json
{
  "image_url": "string",
  "title": "string",
  "subtitle": "string | null",
  "buttons": [{"label": "string", "type": "quick_reply" | "url", "url": "string | null"}]
}
```

The method SHALL build a Messenger/Instagram `generic` template payload with `elements` containing up to 10 cards. It SHALL raise `MetaClientError("Carousel not supported on WhatsApp")` if `platform=WHATSAPP`.

#### Scenario: Messenger carousel with two cards
- **WHEN** `send_carousel(platform=MESSENGER, cards=[{...}, {...}], ...)` is called
- **THEN** the Messenger messages API is called with a `template.type=generic` payload containing two elements

#### Scenario: WhatsApp carousel raises error
- **WHEN** `send_carousel(platform=WHATSAPP, ...)` is called
- **THEN** `MetaClientError("Carousel not supported on WhatsApp")` is raised without making any HTTP call

### Requirement: MetaClient.send_template_media sends WhatsApp templates with image headers
The system SHALL implement `send_template_media(phone_number_id, to, template_name, language_code, media_id, body_variables, token)`.

The method SHALL POST to `/{phone_number_id}/messages` with a template payload containing:
- `components[0]`: `{"type": "header", "parameters": [{"type": "image", "image": {"id": media_id}}]}`
- `components[1]`: `{"type": "body", "parameters": [{"type": "text", "text": v} for v in body_variables]}`

#### Scenario: Template media sends header image with body variables
- **WHEN** `send_template_media(phone_number_id="123", to="+601x", template_name="promo_image", language_code="en_US", media_id="mid123", body_variables=["Jane", "20%"], ...)` is called
- **THEN** the API is called with `components` containing a header image component and a body with two text parameters

### Requirement: MetaClient.upload_media registers files with the Meta media API
The system SHALL implement `upload_media(platform, file_bytes, content_type, token, phone_number_id)`.

- **WhatsApp**: POST to `/{phone_number_id}/media` with `form_data: {"messaging_product": "whatsapp", "file": (filename, file_bytes, content_type)}`; returns the `id` field from the JSON response
- **Messenger/Instagram**: media pre-upload is not required (pass `media_url` directly); this method is a no-op for non-WhatsApp platforms and returns `None`

#### Scenario: WhatsApp media upload returns media_id
- **WHEN** `upload_media(platform=WHATSAPP, file_bytes=b"...", content_type="image/jpeg", phone_number_id="123", ...)` is called
- **THEN** the WhatsApp media upload API is called and the returned `id` string is returned

#### Scenario: Messenger media upload is no-op
- **WHEN** `upload_media(platform=MESSENGER, ...)` is called
- **THEN** `None` is returned without making any HTTP call

### Requirement: Media upload endpoint stores file in S3/GCS then registers with Meta
`POST /blasts/media` SHALL:
1. Accept a multipart form upload with fields: `file` (binary), `platform` (string)
2. Upload the file to S3/GCS via `StorageClient.upload_file(key, data, content_type)` — key is `blasts/media/{uuid}.{ext}`
3. If `platform=WHATSAPP`: call `MetaClient.upload_media(WHATSAPP, file_bytes, content_type, token, phone_number_id)` to get a `media_id`; for other platforms `media_id=None`
4. Return `MediaUploadOut(media_url=<s3_url>, media_id=<meta_id_or_none>, content_type=<mime>)`
5. Return 503 if `settings.storage` is `None`

#### Scenario: Image upload for WhatsApp returns both media_url and media_id
- **WHEN** `POST /blasts/media` is called with a JPEG file and `platform=whatsapp`
- **THEN** the file is stored in S3/GCS and registered with WhatsApp media API; response contains both `media_url` and `media_id`

#### Scenario: Image upload for Messenger returns media_url only
- **WHEN** `POST /blasts/media` is called with a JPEG file and `platform=messenger`
- **THEN** the file is stored in S3/GCS but no Meta media upload is made; response contains `media_url` and `media_id=null`
