## MODIFIED Requirements

### Requirement: Employees view supports full CRUD and service assignments
The employees view SHALL list all employees in a table with columns: name, email, phone, is_active, assigned services (pill badges). Inline actions: edit (opens a Sheet), deactivate/reactivate, assign/unassign services via a multi-select dropdown. A fuse.js fuzzy search bar SHALL appear between the page header and the table, filtering employees by name, email, and phone in real-time.

#### Scenario: Search filters employee list
- **WHEN** staff types a query in the Employees search bar
- **THEN** only matching employees are displayed in the table; the search matches against name, email, and phone

#### Scenario: Search coexists with CRUD
- **WHEN** staff searches for an employee and then clicks "Edit"
- **THEN** the edit Sheet opens for that employee and the search state is preserved

### Requirement: Customers view lists customers with chat history link
The customers view SHALL list all customers (active by default, toggle for inactive) in a table with columns: name, email, phone, is_active. Each row has a link to the customer's conversation history. A fuse.js fuzzy search bar SHALL appear between the page header and the table, filtering customers by name, email, and phone in real-time.

#### Scenario: Search filters customer list
- **WHEN** staff types a query in the Customers search bar
- **THEN** only matching customers are displayed in the table; the search matches against name, email, and phone
