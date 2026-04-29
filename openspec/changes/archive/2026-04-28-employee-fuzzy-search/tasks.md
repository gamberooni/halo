## 1. Setup

- [x] 1.1 Install fuse.js dependency: `cd frontend && npm install fuse.js`

## 2. Employees Page Search

- [x] 2.1 Add `searchQuery` state and `useMemo` Fuse instance (keys: name, email, phone; threshold: 0.3) to `EmployeesPage.tsx`
- [x] 2.2 Add search `<Input>` between the header row and the `<Table>`, with placeholder "Search by name, email, or phone..."
- [x] 2.3 Derive `displayedEmployees` from `searchQuery ? fuse.search(searchQuery).map(r => r.item) : employees` and use it in the table render
- [x] 2.4 Show "No employees found" message when search yields no results

## 3. Customers Page Search

- [x] 3.1 Add `searchQuery` state and `useMemo` Fuse instance (keys: name, email, phone; threshold: 0.3) to `CustomersPage.tsx`
- [x] 3.2 Add search `<Input>` between the header row and the `<Table>`, with placeholder "Search by name, email, or phone..."
- [x] 3.3 Derive `displayedCustomers` from search query and use it in the table render
- [x] 3.4 Show "No customers found" message when search yields no results

## 4. Verification

- [x] 4.1 Verify search works on Employees page: type partial name, email, phone; confirm fuzzy matching with typos
- [x] 4.2 Verify search works on Customers page: type partial name, email, phone; confirm fuzzy matching with typos
- [x] 4.3 Verify empty search shows all records on both pages
- [x] 4.4 Verify CRUD operations (add/edit/deactivate) still work correctly with search active
