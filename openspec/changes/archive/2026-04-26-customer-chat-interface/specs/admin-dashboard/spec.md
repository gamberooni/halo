## ADDED Requirements

### Requirement: Admin SPA is a Vite + React + TypeScript project with two entry points
The system SHALL contain a `frontend/` directory at the project root with a single Vite project. `vite.config.ts` SHALL declare two build inputs: `index.html` (admin) and `chat.html` (customer chat). The build output SHALL go to `frontend/dist/`.

### Requirement: Orval generates a typed API client from FastAPI's OpenAPI schema
The system SHALL include `orval.config.ts` that points to `http://localhost:8000/openapi.json`. Running `npm run orval` (or `make orval`) SHALL regenerate `frontend/src/api/generated/` with React Query hooks and TypeScript types for every FastAPI endpoint. FastAPI routes SHALL use `tags=` to control Orval grouping.

#### Scenario: Employee list hook is available
- **WHEN** Orval has been run after seeding the API
- **THEN** `useGetEmployees()` React Query hook is importable from `frontend/src/api/generated/`

### Requirement: Admin layout has a persistent sidebar and top header
The admin SPA SHALL render a sidebar with navigation links to: Dashboard, Employees, Services, Customers, Appointments, Availability, Live Queue, Chat History. A top header SHALL show the current user's name, a logout button, and a Live Queue badge showing the count of `pending_human` conversations.

#### Scenario: Sidebar navigation
- **WHEN** the admin clicks "Employees" in the sidebar
- **THEN** the main content area renders the employees list view

#### Scenario: Live Queue badge updates
- **WHEN** an SSE `escalation` event is received
- **THEN** the Live Queue badge increments and a toast notification appears

### Requirement: Employees view supports full CRUD and service assignments
The employees view SHALL list all employees in a TanStack Table with columns: name, email, phone, is_active, assigned services (pill badges). Inline actions: edit (opens a Shadcn Sheet), deactivate/reactivate, assign/unassign services via a multi-select dropdown.

### Requirement: Services view supports full CRUD
The services view SHALL list all services in a TanStack Table with columns: name, description, duration. Inline create/edit/delete via Shadcn Dialog.

### Requirement: Customers view lists customers with chat history link
The customers view SHALL list all customers (active by default, toggle for inactive) in a TanStack Table with columns: name, email, phone, notes, is_active. Each row has a link to the customer's conversation history.

### Requirement: Appointments view supports manual creation for phone-in bookings
The appointments view SHALL render a FullCalendar monthly/weekly/daily view. Each appointment is shown as a calendar event with title, employee name, and status colour (confirmed = green, cancelled = grey). Clicking an event opens a detail Sheet showing all fields with a cancel action.

Staff SHALL be able to manually create appointments via two entry points:
1. Clicking an empty time slot on the calendar — pre-fills `start_time` in the create form
2. A persistent "New Appointment" button in the page header — opens the form with no pre-fill

The phone-in booking form SHALL include: customer lookup (search by name or email, or create new inline), service selector, employee selector (filtered to employees capable of the selected service), date and time pickers, and an optional notes/title override. On submit, it calls `POST /appointments` (or `SmartBookingService.book()` if service + employee are selected) and refreshes the calendar.

#### Scenario: Phone-in booking — new customer
- **WHEN** a staff member receives a call from a customer not in the system and fills in the form with new customer details, a service, an employee, and a time
- **THEN** the customer is created via `get_or_create`, the appointment is booked, and the event appears on the calendar

#### Scenario: Phone-in booking — returning customer
- **WHEN** a staff member searches by email and selects an existing customer
- **THEN** the existing customer record is used and no duplicate is created

#### Scenario: Conflict detected
- **WHEN** the selected employee already has a confirmed appointment at the chosen time
- **THEN** the form displays a conflict error and does not submit

### Requirement: Availability view manages per-employee and global rules
The availability view SHALL show a list of all availability rules grouped by employee (and a "Global" group). Rules can be added/deleted per employee via a form. The employee selector is a searchable dropdown.

### Requirement: Live Queue view shows escalated conversations with handover summaries
The admin SPA SHALL include a Live Queue view listing all conversations with `status=pending_human` or `status=human_active`. Each item is a Shadcn Card showing:
- Customer name and platform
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

#### Scenario: Handover summary displayed
- **WHEN** a staff member opens the Live Queue and a pending conversation exists
- **THEN** the card shows the bottleneck and current ask from `HandoverSummary` prominently

#### Scenario: Staff reply delivered in real time
- **WHEN** a staff member sends a reply in the split panel
- **THEN** the customer sees the message immediately in their chat UI

#### Scenario: Return to agent
- **WHEN** the staff member clicks "Return to agent"
- **THEN** the conversation is removed from the Live Queue and the next customer message is handled by the booking agent

### Requirement: Chat history view lists all conversations with status
The chat history view SHALL list all conversations in a TanStack Table with columns: customer name, platform, status (badge: active/pending/human/resolved), created_at, message count. Clicking a row opens a read-only message thread panel showing the full conversation, with customer, assistant, and staff messages visually distinguished by role.

### Requirement: Admin dashboard requires authentication
All admin views SHALL redirect to `/admin/login` if no valid access token is present in memory. The login page has email + password fields. On successful login, the access token is stored in React state (not localStorage) and included in all API requests via React Query's default headers.

#### Scenario: Unauthenticated access redirected
- **WHEN** a user navigates to `/admin/employees` without a valid token
- **THEN** they are redirected to `/admin/login`

#### Scenario: Token expiry redirects to login
- **WHEN** an API call returns 401 (expired token)
- **THEN** React Query's global error handler redirects to `/admin/login`
