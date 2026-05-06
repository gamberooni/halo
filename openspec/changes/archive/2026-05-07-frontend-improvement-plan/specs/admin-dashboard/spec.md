## MODIFIED Requirements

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
