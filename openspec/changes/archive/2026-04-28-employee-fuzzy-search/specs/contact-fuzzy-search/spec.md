## ADDED Requirements

### Requirement: Fuzzy search filters employee and customer list views
The admin SPA SHALL include a `fuse.js`-powered fuzzy search bar on the Employees page and the Customers page. Each search bar SHALL appear between the page header and the table. The search SHALL match against `name`, `email`, and `phone` fields with a fuse.js threshold of 0.3. When the search query is empty, all records SHALL be displayed. When a query is entered, only matching records SHALL be shown. Filtering SHALL be entirely client-side against the already-fetched data.

#### Scenario: Search employees by name
- **WHEN** staff types "alice" in the Employees search bar and an employee named "Alice Johnson" exists
- **THEN** only rows matching "Alice Johnson" are displayed in the table

#### Scenario: Search employees by email with typo
- **WHEN** staff types "alce@" in the Employees search bar and an employee with email "alice@example.com" exists
- **THEN** the employee row is displayed due to fuzzy matching

#### Scenario: Search employees by phone
- **WHEN** staff types "0123" in the Employees search bar and an employee with phone "+60123456789" exists
- **THEN** the employee row is displayed

#### Scenario: Empty search shows all records
- **WHEN** the search bar is empty
- **THEN** all employees (or customers) are displayed

#### Scenario: Search customers by name
- **WHEN** staff types "bob" in the Customers search bar and a customer named "Bob Smith" exists
- **THEN** only matching customer rows are displayed

#### Scenario: No matches found
- **WHEN** staff types "xyz123" in the search bar and no records match
- **THEN** the table shows a "No results found" message
