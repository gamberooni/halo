## ADDED Requirements

### Requirement: Each sidebar navigation item has a Lucide icon
Every navigation link rendered in `AdminLayout`'s sidebar SHALL include a `lucide-react` icon rendered to the left of the label text. The icon SHALL be visually aligned with the label using `flex items-center gap-2`. Icons SHALL NOT have explicit size classes — sizing SHALL be inherited from the component's CSS. The following icon assignments SHALL apply:

| Nav label       | Lucide icon component      |
|-----------------|---------------------------|
| Outlets         | `Building2`               |
| Closures        | `CalendarOff`             |
| Employees       | `Users`                   |
| Services        | `Briefcase`               |
| Customers       | `UserCircle`              |
| Live Queue      | `MessageSquareWarning`    |
| Templates       | `FileText`                |
| Blasts          | `Megaphone`               |
| Users           | `ShieldUser`              |
| Appointments    | `CalendarCheck`           |
| Availability    | `CalendarClock`           |

#### Scenario: Icon renders alongside label
- **WHEN** the admin sidebar is rendered
- **THEN** each nav item shows its assigned Lucide icon to the left of the label text with consistent vertical alignment

#### Scenario: Collapsed sidebar hides labels but shows icons
- **WHEN** the sidebar is collapsed via the toggle button
- **THEN** the sidebar width reduces and nav items are not visible (existing collapse-to-zero-width behavior is preserved)

#### Scenario: Active nav item icon inherits active style
- **WHEN** a nav item is the active route
- **THEN** both the icon and the label text are styled with the active class (`font-medium`, brand color background) — the icon color follows the text color via `currentColor`

### Requirement: The Sign Out control uses a logout icon
The "Sign Out" button at the bottom of the sidebar SHALL include a `LogOut` icon from `lucide-react` to the left of the "Sign Out" label text, matching the same layout pattern as nav items.

#### Scenario: Sign out icon is visible
- **WHEN** the sidebar is rendered and the user is authenticated
- **THEN** the Sign Out control shows a `LogOut` icon followed by the "Sign Out" label
