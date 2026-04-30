## ADDED Requirements

### Requirement: Admin can view all Meta template configurations
The system SHALL expose `GET /admin/templates/meta` returning the current configuration for all event types (`booking_confirmation`, `booking_cancellation`, `appointment_updated`, `appointment_reminder`, `re_engagement`). Each row SHALL include: `event_type`, `template_name`, `language_code`, `updated_at`, `updated_by`.

#### Scenario: All event type configs returned
- **WHEN** admin calls `GET /admin/templates/meta`
- **THEN** the response contains one entry per event type with the current template name and language code

### Requirement: Admin can update a Meta template config with pre-save validation
The system SHALL expose `PUT /admin/templates/meta/{event_type}` accepting `{ "template_name": str, "language_code": str }`. Before persisting, the system SHALL call the Meta Graph API (`GET /{waba_id}/message_templates?name={template_name}`) to verify the template exists and has `status == "APPROVED"`. Only on a passing validation SHALL the new values be saved to `meta_template_configs`.

#### Scenario: Approved template accepted and saved
- **WHEN** admin updates `booking_confirmation` with a template name that is `APPROVED` in Meta Business Manager
- **THEN** the system saves the new `template_name` and `language_code` and returns HTTP 200 with the updated row

#### Scenario: Non-approved template rejected with 422
- **WHEN** admin attempts to save a template whose Meta status is `PENDING`, `REJECTED`, or `PAUSED`
- **THEN** the system returns HTTP 422 with a message identifying the template name and its actual status, and the DB row is NOT updated

#### Scenario: Non-existent template rejected with 422
- **WHEN** admin attempts to save a template name that does not exist in Meta Business Manager
- **THEN** the system returns HTTP 422 indicating the template was not found, and the DB row is NOT updated

#### Scenario: Validation skipped when waba_id not configured
- **WHEN** `MetaSettings.waba_id` is not set and admin updates a template config
- **THEN** the save proceeds without calling the Meta API, and a warning is written to the application log

#### Scenario: Meta API unavailable returns 422
- **WHEN** the Meta Graph API returns an HTTP error during validation
- **THEN** the system returns HTTP 422 with a message indicating the validation could not be completed, and the DB row is NOT updated

### Requirement: Meta template dispatch uses DB config with settings fallback
When sending a WhatsApp template (confirmation, cancellation, reminder, re-engagement, or update), the system SHALL look up `template_name` and `language_code` from `MetaTemplateConfig` in the DB for the corresponding event type. If no DB row exists for that event type, the system SHALL fall back to the corresponding values in `MetaSettings`.

#### Scenario: DB config used when present
- **WHEN** a `booking_confirmation` template is dispatched and a `meta_template_configs` row exists for that event type
- **THEN** the template name and language code from the DB row are used in the Meta API call

#### Scenario: Settings fallback used when no DB config
- **WHEN** no row exists in `meta_template_configs` for `re_engagement`
- **THEN** the template name from `MetaSettings.template_re_engagement` and `MetaSettings.template_language_code` are used

### Requirement: All Meta template config endpoints require admin role
Every endpoint under `/admin/templates/meta` SHALL return HTTP 403 for authenticated non-admin users and HTTP 401 for unauthenticated requests.

#### Scenario: Staff user blocked
- **WHEN** a user with `role=staff` calls `PUT /admin/templates/meta/booking_confirmation`
- **THEN** the system returns HTTP 403
