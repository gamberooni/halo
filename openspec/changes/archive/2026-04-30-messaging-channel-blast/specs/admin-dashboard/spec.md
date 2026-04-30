## ADDED Requirements

### Requirement: Admin dashboard includes a Blasts page with Drafts and History tabs
The system SHALL include a `BlastsPage` in the admin SPA accessible via the nav sidebar. The page SHALL have two tabs: **Drafts** (saved, unsent blasts) and **History** (sent blasts). A "New Blast" button accessible from both tabs opens the Compose panel.

#### Scenario: Blasts page is accessible
- **WHEN** an authenticated staff member navigates to the Blasts nav item
- **THEN** the BlastsPage renders with the Drafts tab active by default

#### Scenario: Drafts tab shows unsent blasts
- **WHEN** the Drafts tab is active
- **THEN** a table shows blasts with `status=draft`, columns: Date, Platform, Message type, Est. Recipients, Actions (Edit / Send / Delete)

#### Scenario: History tab shows sent blasts
- **WHEN** the History tab is active
- **THEN** a table shows sent blasts with columns: Date, Platform, Message type, Recipients, Sent, Delivered, Read, Failed, Skipped, Status badge

### Requirement: Blast compose panel supports all message types and draft saving
The compose panel SHALL include:
- **Platform selector**: radio/tab group for WhatsApp, Messenger, Instagram
- **Message type selector**: tabs for Text / Template / Image / Video / Document / Interactive / Carousel; WhatsApp disables Text and Carousel; Carousel only available for Messenger and Instagram
- **Message body**: textarea (shown for Text)
- **Template selector**: dropdown of template names from `settings.meta` + variable inputs (shown for Template and template_media)
- **Media uploader**: file picker that calls `POST /blasts/media`; shows upload progress, preview thumbnail, and stored URL; shown for Image, Video, Document, template_media
- **Interactive builder**: body text input + button list (add/remove buttons each with label and type: Quick Reply or URL)
- **Carousel builder**: ordered card list (add/remove/reorder); each card has an image uploader, title, subtitle, and up to 3 buttons
- **Recipient builder**: Filter sub-panel (platform-scoped count preview, optional service dropdown, optional date range picker) + Freeform sub-panel (customer name/phone search, add-to-list, selected list with remove; each row shows `preferred_channel` badge and opt-out warning badge if customer is opted out on the selected platform); combined preview shows "N recipients (X opted out, will be skipped)"
- **Save as Draft** button: always enabled when platform is selected; persists blast with `draft=true`
- **Send Now** button: disabled until platform, message content, and at least one non-skipped recipient are set; shows confirmation dialog before submitting

#### Scenario: WhatsApp disables unsupported message types
- **WHEN** staff selects WhatsApp as the platform
- **THEN** the Text and Carousel message type options are disabled; Template is auto-selected

#### Scenario: Carousel only available for Messenger and Instagram
- **WHEN** staff selects Messenger or Instagram
- **THEN** the Carousel message type option is enabled

#### Scenario: Media upload shows preview
- **WHEN** staff selects a file in the media uploader
- **THEN** the file is uploaded via `POST /blasts/media`; on success a thumbnail preview and the stored URL are shown; on failure an error toast is displayed

#### Scenario: Interactive button builder
- **WHEN** staff selects Interactive message type
- **THEN** a body text input and a button list builder are shown; staff can add up to 3 buttons with label and type (Quick Reply / URL)

#### Scenario: Carousel card builder
- **WHEN** staff selects Carousel message type
- **THEN** a card list builder is shown; staff can add up to 10 cards, each with image, title, subtitle, and buttons

#### Scenario: Opt-out badge appears in recipient list
- **WHEN** staff adds a customer to the freeform list who is opted out on the selected platform
- **THEN** an opt-out warning badge appears on that customer's row in the selected list

#### Scenario: Recipient count preview includes skipped count
- **WHEN** the recipient list includes opted-out customers
- **THEN** the preview shows "N recipients (X opted out, will be skipped)"

#### Scenario: Save as Draft persists without sending
- **WHEN** staff clicks Save as Draft
- **THEN** `POST /blasts` is called with `draft=true`; on success the compose panel closes and the new draft appears in the Drafts tab

#### Scenario: Send confirmation dialog shown
- **WHEN** staff clicks Send Now
- **THEN** a confirmation dialog shows "Send to N recipients on [Platform]?" with a summary of the message type and a media thumbnail if applicable; Confirm and Cancel buttons are shown

### Requirement: Draft blasts can be edited and sent from the Drafts tab
Staff SHALL be able to edit any field of a draft blast and send it when ready.

#### Scenario: Edit draft opens compose panel pre-filled
- **WHEN** staff clicks Edit on a draft row
- **THEN** the Compose panel opens with all fields pre-populated from the saved draft

#### Scenario: Send draft from Drafts tab
- **WHEN** staff clicks Send on a draft row (or confirms from the compose panel)
- **THEN** `POST /blasts/{id}/send` is called; on 202 response a success toast is shown and the blast moves to the History tab

#### Scenario: Delete draft
- **WHEN** staff clicks Delete on a draft row and confirms the dialog
- **THEN** the draft is removed from the table

### Requirement: Blast history table shows delivery and engagement analytics
The history table SHALL display columns: Date, Platform, Message type, Recipients, Sent, Delivered, Read, Failed, Skipped, Status badge (colour-coded: draft=grey, pending=yellow, sending=blue, complete=green, failed=red). Clicking a row opens a detail Sheet.

#### Scenario: History table shows blast summary with analytics
- **WHEN** the History tab loads
- **THEN** past blasts are listed with sent/delivered/read/failed/skipped counts and a colour-coded status badge

#### Scenario: Blast detail Sheet shows analytics summary and per-recipient rows
- **WHEN** staff clicks a blast row in History
- **THEN** a Sheet opens showing:
  - An analytics summary bar: Sent N / Delivered N (X%) / Read N (X%) / Failed N / Skipped N
  - A recipient table with columns: Name, Platform ID, Source (filter/manual), Status, Delivery, Read At, Error, Sent At
  - Failed recipients show their error message to aid manual re-blast targeting
  - Skipped recipients show "opted out" as the reason

### Requirement: Customer detail page shows opt-out status per platform
The customer detail Sheet SHALL show a section listing the platforms where the customer is currently opted out of blasts, with a "Clear opt-out" button per platform entry.

#### Scenario: Opted-out platform listed
- **WHEN** a customer is opted out of WhatsApp blasts
- **THEN** the customer detail Sheet shows "WhatsApp blasts: opted out" with a "Clear opt-out" button

#### Scenario: Clear opt-out
- **WHEN** staff clicks "Clear opt-out" for a platform
- **THEN** `DELETE /customers/{id}/opt-out?platform=whatsapp` is called; on 204 the opt-out entry disappears
