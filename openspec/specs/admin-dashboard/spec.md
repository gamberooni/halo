## ADDED Requirements

### Requirement: Admin SPA is a Vite + React + TypeScript project with two entry points
The system SHALL contain a `frontend/` directory at the project root with a single Vite project. `vite.config.ts` SHALL declare two build inputs: `index.html` (admin) and `chat.html` (customer chat). The build output SHALL go to `frontend/dist/`.

### Requirement: Orval generates a typed API client from FastAPI's OpenAPI schema
The system SHALL include `orval.config.ts` that points to `http://localhost:8000/openapi.json`. Running `npm run orval` (or `make orval`) SHALL regenerate `frontend/src/api/generated/` with React Query hooks and TypeScript types for every FastAPI endpoint. FastAPI routes SHALL use `tags=` to control Orval grouping.

#### Scenario: Employee list hook is available
- **WHEN** Orval has been run after seeding the API
- **THEN** `useGetEmployees()` React Query hook is importable from `frontend/src/api/generated/`

### Requirement: Admin layout has a persistent sidebar and top header
The admin SPA SHALL render a sidebar with navigation links to all role-appropriate views. Each navigation link SHALL include a `lucide-react` icon rendered to the left of the label text. A top header SHALL show the current outlet name (when in outlet/staff view). The Live Queue badge SHALL show the count of `pending_human` conversations. A `<Toaster position="bottom-right" />` from `sonner` SHALL be mounted in the layout root and replace any per-page `Toast` state.

The sidebar SHALL render the following nav items with their assigned icons when visible to the current role:

| Nav item | Icon |
|---|---|
| Outlets | `Building2` |
| Closures | `CalendarOff` |
| Employees | `Users` |
| Services | `Briefcase` |
| Customers | `UserCircle` |
| Live Queue | `MessageSquareWarning` |
| Templates | `FileText` |
| Blasts | `Megaphone` |
| Users | `ShieldUser` |
| Appointments | `CalendarCheck` |
| Availability | `CalendarClock` |

The "Sign Out" control SHALL include a `LogOut` icon. All nav item icons SHALL inherit color from the surrounding text via `currentColor` and SHALL NOT have explicit `w-*` / `h-*` size classes.

#### Scenario: Sidebar navigation with icons
- **WHEN** the admin sidebar is rendered
- **THEN** each visible nav item shows its assigned icon to the left of the label text with consistent vertical alignment

#### Scenario: Live Queue badge updates
- **WHEN** an SSE `escalation` event is received
- **THEN** the Live Queue badge increments and a sonner toast notification appears in the bottom-right corner

#### Scenario: Sonner Toaster is mounted once
- **WHEN** `AdminLayout` renders
- **THEN** exactly one `<Toaster />` from `sonner` is present in the DOM; no per-page `Toast` component exists

### Requirement: Employees view supports full CRUD and service assignments
The employees view SHALL list all employees in a table with columns: name, email, phone, is_active, assigned services (pill badges). Inline actions: edit (opens a Sheet), deactivate/reactivate, assign/unassign services via a multi-select dropdown. A fuse.js fuzzy search bar SHALL appear between the page header and the table, filtering employees by name, email, and phone in real-time.

#### Scenario: Search filters employee list
- **WHEN** staff types a query in the Employees search bar
- **THEN** only matching employees are displayed in the table; the search matches against name, email, and phone

#### Scenario: Search coexists with CRUD
- **WHEN** staff searches for an employee and then clicks "Edit"
- **THEN** the edit Sheet opens for that employee and the search state is preserved

### Requirement: Services view supports full CRUD
The services view SHALL list all services in a TanStack Table with columns: name, description, duration. Inline create/edit/delete via Shadcn Dialog.

### Requirement: Customers view lists customers with chat history link
The customers view SHALL list all customers (active by default, toggle for inactive) in a table with columns: name, email, phone, is_active. A fuse.js fuzzy search bar SHALL appear between the page header and the table, filtering customers by name, email, and phone in real-time. Each row SHALL be clickable and open a Sheet side panel showing a customer detail panel. The side panel SHALL contain:

1. **Customer header**: name, email, phone, status badge
2. **AI Insights section** (read-only): each insight category displayed as a labeled row with an icon, separated by generous vertical spacing (`space-y-3` minimum between categories). A "Refresh" button at the top triggers `POST /customers/{id}/insights/refresh` and updates the display.
3. **Staff Notes section** (editable): each note rendered as a distinct bordered card (`rounded-md border p-3`) with the note content, author name, and timestamp. Cards are separated by generous vertical spacing (`space-y-3` minimum). Each card has edit and delete action buttons. An "+ Add Note" button at the bottom opens an inline text input.

The two sections SHALL be visually separated with a horizontal divider. The AI insights section SHALL appear above the staff notes section. The `notes` column SHALL NOT be displayed in the table.

#### Scenario: Search filters customer list
- **WHEN** staff types a query in the Customers search bar
- **THEN** only matching customers are displayed in the table; the search matches against name, email, and phone

#### Scenario: Click customer row opens detail panel
- **WHEN** staff clicks a customer row in the table
- **THEN** a Sheet opens showing the customer header, AI insights section, and staff notes section

#### Scenario: AI insights displayed with spacing
- **WHEN** the customer detail panel is open and insights exist
- **THEN** each insight category is shown as a labeled row with generous vertical spacing between categories

#### Scenario: Refresh insights
- **WHEN** staff clicks the "Refresh" button in the AI insights section
- **THEN** insights are regenerated and the display updates

#### Scenario: Add staff note
- **WHEN** staff clicks "+ Add Note", types text, and submits
- **THEN** a new note card appears in the staff notes section with the staff member as author and current timestamp

#### Scenario: Edit staff note
- **WHEN** staff clicks the edit button on a note card
- **THEN** the note content becomes editable inline; saving updates the note

#### Scenario: Delete staff note
- **WHEN** staff clicks the delete button on a note card
- **THEN** the note is removed after confirmation

#### Scenario: Staff notes displayed as individual cards with spacing
- **WHEN** a customer has multiple staff notes
- **THEN** each note is rendered as a distinct bordered card with clear vertical spacing between cards for easy readability

### Requirement: Appointments view supports manual creation for phone-in bookings
The appointments view SHALL render a FullCalendar monthly/weekly/daily view. Each appointment is shown as a calendar event with title, employee name, and status colour (confirmed = green, cancelled = grey). Clicking an event opens a detail Sheet showing all fields with a cancel action.

Staff SHALL be able to manually create appointments via two entry points:
1. Clicking an empty time slot on the calendar — pre-fills `start_time` in the create form
2. A persistent "New Appointment" button in the page header — opens the form with no pre-fill

The phone-in booking form SHALL include: customer lookup (search by name or email, or create new inline), service selector, employee selector (filtered to employees capable of the selected service), date and time pickers, and an optional notes/title override. On submit, it calls `POST /appointments` (or `SmartBookingService.book()` if service + employee are selected) and refreshes the calendar.

The filter bar SHALL use `MultiSelectFilter` components instead of single-select dropdowns for employees, customers, and services. Filter state SHALL be `Set<string>` per dimension. Filtering SHALL happen client-side against already-fetched appointments — no filter params sent to the API. A "Clear filters" button SHALL reset all three Sets. Appointments with `null` employee/customer/service SHALL be excluded when that dimension's filter has a non-empty selection.

#### Scenario: Phone-in booking — new customer
- **WHEN** a staff member receives a call from a customer not in the system and fills in the form with new customer details, a service, an employee, and a time
- **THEN** the customer is created via `get_or_create`, the appointment is booked, and the event appears on the calendar

#### Scenario: Phone-in booking — returning customer
- **WHEN** a staff member searches by email and selects an existing customer
- **THEN** the existing customer record is used and no duplicate is created

#### Scenario: Conflict detected
- **WHEN** the selected employee already has a confirmed appointment at the chosen time
- **THEN** the form displays a conflict error and does not submit

#### Scenario: Multi-select employee filter
- **WHEN** staff selects 2 employees in the employee filter
- **THEN** only appointments for those 2 employees are shown in the calendar and table

#### Scenario: Combined multi-select filters
- **WHEN** staff selects 2 employees and 1 service
- **THEN** only appointments matching both filters are shown

#### Scenario: Null values excluded when filter active
- **WHEN** staff selects an employee filter and some appointments have no employee assigned
- **THEN** those unassigned appointments are hidden

### Requirement: Availability view manages per-employee and global rules
The availability view SHALL show availability rules grouped by employee name, with a "Global Rules" group for rules with no employee. An employee selector dropdown drives both the visible rules and the service checklist in the add-rule form.

The add-rule form SHALL include:
- Employee selector (active employees + "Global" option)
- Day of week selector
- Start time and end time inputs
- Service checklist — shown only when an employee is selected; lists only services assigned to that employee; includes a "Select all / Deselect all" master checkbox

Clicking a rule's Edit button SHALL open a Sheet panel from the right showing the rule's current values (day, start/end time, service checklist) pre-populated and editable, with a Save button and a Delete Rule button at the bottom. Attempting to save a rule that conflicts with an existing rule SHALL show an inline error message.

#### Scenario: Employee selector drives service checklist
- **WHEN** a staff member selects an employee in the add-rule form
- **THEN** the service checklist shows only services assigned to that employee

#### Scenario: No service checklist for global rules
- **WHEN** "Global" is selected as the employee
- **THEN** the service checklist is hidden and `service_ids` is submitted as `[]`

#### Scenario: Select all services
- **WHEN** the staff member checks the "Select all" master checkbox
- **THEN** all services in the checklist become checked

#### Scenario: Duplicate rule blocked with inline error
- **WHEN** a rule with the same employee, day, start time, and end time already exists
- **THEN** the form shows an inline error and does not add the rule

#### Scenario: Edit rule via sheet
- **WHEN** the staff member clicks Edit on a rule
- **THEN** a Sheet opens from the right with pre-populated fields; Save updates the rule; Delete Rule removes it

### Requirement: Live Queue view shows escalated conversations with handover summaries
The admin SPA SHALL include a Live Queue view listing all conversations with `status=pending_human` or `status=human_active`. The backend SHALL return only matching conversations when `status` filter is provided. Each item is a Card showing:
- **Customer name and email** (fetched from the enriched `ConversationOut`)
- Platform
- Time since escalation
- **Bottleneck** (prominent, coloured highlight): the reason the agent could not resolve
- **Current ask** (prominent): what the customer wants right now
- Expandable section: full `HandoverSummary.full_summary_text`
- "Take over" button (sets `status=human_active`, opens the reply panel)
- "View history" link (opens the full message thread)

When a staff member clicks "Take over", a split panel opens:
- Left: full scrollable message thread (all roles rendered distinctly — customer / assistant / staff)
- Right: text input with send button calling `POST /chat/staff-message`; a "Return to agent" button calling `POST /chat/conversations/{id}/return-to-agent`

The Live Queue subscribes to `GET /admin/notifications` SSE on mount. New escalation events add a card to the top of the queue without a page reload.

#### Scenario: Customer name shown instead of ID
- **WHEN** a pending conversation is displayed in the Live Queue
- **THEN** the card shows the customer name and email, not the truncated customer ID

#### Scenario: Status filter limits backend response
- **WHEN** the Live Queue fetches `GET /chat/conversations?status=pending_human,human_active`
- **THEN** only conversations with those statuses are returned (not all conversations)

#### Scenario: Staff reply delivered in real time
- **WHEN** a staff member sends a reply in the split panel
- **THEN** the customer sees the message immediately in their chat UI

#### Scenario: Return to agent
- **WHEN** the staff member clicks "Return to agent"
- **THEN** the conversation is removed from the Live Queue and the next customer message is handled by the booking agent

### Requirement: Chat history view lists all conversations with status
The chat history view SHALL list all conversations in a table with columns: customer name, customer email (secondary gray text), platform, status (badge: active/pending/human/resolved), last updated. Clicking a row opens a read-only message thread panel showing the full conversation, with customer, assistant, and staff messages visually distinguished by role.

A fuse.js fuzzy search bar SHALL appear between the page header and the table, filtering conversations by `customer_name`, `customer_email`, and `customer_phone`. Platform and status filtering are handled separately via the status filter tabs.

Status filter tabs SHALL appear between the search bar and the table: All / Active / Pending / In Progress / Resolved. Only one tab is active at a time. The active tab and the search query SHALL be applied together (intersection).

#### Scenario: Search by customer email
- **WHEN** staff types "john@" in the chat history search bar
- **THEN** only conversations with a customer email containing "john@" are shown

#### Scenario: Status tab filters conversations
- **WHEN** staff clicks the "Pending" tab
- **THEN** only conversations with status `pending_human` are shown

#### Scenario: Search and status tab combined
- **WHEN** staff clicks the "Active" tab and types "alice" in the search bar
- **THEN** only active conversations with a customer name/email/phone matching "alice" are shown

#### Scenario: Customer email shown in table
- **WHEN** the chat history table is rendered
- **THEN** each row shows the customer name prominently with the customer email displayed below it in smaller gray text

### Requirement: Admin dashboard requires authentication
All admin views SHALL redirect to `/admin/login` if no valid access token is present in memory. The login page has email + password fields. On successful login, the access token is stored in React state (not localStorage) and included in all API requests via React Query's default headers.

#### Scenario: Unauthenticated access redirected
- **WHEN** a user navigates to `/admin/employees` without a valid token
- **THEN** they are redirected to `/admin/login`

#### Scenario: Token expiry redirects to login
- **WHEN** an API call returns 401 (expired token)
- **THEN** React Query's global error handler redirects to `/admin/login`

### Requirement: Customer insights panel shows preferred channel badge
The customer detail Sheet in the admin SPA SHALL display a **Preferred Channel** row in the insights section. The row SHALL show:
- A platform badge (WhatsApp / Messenger / Instagram) when `preferred_channel` is set, or "Not set" when `null`
- A "(manual)" label when `preferred_channel_manual=true`
- An **Edit** icon that opens an inline dropdown to change the preferred channel (options: WhatsApp, Messenger, Instagram, Clear)
- When "Clear" is selected, `PATCH /customers/{id}` is called with `clear_preferred_channel=true`
- When a platform is selected, `PATCH /customers/{id}` is called with `preferred_channel=<platform>`

#### Scenario: Badge shows auto-detected channel
- **WHEN** a customer has `preferred_channel=whatsapp` and `preferred_channel_manual=false`
- **THEN** a WhatsApp badge is shown without the "(manual)" label

#### Scenario: Badge shows manual channel with label
- **WHEN** a customer has `preferred_channel=instagram` and `preferred_channel_manual=true`
- **THEN** an Instagram badge is shown with "(manual)" label

#### Scenario: Clear resets to auto-detect
- **WHEN** staff selects "Clear" from the preferred channel dropdown
- **THEN** `PATCH /customers/{id}` is called with `clear_preferred_channel=true` and the badge updates to "Not set"

---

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
