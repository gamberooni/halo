## MODIFIED Requirements

### Requirement: Customers view lists customers with chat history link
The customers view SHALL list all customers (active by default, toggle for inactive) in a table with columns: name, email, phone, is_active. Each row SHALL be clickable and open a Sheet side panel showing a customer detail panel. The side panel SHALL contain:

1. **Customer header**: name, email, phone, status badge
2. **AI Insights section** (read-only): each insight category displayed as a labeled row with an icon, separated by generous vertical spacing (`space-y-3` minimum between categories). A "Refresh" button at the top triggers `POST /customers/{id}/insights/refresh` and updates the display.
3. **Staff Notes section** (editable): each note rendered as a distinct bordered card (`rounded-md border p-3`) with the note content, author name, and timestamp. Cards are separated by generous vertical spacing (`space-y-3` minimum). Each card has edit and delete action buttons. An "+ Add Note" button at the bottom opens an inline text input.

The two sections SHALL be visually separated with a horizontal divider. The AI insights section SHALL appear above the staff notes section.

The `notes` column SHALL NOT be displayed in the table.

#### Scenario: Click customer row opens detail panel
- **WHEN** staff clicks a customer row in the table
- **THEN** a Sheet opens showing the customer header, AI insights section, and staff notes section

#### Scenario: AI insights displayed with spacing
- **WHEN** the customer detail panel is open and insights exist
- **THEN** each insight category (visit frequency, preferred services, etc.) is shown as a labeled row with generous vertical spacing between categories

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
