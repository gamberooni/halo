## ADDED Requirements

### Requirement: Admin can create a reply snippet
The system SHALL expose `POST /admin/templates/snippets` accepting `{ "title": str, "category": str, "content": str, "locale": str }`. The `content` field MAY contain `{{placeholder}}` tokens from the supported set: `{{customer_name}}`, `{{service}}`, `{{appointment_time}}`, `{{employee_name}}`, `{{shop_name}}`. Created snippets SHALL default to `is_active=True`.

#### Scenario: Snippet created with placeholder variables
- **WHEN** admin POSTs a snippet with content `"Hi {{customer_name}}, your {{service}} is confirmed."`
- **THEN** the snippet is stored verbatim with the placeholder tokens intact and returned with a generated `id`

#### Scenario: Snippet created without placeholders
- **WHEN** admin POSTs a snippet with plain text content
- **THEN** the snippet is stored and returned normally

### Requirement: Admin can list and filter reply snippets
The system SHALL expose `GET /admin/templates/snippets` supporting optional query parameters `?category=<str>&locale=<str>&is_active=<bool>`. Without filters, only active snippets (`is_active=True`) SHALL be returned by default.

#### Scenario: Unfiltered list returns only active snippets
- **WHEN** admin calls `GET /admin/templates/snippets` with no query params
- **THEN** only snippets with `is_active=True` are returned

#### Scenario: Filter by category and locale
- **WHEN** admin calls `GET /admin/templates/snippets?category=Greetings&locale=ms`
- **THEN** only active snippets matching both `category=Greetings` and `locale=ms` are returned

#### Scenario: Including inactive snippets
- **WHEN** admin calls `GET /admin/templates/snippets?is_active=false`
- **THEN** only inactive snippets are returned

### Requirement: Admin can update a reply snippet
The system SHALL expose `PUT /admin/templates/snippets/{id}` accepting a partial update of any combination of `title`, `category`, `content`, and `locale`. Fields not present in the request body SHALL remain unchanged.

#### Scenario: Partial update preserves unchanged fields
- **WHEN** admin PUTs `{ "title": "New title" }` to an existing snippet
- **THEN** only `title` is updated; `content`, `category`, and `locale` retain their previous values

#### Scenario: Non-existent snippet returns 404
- **WHEN** admin sends `PUT /admin/templates/snippets/nonexistent-id`
- **THEN** the system returns HTTP 404

### Requirement: Admin can soft-delete a reply snippet
The system SHALL expose `DELETE /admin/templates/snippets/{id}` which sets `is_active=False` on the target snippet. The row SHALL NOT be removed from the DB. Subsequent calls to `GET /admin/templates/snippets` without `?is_active=false` SHALL NOT return the deleted snippet.

#### Scenario: Deleted snippet excluded from default list
- **WHEN** admin DELETEs a snippet and then calls `GET /admin/templates/snippets`
- **THEN** the deleted snippet is not present in the response

#### Scenario: Deleted snippet retrievable with is_active=false
- **WHEN** admin DELETEs a snippet and then calls `GET /admin/templates/snippets?is_active=false`
- **THEN** the deleted snippet appears in the response with `is_active=False`

### Requirement: System exposes supported placeholder variable definitions
The system SHALL expose `GET /admin/templates/snippets/variables` returning the list of supported placeholder variable names and a human-readable description of what each resolves to at render time.

#### Scenario: Variables endpoint returns all supported tokens
- **WHEN** admin calls `GET /admin/templates/snippets/variables`
- **THEN** the response lists all five supported variables: `customer_name`, `service`, `appointment_time`, `employee_name`, `shop_name`, each with a description

### Requirement: Reply snippet placeholders are resolved client-side
The system SHALL return snippet `content` with raw `{{placeholder}}` tokens. The backend SHALL NOT resolve placeholders at the list or get endpoint. Placeholder resolution against live conversation data is the responsibility of the calling client.

#### Scenario: Raw tokens returned from list endpoint
- **WHEN** admin fetches a snippet containing `{{customer_name}}`
- **THEN** the response content field contains the literal string `{{customer_name}}`, not a resolved value

### Requirement: All reply snippet endpoints require admin role
Every endpoint under `/admin/templates/snippets` SHALL return HTTP 403 for authenticated non-admin users and HTTP 401 for unauthenticated requests.

#### Scenario: Staff user blocked from snippet management
- **WHEN** a user with `role=staff` calls `POST /admin/templates/snippets`
- **THEN** the system returns HTTP 403
