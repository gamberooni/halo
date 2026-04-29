## MODIFIED Requirements

### Requirement: Availability view manages per-employee and global rules
The availability view SHALL show availability rules grouped by employee, with a "Global Rules" group for rules with no employee. An employee selector dropdown at the top of the page filters the visible rules and drives the service checklist in the add-rule form.

The add-rule form SHALL include:
- Employee selector (dropdown of all active employees, plus a "Global" option)
- Day of week selector
- Start time and end time inputs
- Service checklist — shown only when an employee is selected; lists only services assigned to that employee; includes a "Select all / Deselect all" master checkbox

Rules SHALL be displayed in a table grouped by employee name (resolved from employee ID), showing day, time range, and assigned services (as comma-separated names or badges). Global rules SHALL be shown in a separate "Global Rules" group at the bottom.

#### Scenario: Employee selector drives service checklist
- **WHEN** a staff member selects an employee in the add-rule form
- **THEN** the service checklist shows only services assigned to that employee

#### Scenario: No service checklist for global rules
- **WHEN** "Global" is selected as the employee in the add-rule form
- **THEN** the service checklist is hidden and `service_ids` is submitted as `[]`

#### Scenario: Select all services
- **WHEN** the staff member checks the "Select all" master checkbox
- **THEN** all services in the checklist become checked

#### Scenario: Deselect all services
- **WHEN** all services are checked and the master checkbox is unchecked
- **THEN** all services in the checklist become unchecked

#### Scenario: Rules table shows assigned services
- **WHEN** a rule exists with two service associations
- **THEN** both service names are displayed in the rule's row in the table
