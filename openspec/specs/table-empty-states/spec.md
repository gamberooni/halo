## ADDED Requirements

### Requirement: Data tables show an empty state when the query returns zero results
Every admin page that renders a data table SHALL display an empty state UI when the primary query has resolved successfully and the (possibly filtered) result set has zero items. The empty state SHALL render inside the table container in place of the table rows. The empty state SHALL NOT be shown while loading (skeleton takes precedence).

The empty state layout SHALL consist of:
1. A `lucide-react` icon appropriate to the data type, rendered at a large size (e.g. `size-10`) and muted color
2. A short heading (e.g. "No employees found")
3. A single line of subtext providing context or a hint (e.g. "Try adjusting your search or add a new employee")

The following pages require empty states with the specified copy:

| Page | Icon | Heading | Subtext |
|---|---|---|---|
| Employees | `Users` | No employees found | Try adjusting your search or add a new employee |
| Services | `Briefcase` | No services found | Add a service to get started |
| Customers | `UserCircle` | No customers found | Customers appear here after their first booking or chat |
| Outlets | `Building2` | No outlets found | Add an outlet to get started |
| Closures | `CalendarOff` | No closures scheduled | Add a closure to block off time |
| Users | `ShieldUser` | No users found | Create a user to grant admin access |
| Live Queue | `MessageSquareWarning` | No conversations | All caught up — no active escalations |
| Blasts | `Megaphone` | No blasts yet | Create a blast to message your customers |
| Appointments | `CalendarCheck` | No appointments match | Try adjusting your filters or date range |

#### Scenario: Empty state renders when query is empty
- **WHEN** a page's primary query resolves with zero records and no filters are applied
- **THEN** the table area shows the icon, heading, and subtext empty state — no table rows are rendered

#### Scenario: Empty state renders when filters eliminate all results
- **WHEN** a filter (search text, multi-select, date range) is applied and no records match
- **THEN** the empty state is shown with its hint subtext

#### Scenario: Empty state does not render while loading
- **WHEN** the primary query is still in flight (`isLoading === true`)
- **THEN** the skeleton loading state is shown instead of the empty state

#### Scenario: Empty state disappears when results arrive
- **WHEN** a record is created (e.g. new employee added) and the query refetches
- **THEN** the empty state is replaced by the new table row
