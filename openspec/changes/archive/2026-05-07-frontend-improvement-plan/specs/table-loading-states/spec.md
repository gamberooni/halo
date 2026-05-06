## ADDED Requirements

### Requirement: Data tables show skeleton rows while the primary query is loading
Every admin page that renders a data table SHALL display a skeleton loading state in place of the table rows when the TanStack Query `isLoading` flag is `true` for the page's primary data query. The skeleton state SHALL render exactly 5 rows of `Skeleton` components matching the approximate height of a real table row (`h-10`). The table header row (column labels) SHALL remain visible during loading so the page structure does not shift.

The affected pages and their primary queries are:
- Employees page — employee list
- Services page — service list
- Customers page — customer list
- Outlets page — outlet list
- Closures page — closure list
- Users page — user list
- Live Queue page — conversation list
- Blasts page — blast list
- Templates page — template/snippet list

#### Scenario: Table shows skeleton on initial load
- **WHEN** an admin page is first navigated to and the data query is in flight
- **THEN** the table header is visible and 5 skeleton rows fill the table body

#### Scenario: Skeleton disappears when data arrives
- **WHEN** the primary query resolves successfully
- **THEN** the skeleton rows are replaced by the actual table data rows

#### Scenario: Skeleton does not render during refetch
- **WHEN** data has been loaded once and TanStack Query performs a background refetch
- **THEN** the existing table rows remain visible (no skeleton flash); `isLoading` is `false` during refetch

### Requirement: Detail sheets show skeleton content while loading
When a Sheet detail panel fetches data after opening (e.g. customer detail, employee edit, appointment edit), the sheet body SHALL display skeleton blocks while the detail query is loading. The sheet title SHALL remain visible. Three to four `Skeleton` blocks SHALL be shown, sized to approximate the form fields or content sections that will appear.

#### Scenario: Sheet body shows skeleton before detail data arrives
- **WHEN** a Sheet is opened and a secondary detail query is in flight
- **THEN** the sheet title is visible and 3–4 skeleton blocks fill the sheet body area

#### Scenario: Skeleton replaced by sheet content
- **WHEN** the detail query resolves
- **THEN** the skeleton blocks are replaced by the actual form fields or detail content
