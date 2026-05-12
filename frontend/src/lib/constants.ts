/**
 * Shared application-wide constants.
 *
 * Centralising magic numbers and strings here avoids drift when the same
 * value is used across multiple files.
 */

// ---------------------------------------------------------------------------
// Calendar display boundaries (FullCalendar slotMinTime / slotMaxTime)
// ---------------------------------------------------------------------------
export const CALENDAR_SLOT_MIN_TIME = "06:00:00";
export const CALENDAR_SLOT_MAX_TIME = "22:00:00";

// ---------------------------------------------------------------------------
// Date-range sentinels for "fetch everything" queries (e.g. closures)
// ---------------------------------------------------------------------------
export const DATE_RANGE_MIN = "2020-01-01";
export const DATE_RANGE_MAX = "2099-12-31";

// ---------------------------------------------------------------------------
// Fuzzy-search (Fuse.js) defaults
// ---------------------------------------------------------------------------
/** Threshold used across CustomerPage, OutletsPage, EmployeesPage, LiveQueuePage. */
export const FUSE_THRESHOLD = 0.3;
/** Threshold used in CustomerSearchInput (slightly more permissive). */
export const CUSTOMER_SEARCH_THRESHOLD = 0.4;
/** Maximum number of results shown in customer search dropdown. */
export const CUSTOMER_SEARCH_LIMIT = 8;

// ---------------------------------------------------------------------------
// WebSocket status codes
// ---------------------------------------------------------------------------
/** WebSocket close code 1006 — abnormal closure, no close frame received. */
export const WS_CLOSE_CODE_ABNORMAL = 1006;

// ---------------------------------------------------------------------------
// Reconnection delays
// ---------------------------------------------------------------------------
/** SSE reconnect delay in milliseconds (useSSE). */
export const SSE_RECONNECT_DELAY_MS = 5000;
/** WebSocket / polling reconnect delay in milliseconds. */
export const WS_RECONNECT_DELAY_MS = 3000;

// ---------------------------------------------------------------------------
// UI feedback durations
// ---------------------------------------------------------------------------
/** Duration to show "Copied!" feedback before reverting (milliseconds). */
export const COPY_FEEDBACK_DURATION_MS = 2000;

// ---------------------------------------------------------------------------
// Service defaults
// ---------------------------------------------------------------------------
/** Default service duration in minutes (fallback when no service is selected). */
export const DEFAULT_SERVICE_DURATION_MINUTES = 60;

// ---------------------------------------------------------------------------
// Session / storage keys
// ---------------------------------------------------------------------------
/** sessionStorage key for the chat conversation ID. */
export const SESSION_KEY_CONVERSATION_ID = "conversation_id";

// ---------------------------------------------------------------------------
// Time helpers
// ---------------------------------------------------------------------------
/** Milliseconds per minute — used in duration calculations. */
export const MS_PER_MINUTE = 60_000;

// ---------------------------------------------------------------------------
// Polling intervals
// ---------------------------------------------------------------------------
/** Live-queue polling interval in milliseconds. */
export const POLL_INTERVAL_MS = 10_000;

// ---------------------------------------------------------------------------
// Domain-specific sentinel values
// ---------------------------------------------------------------------------
/** Grouping key used for global (non-outlet-specific) availability rules. */
export const GLOBAL_RULE_KEY = "__global__";

// ---------------------------------------------------------------------------
// User roles
// ---------------------------------------------------------------------------
export const ROLE_ADMIN = "admin";
export const ROLE_OUTLET_ADMIN = "outlet_admin";
export const ROLE_STAFF = "staff";

// ---------------------------------------------------------------------------
// Appointment status values
// ---------------------------------------------------------------------------
export const APPOINTMENT_STATUS_CANCELLED = "cancelled";
export const APPOINTMENT_STATUS_PENDING_CONFIRMATION = "pending_confirmation";
export const APPOINTMENT_STATUS_CONFIRMED = "confirmed";

// ---------------------------------------------------------------------------
// UI layout offsets (px)
// ---------------------------------------------------------------------------
/** Height in px of the fixed chrome above the AgendaPanel (header + filters).
 *  Used in `max-h-[calc(100vh-AGENDA_PANEL_OFFSET_PX)]` to keep the panel scrollable. */
export const AGENDA_PANEL_OFFSET_PX = 280;
