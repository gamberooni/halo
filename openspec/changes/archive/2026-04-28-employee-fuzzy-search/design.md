## Context

The Employees and Customers admin pages fetch all records via `GET /employees` and `GET /customers` and render them in a table with no filtering. As the dataset grows, finding a specific person requires visually scanning the entire list. Both pages use the same data-fetching pattern (useState + useEffect + axios) and the same UI components (Table, Input, Badge from `components/ui`).

## Goals / Non-Goals

**Goals:**
- Add a fuzzy search bar to both Employees and Customers pages
- Match against name, email, and phone with typo tolerance
- Zero backend changes — filter entirely client-side against already-fetched data

**Non-Goals:**
- Server-side search API endpoints
- Search on other pages (appointments, chat history — those are separate changes)
- Persisting search state across page navigations

## Decisions

### 1. Use fuse.js for fuzzy matching

**Choice**: `fuse.js` (added to `frontend/package.json`)

**Alternatives considered**:
- `fuzzysearch` / `fzs.js` — lighter but no weighted keys, no threshold tuning
- Custom `includes()` matching — no typo tolerance
- Server-side `ILIKE` — requires backend changes, no fuzzy matching

**Rationale**: fuse.js is ~5KB gzipped, has weighted key support, configurable threshold, and is the most popular fuzzy-search library for JS. Shared dependency with other changes (chat-history-search-filters uses it too).

### 2. Fuse instance created per render via useMemo

**Choice**: `const fuse = useMemo(() => new Fuse(employees, { keys: ["name", "email", "phone"], threshold: 0.3 }), [employees])`

**Rationale**: Re-creating Fuse on every keystroke is wasteful. `useMemo` with `employees` as dependency means it only rebuilds when the data changes. Threshold 0.3 balances strict matching with typo tolerance.

### 3. Search input placed between header and table

**Choice**: Search bar rendered between the `<h1>` + button row and the `<Table>`.

**Rationale**: Natural scan pattern — title → search → results. Matches the user's requested "search bar above table" placement.

### 4. Filtered results derived inline

**Choice**: `const displayed = searchQuery ? fuse.search(searchQuery).map(r => r.item) : employees`

**Rationale**: Simple derived state — no need for a separate filtered state variable. When search is empty, show original array (avoids re-render from Fuse).

## Risks / Trade-offs

- **[Performance on large datasets]** → Fuse is efficient up to ~10K items. For a booking app, employees and customers are unlikely to exceed hundreds. Acceptable.
- **[fuse.js dependency]** → Adds a runtime dependency. Mitigated by it being tiny and widely maintained.
