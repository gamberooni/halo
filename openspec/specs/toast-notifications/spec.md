## ADDED Requirements

### Requirement: sonner is the sole toast notification system in the admin SPA
The admin SPA SHALL use `sonner` for all toast notifications. A single `<Toaster position="bottom-right" />` component SHALL be mounted once inside `AdminLayout`, making it available to all admin, outlet, and staff views. The `toast()` function from `sonner` SHALL be called directly at notification sites. No other toast component or manual `useState` toast pattern SHALL remain in the codebase after this change.

#### Scenario: Toast appears bottom-right
- **WHEN** `toast("Message")` is called from any page component
- **THEN** a toast notification appears in the bottom-right corner of the viewport

#### Scenario: Toast auto-dismisses
- **WHEN** a toast is shown
- **THEN** it automatically dismisses after the sonner default timeout (~4 seconds) without requiring user interaction

#### Scenario: Multiple toasts stack
- **WHEN** multiple `toast()` calls are made in quick succession
- **THEN** toasts stack visually and each dismisses independently

### Requirement: Escalation SSE events trigger a named toast
When the `useSSE` hook receives an escalation event, it SHALL call `toast("New escalation: <conversation preview>", { id: "escalation" })` with a stable toast ID so that rapid successive escalation events replace rather than stack the escalation toast.

#### Scenario: Escalation toast deduplicates
- **WHEN** two SSE escalation events arrive within a short interval
- **THEN** only one escalation toast is visible at a time (the newer replaces the older)

#### Scenario: Escalation toast does not stack with operation toasts
- **WHEN** an escalation toast and a CRUD success toast both fire
- **THEN** both are visible simultaneously as separate stacked items

### Requirement: All manual toast state is removed from page components
No page component SHALL contain `const [toast, setToast] = useState<string | null>(null)` or render the old `<Toast message={...} onDismiss={...} />` component. All success and error feedback in page components SHALL use `toast()` or `toast.error()` from `sonner`.

#### Scenario: CRUD success uses sonner
- **WHEN** a page component successfully creates, updates, or deletes a record
- **THEN** `toast("Employee saved")` (or equivalent) is called and a sonner toast appears

#### Scenario: Error feedback uses sonner
- **WHEN** an API call fails in a page component
- **THEN** `toast.error("Failed to save")` (or equivalent) is called and a sonner error toast appears
