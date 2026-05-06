<!-- opsx:tdd-header:begin -->
## TDD WORKFLOW - MANDATORY FOR ALL TASKS

**CRITICAL**: This project follows strict Test-Driven Development (TDD). Before implementing ANY task:

### RED-GREEN-REFACTOR Cycle

1. **RED Phase - Write Failing Tests FIRST**
   - Read the task's TDD Test Cases (TC1-TCN)
   - Create test file in `tests/` directory
   - Write ALL test cases from the task BEFORE any implementation
   - Run tests - they MUST fail (import errors, missing functions, etc.)
   - If tests pass without implementation, you wrote the tests wrong!

2. **GREEN Phase - Implement Minimal Code**
   - Write ONLY enough code to make tests pass
   - Run tests after each implementation
   - All tests must pass before marking task complete

3. **REFACTOR Phase - Improve Code Quality**
   - Clean up implementation
   - Remove duplication
   - Improve naming
   - Tests must still pass after refactoring

### Task Completion Criteria

**A task is NOT complete until:**
- All TDD test cases are written
- All tests pass (or are justifiably skipped with documentation)
- Implementation matches the Expected Output
- Test results documented in tasks.md

**For skipped tests:**
- Add `@pytest.mark.skip(reason="...")` with clear justification
- Document in tasks.md under "Skipped Test Cases" section
- Explain why feature is deferred and when it will be implemented

### Test Organization

```
tests/
├── core/           # Core module tests
├── <module>/       # Module-specific tests
└── conftest.py     # Shared fixtures
```

### Running Tests

```bash
# Activate venv, install dev deps, run tests
source .venv/bin/activate
uv sync --extra dev
pytest tests/ -v --tb=short
```

**See Also:**
- Check project AGENTS.md for unit testing workflow
- Check knowledge base for TDD lessons and standards
<!-- opsx:tdd-header:end -->

<!-- opsx:repos-table:begin -->
## Repositories & Branches

| Repo | Path | Branch | Role |
|------|------|--------|------|
| `booking-agent` | `~/dev/self/booking-agent` | `feat/frontend-improvement-plan` | Code changes — frontend/ directory: shadcn/ui init, component migration, page updates, CSS tokens, dead file removal |
<!-- opsx:repos-table:end -->

## 1. shadcn/ui Initialization & Design Tokens

<!-- opsx:phase-summary:1:begin -->
**Goal**: Install shadcn/ui with Radix primitives and establish the CSS design token layer, creating the foundation all subsequent phases depend on.
**Input**: Existing frontend/ with hand-rolled components/ui/index.tsx, bare index.css with only @import tailwindcss, no components.json
**Output**: components.json created, shadcn component files in components/ui/, CSS custom properties for brand palette (rose primary) in index.css, sonner installed, re-export barrel index.ts bridging old imports to new components, old index.tsx deleted, build passing
**Validation**: npm run build exits 0 inside frontend/; components.json exists; index.css contains --primary CSS variable; import { Button } from components/ui resolves
<!-- opsx:phase-summary:1:end -->


- [x] 1.1 **[MANUAL]** Run `npx shadcn@latest init` inside `frontend/` — answer prompts: framework=Vite, TypeScript=yes, CSS variables=yes, base color=Rose, CSS file=`src/index.css`
<!-- opsx:tdd:1.1:begin -->
  - **Input**: cd frontend/ && npx shadcn@latest init
  - **Expected Output**: frontend/components.json created; frontend/src/index.css contains CSS variable block with --primary, --background, etc.; frontend/src/components/ui/ directory created with individual .tsx files (button.tsx, card.tsx, etc.)
  - **Validation**: test -f frontend/components.json && grep -q '--primary' frontend/src/index.css && ls frontend/src/components/ui/button.tsx
  - **Note**: Tailwind v4 project — shadcn init must detect @tailwindcss/vite plugin and write CSS variables, not tailwind.config.js
<!-- opsx:tdd:1.1:end -->
- [x] 1.2 Verify `frontend/components.json` was created and `frontend/src/components/ui/` contains individual component files
- [x] 1.3 Verify `frontend/src/index.css` now contains shadcn CSS variable block (`:root { --primary: ... }`) alongside `@import "tailwindcss"`
- [x] 1.4 Install remaining shadcn components: `npx shadcn@latest add skeleton alert-dialog popover command separator` (button, card, badge, table, sheet, dialog, input should already be added by init)
- [x] 1.5 Install sonner: `npm install sonner` inside `frontend/`
- [x] 1.6 Create re-export barrel `frontend/src/components/ui/index.ts` that re-exports Button, Input, Card, CardHeader, CardTitle, CardContent, CardFooter, Badge, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, Sheet, SheetContent, SheetHeader, SheetTitle, Dialog, DialogContent, DialogHeader, DialogTitle, Skeleton, AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger, Separator from their individual shadcn files
<!-- opsx:tdd:1.6:begin -->
  - **Input**: npm run build inside frontend/ after creating the barrel file
  - **Expected Output**: Exit code 0 — all existing imports like `import { Button } from "../../components/ui"` resolve correctly through the barrel
  - **Validation**: Build succeeds with zero TypeScript 'cannot find module' or 'has no exported member' errors
<!-- opsx:tdd:1.6:end -->
- [x] 1.7 Delete the old hand-rolled `frontend/src/components/ui/index.tsx`
- [x] 1.8 Run `npm run build` inside `frontend/` and confirm zero TypeScript errors after the barrel swap
<!-- opsx:tdd:1.8:begin -->
  - **Input**: cd frontend/ && npm run build
  - **Expected Output**: Exit code 0, no TypeScript compilation errors, vite build produces dist/ output
  - **Validation**: Command exits 0 and dist/index.html exists
<!-- opsx:tdd:1.8:end -->

## 2. Dead Scaffold File Cleanup

<!-- opsx:phase-summary:2:begin -->
**Goal**: Remove orphaned Vite scaffold files that are not referenced by any live entry point, eliminating dead code.
**Input**: Phase 1 complete — build passing with new component system
**Output**: App.tsx, App.css, main.tsx, react.svg, vite.svg deleted from frontend/src/
**Validation**: npm run build exits 0; grep -r 'App.css\|src/main.tsx\|react.svg\|vite.svg' frontend/src/ returns zero results
<!-- opsx:phase-summary:2:end -->


- [x] 2.1 Delete `frontend/src/App.tsx`
- [x] 2.2 Delete `frontend/src/App.css`
- [x] 2.3 Delete `frontend/src/main.tsx`
- [x] 2.4 Delete `frontend/src/assets/react.svg`
- [x] 2.5 Delete `frontend/src/assets/vite.svg`
- [x] 2.6 Run `npm run build` inside `frontend/` and confirm no errors referencing deleted files
<!-- opsx:tdd:2.6:begin -->
  - **Input**: cd frontend/ && npm run build
  - **Expected Output**: Exit code 0, no errors mentioning App.tsx, App.css, main.tsx, react.svg, or vite.svg
  - **Validation**: Build output contains zero references to deleted files; dist/ produced successfully
<!-- opsx:tdd:2.6:end -->

## 3. AdminLayout — Icons, Sonner, Banner

<!-- opsx:phase-summary:3:begin -->
**Goal**: Upgrade the admin shell: add Lucide icons to all sidebar nav items, mount the global sonner Toaster, and migrate the SSE escalation toast from manual state to sonner.
**Input**: Phase 1 complete — shadcn components and sonner available; Phase 2 complete — dead files gone
**Output**: AdminLayout renders Lucide icons on every nav item and Sign Out button; single <Toaster position='bottom-right' /> mounted; useSSE calls toast() directly instead of returning toast state; old Toast JSX removed
**Validation**: Dev server renders sidebar with icons; triggering an SSE escalation shows a sonner toast in bottom-right; no <Toast> component in AdminLayout DOM
<!-- opsx:phase-summary:3:end -->


- [x] 3.1 Add Lucide icon imports to `AdminLayout.tsx`: `Building2`, `CalendarOff`, `Users`, `Briefcase`, `UserCircle`, `MessageSquareWarning`, `FileText`, `Megaphone`, `ShieldUser`, `CalendarCheck`, `CalendarClock`, `LogOut`
- [x] 3.2 Update `allNavItems` array (or the NavLink render) to include the icon component for each nav item per the icon assignment table in the spec
- [x] 3.3 Update the NavLink render to show `<Icon className="shrink-0" />` (no size class) alongside the label in a `flex items-center gap-2` wrapper
- [x] 3.4 Update the Sign Out button to include `<LogOut />` icon to the left of the "Sign Out" label
- [x] 3.5 Add `<Toaster position="bottom-right" />` from `sonner` inside the `AdminLayout` return, replacing the `{toast && <Toast ... />}` line
- [x] 3.6 Update `useSSE.ts`: remove the `toast` state from the hook's return value; call `toast("New escalation: ...", { id: "escalation" })` from `sonner` directly inside the SSE escalation handler
<!-- opsx:tdd:3.6:begin -->
  - **Input**: Trigger an SSE escalation event (or mock the EventSource handler) and observe the useSSE hook behavior
  - **Expected Output**: toast() from sonner is called with { id: 'escalation' }; hook no longer returns a toast string state; rapid successive events produce a single toast (deduplication via named ID)
  - **Validation**: grep -q 'toast(' frontend/src/lib/useSSE.ts && ! grep -q 'toast.*useState' frontend/src/lib/useSSE.ts
  - **TDD Test Cases (write these first):**
    - TC1: Single escalation event → one sonner toast with id 'escalation' appears
    - TC2: Two rapid escalation events → toast content updates, only one toast visible (named ID dedup)
    - TC3: Escalation toast + CRUD success toast → both visible as separate stacked items
    - TC4: useSSE hook no longer returns { toast, ... } in its return value
<!-- opsx:tdd:3.6:end -->
- [x] 3.7 Remove the `toast` destructure and `<Toast>` JSX from `AdminLayout` (now handled by Toaster + useSSE direct call)

## 4. Sonner Toast Migration — Page Components

<!-- opsx:phase-summary:4:begin -->
**Goal**: Replace all per-page manual toast state (useState + <Toast>) with direct sonner toast() / toast.error() calls across every page component.
**Input**: Phase 3 complete — sonner Toaster mounted in AdminLayout
**Output**: All 10 page components + OutletServicesPage use toast()/toast.error() from sonner; no [toast, setToast] useState patterns remain; no <Toast> JSX in any page
**Validation**: grep -r 'setToast\|<Toast ' frontend/src/ returns zero results; CRUD action in any page produces a sonner toast
<!-- opsx:phase-summary:4:end -->


- [x] 4.1 `EmployeesPage.tsx` — remove `[toast, setToast]` state, replace all `setToast(...)` calls with `toast(...)` / `toast.error(...)` from sonner, remove `<Toast>` JSX
- [x] 4.2 `ServicesPage.tsx` — same pattern: remove toast state, replace with sonner calls, remove `<Toast>` JSX
- [x] 4.3 `CustomersPage.tsx` — remove toast state, replace with sonner calls, remove `<Toast>` JSX
- [x] 4.4 `OutletsPage.tsx` — remove toast state, replace with sonner calls, remove `<Toast>` JSX
- [x] 4.5 `ClosuresPage.tsx` — remove toast state, replace with sonner calls, remove `<Toast>` JSX
- [x] 4.6 `UsersPage.tsx` — remove toast state, replace with sonner calls, remove `<Toast>` JSX
- [x] 4.7 `BlastsPage.tsx` — remove toast state, replace with sonner calls, remove `<Toast>` JSX
- [x] 4.8 `TemplatesPage.tsx` — remove toast state, replace with sonner calls, remove `<Toast>` JSX
- [x] 4.9 `TakeoverPanel.tsx` — remove toast state, replace with sonner calls, remove `<Toast>` JSX
- [x] 4.10 `OutletServicesPage.tsx` — remove toast state, replace with sonner calls, remove `<Toast>` JSX
- [x] 4.11 Verify no file under `frontend/src/` still imports `Toast` from `components/ui`
<!-- opsx:tdd:4.11:begin -->
  - **Input**: grep -r 'import.*Toast.*from.*components/ui' frontend/src/
  - **Expected Output**: Zero matches — no file imports the old Toast component
  - **Validation**: grep returns exit code 1 (no matches found)
<!-- opsx:tdd:4.11:end -->

## 5. Sidebar Navigation Icons — Verification

<!-- opsx:phase-summary:5:begin -->
**Goal**: Manual visual verification that sidebar icons render correctly, inherit active state colors, and the Sign Out icon is present.
**Input**: Phase 3 complete — Lucide icons added to AdminLayout nav items
**Output**: Confirmed: icons visible on all nav items, active state color inheritance works, Sign Out shows LogOut icon
**Validation**: Manual dev server inspection — all 11 nav items + Sign Out show correct icons
<!-- opsx:phase-summary:5:end -->


- [ ] 5.1 **[MANUAL]** Start the dev server (`npm run dev` inside `frontend/`) and visually confirm each sidebar nav item shows its icon alongside the label
<!-- opsx:tdd:5.1:begin -->
  - **Input**: Open browser to http://localhost:5173, inspect sidebar nav items
  - **Expected Output**: Each nav item shows its assigned Lucide icon to the left of the label text with consistent alignment
  - **Validation**: Manual visual confirmation of all 11 nav items + Sign Out
<!-- opsx:tdd:5.1:end -->
- [ ] 5.2 **[MANUAL]** Confirm the active nav item's icon inherits the active text color (no hardcoded color class on icon)
<!-- opsx:tdd:5.2:begin -->
  - **Input**: Navigate to different admin pages and inspect the active nav item's icon in browser DevTools
  - **Expected Output**: Icon color matches the label text color; no explicit text-color-* class on the icon element; color is inherited via currentColor
  - **Validation**: Computed color of icon SVG matches computed color of adjacent label span
<!-- opsx:tdd:5.2:end -->
- [ ] 5.3 **[MANUAL]** Confirm the Sign Out control shows the `LogOut` icon
<!-- opsx:tdd:5.3:begin -->
  - **Input**: Inspect the Sign Out area at the bottom of the sidebar
  - **Expected Output**: LogOut SVG icon is visible to the left of 'Sign Out' text
  - **Validation**: Manual visual confirmation
<!-- opsx:tdd:5.3:end -->

## 6. Skeleton Loading States — Tables

<!-- opsx:phase-summary:6:begin -->
**Goal**: Add skeleton placeholder rows to all 10 data table views so users see structured loading feedback instead of empty space during initial data fetch.
**Input**: Phase 1 complete — Skeleton component available from shadcn; all page components have TanStack Query hooks exposing isLoading
**Output**: All 10 table views render 5 Skeleton rows (h-10) when isLoading is true; table headers remain visible during loading; no skeleton flash during background refetch
**Validation**: Navigate to each page with throttled network — skeleton rows visible before data arrives; after data loads, skeleton disappears without layout shift
<!-- opsx:phase-summary:6:end -->


- [x] 6.1 `EmployeesPage.tsx` — add `isLoading` check; render 5 `<Skeleton className="h-10 w-full" />` rows in place of table body when loading
- [x] 6.2 `ServicesPage.tsx` — same skeleton pattern
- [x] 6.3 `CustomersPage.tsx` — same skeleton pattern
- [x] 6.4 `OutletsPage.tsx` — same skeleton pattern
- [x] 6.5 `ClosuresPage.tsx` — same skeleton pattern
- [x] 6.6 `UsersPage.tsx` — same skeleton pattern
- [x] 6.7 `LiveQueuePage.tsx` — same skeleton pattern
- [x] 6.8 `BlastsPage.tsx` — same skeleton pattern
- [x] 6.9 `TemplatesPage.tsx` — same skeleton pattern for both Meta templates table and reply snippets table
- [x] 6.10 `AppointmentsTable.tsx` — same skeleton pattern for table view

## 7. Skeleton Loading States — Sheets

<!-- opsx:phase-summary:7:begin -->
**Goal**: Add skeleton blocks inside detail sheets (employee edit, customer detail, appointment detail, takeover panel) while secondary detail queries load.
**Input**: Phase 6 complete — Skeleton pattern established for tables
**Output**: 4 sheet components show 3-4 Skeleton blocks while their detail query isLoading; sheet title remains visible during loading
**Validation**: Open each sheet — skeleton blocks visible briefly before form fields/content render
<!-- opsx:phase-summary:7:end -->


- [x] 7.1 `EmployeesPage.tsx` edit sheet — add 3–4 `Skeleton` blocks in sheet body while employee detail is loading (if the sheet fetches on open)
- [x] 7.2 `CustomersPage.tsx` detail sheet — add 3–4 `Skeleton` blocks while customer detail loads
- [x] 7.3 `AppointmentsPage.tsx` detail sheet — add skeleton while appointment detail loads
- [x] 7.4 `TakeoverPanel.tsx` — add skeleton in conversation area while messages load

## 8. Empty States — All Data Tables

<!-- opsx:phase-summary:8:begin -->
**Goal**: Add icon + heading + subtext empty state UI to all 10 data tables for when queries resolve with zero results (after filters or naturally empty).
**Input**: Phase 1 complete — Lucide icons available; Phase 6 complete — isLoading skeleton pattern ensures empty state only shows when !isLoading && data.length === 0
**Output**: All 10 tables show page-specific empty state (correct icon, heading, hint text) when zero results; empty state hidden while loading
**Validation**: Apply search filter that matches nothing — empty state appears; clear filter with data — empty state replaced by rows; during loading — skeleton shows, not empty state
<!-- opsx:phase-summary:8:end -->


- [x] 8.1 `EmployeesPage.tsx` — add empty state (Users icon + "No employees found" + hint) when `employees.length === 0 && !isLoading`
- [x] 8.2 `ServicesPage.tsx` — add empty state (Briefcase icon + "No services found" + hint)
- [x] 8.3 `CustomersPage.tsx` — add empty state (UserCircle icon + "No customers found" + hint)
- [x] 8.4 `OutletsPage.tsx` — add empty state (Building2 icon + "No outlets found" + hint)
- [x] 8.5 `ClosuresPage.tsx` — add empty state (CalendarOff icon + "No closures scheduled" + hint)
- [x] 8.6 `UsersPage.tsx` — add empty state (ShieldUser icon + "No users found" + hint)
- [x] 8.7 `LiveQueuePage.tsx` — add empty state (MessageSquareWarning icon + "No conversations" + hint)
- [x] 8.8 `BlastsPage.tsx` — add empty state (Megaphone icon + "No blasts yet" + hint)
- [x] 8.9 `AppointmentsTable.tsx` — add empty state (CalendarCheck icon + "No appointments match" + hint)
- [x] 8.10 `TemplatesPage.tsx` — add empty state for reply snippets table (FileText icon + "No snippets yet" + hint)

## 9. AlertDialog — Replace confirm() Calls

<!-- opsx:phase-summary:9:begin -->
**Goal**: Replace all browser-native confirm() calls with styled, accessible shadcn AlertDialog components driven by local confirmState, covering all 7 affected page files.
**Input**: Phase 1 complete — AlertDialog component available from shadcn
**Output**: All 13+ confirm() call sites across 7 files replaced with AlertDialog; cancel/confirm/escape all work correctly; zero bare confirm() calls remain in codebase
**Validation**: grep -r 'confirm(' frontend/src/ --include='*.tsx' returns zero matches (excluding confirmPassword variable names); clicking any destructive action opens AlertDialog instead of browser dialog
<!-- opsx:phase-summary:9:end -->


- [x] 9.1 `EmployeesPage.tsx` — add `confirmState` local state; replace `confirm("Delete this leave record?")` with AlertDialog; wire Cancel/Delete buttons
- [x] 9.2 `CustomersPage.tsx` — replace `confirm("Delete this note?")` with AlertDialog (Delete Note)
- [x] 9.3 `AppointmentsPage.tsx` — replace `confirm("Cancel this appointment?")` and `confirm("Decline this appointment?")` with AlertDialog (two actions, one confirmState)
- [x] 9.4 `TakeoverPanel.tsx` — replace `confirm("Mark this conversation as resolved?...")` with AlertDialog (Resolve Conversation)
- [x] 9.5 `UsersPage.tsx` — replace `confirm("Deactivate this user?...")` with AlertDialog (Deactivate User)
- [x] 9.6 `ScheduleCalendar.tsx` — replace all 5 `confirm(...)` calls (delete schedule, delete override, 3 availability-update confirms) with AlertDialog; use a single `confirmState` with dynamic message
<!-- opsx:tdd:9.6:begin -->
  - **Input**: Interact with ScheduleCalendar: click delete on a schedule block, delete on an override block, and trigger an availability update
  - **Expected Output**: Each action opens an AlertDialog with the correct title and description; Cancel closes without API call; confirm executes the action
  - **Validation**: grep 'confirm(' frontend/src/pages/admin/availability/ScheduleCalendar.tsx returns zero matches; all 5 destructive actions produce AlertDialog instead of browser dialog
  - **Note**: This file has the most confirm() call sites (5) — ensure a single confirmState pattern handles all of them with dynamic message/callback
  - **TDD Test Cases (write these first):**
    - TC1: Delete schedule → AlertDialog opens with 'Delete schedule for <employee> on <date>?' → confirm deletes → toast confirms
    - TC2: Delete override → AlertDialog opens → cancel closes → schedule unchanged
    - TC3: Availability update confirm → AlertDialog opens → confirm proceeds → API called
    - TC4: Press Escape while AlertDialog open → dialog closes, no API call
<!-- opsx:tdd:9.6:end -->
- [x] 9.7 `ClosuresPage.tsx` — replace `confirm(\`Delete closure "${closure.name}"?\`)` with AlertDialog (Delete Closure)
- [x] 9.8 Verify: search `frontend/src/` for bare `confirm(` — zero results expected
<!-- opsx:tdd:9.8:begin -->
  - **Input**: grep -rn 'confirm(' frontend/src/ --include='*.tsx' | grep -v 'confirmPassword\|onConfirm\|confirmState\|isConfirm\|ResetStage.*confirm\|confirmed'
  - **Expected Output**: Zero results — all bare confirm() calls have been replaced with AlertDialog
  - **Validation**: grep returns exit code 1 (no matches)
<!-- opsx:tdd:9.8:end -->

## 10. MultiSelectFilter — Popover + Command Rewrite

<!-- opsx:phase-summary:10:begin -->
**Goal**: Rewrite the hand-rolled MultiSelectFilter using shadcn Popover + Command composition, preserving the identical external API while gaining Radix accessibility, keyboard navigation, and proper z-index handling.
**Input**: Phase 1 complete — Popover and Command components installed from shadcn
**Output**: New MultiSelectFilter implementation using Popover/Command/Checkbox; same external API (label, items, selected, onChange); select-all, search, click-outside, keyboard nav all working; no document.addEventListener or z-50 classes; all import sites updated
**Validation**: MultiSelectFilter on Appointments page opens/closes correctly; search filters list; select-all toggles; arrow keys navigate; Enter toggles item; click-outside closes; no manual click-outside listener in code
<!-- opsx:phase-summary:10:end -->


- [x] 10.1 Install `popover` and `command` shadcn components if not already added: `npx shadcn@latest add popover command`
- [x] 10.2 Rewrite `MultiSelectFilter` in `frontend/src/components/ui/CustomerSearchInput.tsx` (or a new file `multi-select-filter.tsx`) using `Popover` + `PopoverTrigger` + `PopoverContent` + `Command` + `CommandInput` + `CommandList` + `CommandItem` + shadcn `Checkbox`
<!-- opsx:tdd:10.2:begin -->
  - **Input**: Render MultiSelectFilter with label='Employees', items=[{id:'1',name:'Alice'},{id:'2',name:'Bob'},{id:'3',name:'Charlie'}], selected=new Set(), onChange=fn
  - **Expected Output**: Trigger button shows 'Employees'; clicking opens Popover with search input and checkbox list; all behavioral requirements from multi-select-filter spec preserved
  - **Validation**: Component renders without errors; external API unchanged (label, items, selected, onChange props accepted)
  - **TDD Test Cases (write these first):**
    - TC1: Empty selected Set → trigger shows 'Employees' with no count → all items visible in list
    - TC2: Click 'Alice' checkbox → onChange called with Set{'1'} → trigger shows 'Employees (1)'
    - TC3: Type 'li' in search → only 'Alice' and 'Charlie' visible → 'Bob' hidden
    - TC4: Click 'Select all' → all visible items added to selected → trigger shows correct count
    - TC5: Click 'Deselect all' when all selected → all visible items removed → trigger shows 'Employees (0)'
    - TC6: Click outside popover → popover closes, selected state preserved
    - TC7: ArrowDown key → focus moves to next item → Enter key → toggles that item's checkbox
    - TC8: Empty items array → trigger shows label, popover shows 'No matches' or empty state
<!-- opsx:tdd:10.2:end -->
- [x] 10.3 Preserve the external API exactly: `label`, `items: { id, name }[]`, `selected: Set<string>`, `onChange: (Set<string>) => void`
- [x] 10.4 Preserve all behavioral requirements: select-all toggle, search filtering, click-outside-closes (handled by Radix Popover), combined filter intersection at call sites
- [x] 10.5 Add keyboard navigation scenario test: arrow keys move focus, Enter toggles item (provided by Command)
<!-- opsx:tdd:10.5:begin -->
  - **Input**: Open MultiSelectFilter popover, press ArrowDown, press Enter, press ArrowDown, press Enter
  - **Expected Output**: Focus moves through items sequentially; Enter toggles the focused item's checkbox state
  - **Validation**: Manual keyboard interaction or automated accessibility test confirms Command keyboard handling works
<!-- opsx:tdd:10.5:end -->
- [x] 10.6 Update all import sites that reference the old `MultiSelectFilter` to point to the new location if the file changed
- [x] 10.7 Remove `document.addEventListener("mousedown", ...)` click-outside logic — Popover handles this
<!-- opsx:tdd:10.7:begin -->
  - **Input**: grep -rn 'addEventListener.*mousedown' frontend/src/components/ui/
  - **Expected Output**: Zero results — no manual click-outside event listeners remain in the UI components directory
  - **Validation**: grep returns exit code 1
<!-- opsx:tdd:10.7:end -->

## 11. Final Verification

<!-- opsx:phase-summary:11:begin -->
**Goal**: Comprehensive build, lint, and grep verification that all migration objectives are met and no regressions exist, followed by manual smoke testing.
**Input**: Phases 1-10 all complete
**Output**: npm run build exits 0; npm run lint exits 0; no window.confirm() calls remain; no Toast component usage remains; dead files confirmed deleted; components.json exists; manual smoke test passes for icons, sonner, skeletons, empty states, AlertDialog
**Validation**: All grep checks return zero results; build and lint pass; manual dev server walkthrough confirms all 5 visual improvements
<!-- opsx:phase-summary:11:end -->


- [x] 11.1 Run `npm run build` inside `frontend/` — zero TypeScript errors
<!-- opsx:tdd:11.1:begin -->
  - **Input**: cd frontend/ && npm run build
  - **Expected Output**: Exit code 0, clean TypeScript compilation, vite build produces dist/
  - **Validation**: Build exits 0; dist/index.html and dist/chat.html exist
<!-- opsx:tdd:11.1:end -->
- [x] 11.2 Run `npm run lint` inside `frontend/` — zero lint errors
<!-- opsx:tdd:11.2:begin -->
  - **Input**: cd frontend/ && npm run lint
  - **Expected Output**: Exit code 0, no ESLint errors or warnings
  - **Validation**: Lint exits 0
<!-- opsx:tdd:11.2:end -->
- [x] 11.3 Verify no `window.confirm` or bare `confirm(` calls remain: `grep -r "confirm(" frontend/src/ --include="*.tsx"` (only legitimate uses like `confirmPassword` variable names allowed)
<!-- opsx:tdd:11.3:begin -->
  - **Input**: grep -rn 'confirm(' frontend/src/ --include='*.tsx' | grep -v 'confirmPassword\|onConfirm\|confirmState\|isConfirm\|ResetStage.*confirm\|confirmed'
  - **Expected Output**: Zero results
  - **Validation**: Filtered grep returns exit code 1 (no matches)
<!-- opsx:tdd:11.3:end -->
- [x] 11.4 Verify no manual `Toast` component usage remains: `grep -r "<Toast" frontend/src/` returns zero results
<!-- opsx:tdd:11.4:begin -->
  - **Input**: grep -rn '<Toast' frontend/src/ --include='*.tsx'
  - **Expected Output**: Zero results — no <Toast> JSX in any component
  - **Validation**: grep returns exit code 1
<!-- opsx:tdd:11.4:end -->
- [x] 11.5 Verify `frontend/src/App.tsx`, `App.css`, `main.tsx` no longer exist
<!-- opsx:tdd:11.5:begin -->
  - **Input**: test -f frontend/src/App.tsx || test -f frontend/src/App.css || test -f frontend/src/main.tsx
  - **Expected Output**: All three test commands return exit code 1 (files do not exist)
  - **Validation**: ls frontend/src/App.tsx frontend/src/App.css frontend/src/main.tsx 2>&1 contains 'No such file'
<!-- opsx:tdd:11.5:end -->
- [x] 11.6 Verify `frontend/components.json` exists and `frontend/src/components/ui/index.tsx` does not exist (replaced by `index.ts` barrel or individual files)
<!-- opsx:tdd:11.6:begin -->
  - **Input**: test -f frontend/components.json && ! test -f frontend/src/components/ui/index.tsx
  - **Expected Output**: components.json exists (exit 0), index.tsx does not exist (exit 1 for the negated test)
  - **Validation**: ls frontend/components.json succeeds; ls frontend/src/components/ui/index.tsx fails with 'No such file'
<!-- opsx:tdd:11.6:end -->
- [ ] 11.7 **[MANUAL]** Start dev server and manually verify: sidebar icons render, sonner toast fires on a CRUD action, skeleton shows on page load, empty state shows when table is empty, AlertDialog opens on a destructive action
<!-- opsx:tdd:11.7:begin -->
  - **Input**: npm run dev inside frontend/; open browser to http://localhost:5173; perform 5 verification steps
  - **Expected Output**: (1) Sidebar icons visible on all nav items; (2) Creating/editing a record shows sonner toast bottom-right; (3) Navigating to a page shows skeleton rows briefly; (4) Filtering to zero results shows empty state; (5) Clicking a destructive action shows AlertDialog
  - **Validation**: Manual walkthrough confirms all 5 behaviors
<!-- opsx:tdd:11.7:end -->

<!-- opsx:metadata:begin -->
---

## Enhancement Metadata

**Enhanced**: 2026-05-07
**Methodology**: Spec-Driven Development + TDD
**Enhancements Applied**:
- TDD Workflow Header
- Repositories & Branches table
- Phase summaries (Goal/Input/Output/Validation)
- Task-level TDD criteria on 21 task(s)
- 16 test case(s) across complex tasks
- 5 task(s) flagged [MANUAL]

**Status**: Ready for implementation via `/opsx-apply <name>`.
<!-- opsx:metadata:end -->
