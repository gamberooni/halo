## Why

The Employees and Customers admin pages display all records in a flat table with no way to quickly find a specific person. As the list grows, staff must visually scan the entire table to locate an employee or customer by name, email, or phone. Adding a fuzzy search bar to both pages lets staff find records instantly, even with typos or partial matches.

## What Changes

- Add a `fuse.js` dependency to the frontend project
- Add a search input above the Employees table that fuzzy-filters by name, email, and phone
- Add a search input above the Customers table that fuzzy-filters by name, email, and phone
- Filtering is entirely client-side against already-fetched data (no backend changes)

## Capabilities

### New Capabilities
- `contact-fuzzy-search`: Client-side fuzzy search on admin list views (Employees, Customers) filtering by name, email, and phone using fuse.js

### Modified Capabilities
- `admin-dashboard`: Employees and Customers views gain a search bar above their respective tables

## Impact

- **Frontend**: `EmployeesPage.tsx`, `CustomersPage.tsx` — add search state, fuse.js filtering, search input UI
- **Frontend dependency**: `fuse.js` added to `package.json`
- **No backend changes**: all filtering happens against data already fetched by `GET /employees` and `GET /customers`
- **No API changes**: no new endpoints, no query parameter changes
- **No database changes**: no migrations needed
