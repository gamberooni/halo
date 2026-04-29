## ADDED Requirements

### Requirement: MultiSelectFilter component provides checkbox-based filtering with inline search
The admin SPA SHALL include a `MultiSelectFilter` dropdown component that displays a trigger button showing the filter label and selected count (e.g. "Employees (2)"). When opened, the dropdown SHALL contain: (1) a text input for filtering the checkbox list by name using case-insensitive `includes()` match, (2) a "Select all" / "Deselect all" toggle checkbox that selects or deselects all currently visible items, and (3) a scrollable list of checkboxes (max height ~12rem, overflow-y-auto). The toggle checkbox label SHALL read "Select all" when not all visible items are checked, and "Deselect all" when all visible items are checked. Clicking outside the dropdown SHALL close it.

#### Scenario: Select individual items
- **WHEN** staff opens the employee filter and checks "Alice" and "Bob"
- **THEN** the trigger button shows "Employees (2)" and only appointments for Alice and Bob are visible

#### Scenario: Search narrows the checkbox list
- **WHEN** staff opens the customer filter and types "john" in the search input
- **THEN** only customers whose names contain "john" appear in the checkbox list

#### Scenario: Select all toggles visible items
- **WHEN** staff opens the service filter and checks "Select all"
- **THEN** all currently visible (search-filtered) services become checked

#### Scenario: Deselect all clears visible items
- **WHEN** all items are checked and staff clicks "Deselect all"
- **THEN** all currently visible items are unchecked and the trigger shows "Services (0)"

#### Scenario: Click outside closes dropdown
- **WHEN** the dropdown is open and staff clicks outside it
- **THEN** the dropdown closes and the selected state is preserved

#### Scenario: Empty selection shows all records
- **WHEN** no items are selected in a filter
- **THEN** that filter dimension is not applied — all appointments are shown for that dimension

#### Scenario: Combined filters intersect
- **WHEN** staff selects 2 employees and 1 service
- **THEN** only appointments matching both the selected employees AND the selected service are shown
