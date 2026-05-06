## Why

The admin SPA was built with hand-rolled UI primitives using hardcoded Tailwind color values, no accessibility primitives, no loading states, and no brand identity — it looks and behaves like an unfinished prototype. Migrating to shadcn/ui (Radix-backed, accessible, themeable components) and adding a layer of UX polish is necessary before the app is used externally or presented to clients.

## What Changes

- **BREAKING**: Replace `frontend/src/components/ui/index.tsx` hand-rolled primitives (Button, Card, Badge, Table, Sheet, Dialog, Toast, MultiSelectFilter) with shadcn/ui components — all call sites across page components will need to be updated
- Initialize shadcn/ui in the `frontend/` directory with Vite/React configuration
- Establish a CSS custom property token layer (`frontend/src/index.css`) with a brand color palette appropriate for a spa/wellness booking product
- Add `lucide-react` icons to all sidebar navigation items in `AdminLayout`
- Replace the custom `Toast` component and manual toast state throughout all pages with `sonner`
- Add `Skeleton` loading states to all data tables and detail sheets while TanStack Query fetches
- Replace all `window.confirm()` calls with proper `AlertDialog` components
- Add empty state UI to all tables when query returns zero results
- Delete dead Vite scaffold files: `frontend/src/App.tsx`, `frontend/src/App.css`, `frontend/src/main.tsx` (unused), `frontend/src/assets/react.svg`, `frontend/src/assets/vite.svg`

## Capabilities

### New Capabilities

- `ui-design-system`: shadcn/ui initialization, CSS design token layer, brand color palette, and migration of hand-rolled primitives to Radix-backed components
- `sidebar-navigation-icons`: Lucide icon assignments for each nav item in `AdminLayout` with accessible labels
- `table-loading-states`: Skeleton placeholder rows for all data tables during TanStack Query loading phase
- `toast-notifications`: Sonner-based toast system replacing the custom Toast component and all manual `toast` state across pages
- `table-empty-states`: Consistent empty state UI for all data tables when queries return zero results
- `confirm-dialogs`: `AlertDialog`-based confirmation for all destructive actions currently using `window.confirm()`

### Modified Capabilities

- `admin-dashboard`: Navigation layout changes (icons, visual hierarchy) affect the shell used by all admin, outlet, and staff views
- `customer-chat-ui`: Customer-facing chat widget (`frontend/src/pages/chat/`) shares `index.css` — design token changes must not break chat widget styles
- `multi-select-filter`: The existing `MultiSelectFilter` hand-rolled component is replaced by shadcn/ui `Popover` + `Command` composition

## Impact

- **`frontend/src/components/ui/index.tsx`** — replaced wholesale; all ~15 page components that import from it require call-site updates
- **`frontend/src/pages/admin/layout/AdminLayout.tsx`** — icon additions, toast system swap
- **`frontend/src/index.css`** — CSS variable layer added (brand tokens, shadcn/ui CSS variables)
- **`frontend/package.json`** — adds `sonner`; shadcn/ui init adds `@radix-ui/*` packages and `class-variance-authority`, `clsx`, `tailwind-merge`
- **All page components** — loading skeletons, empty states, AlertDialog replacements, form field layout updates
- **Dead files removed**: `frontend/src/App.tsx`, `frontend/src/App.css`, `frontend/src/main.tsx`, scaffold assets
- **No backend changes** — purely frontend
- **No API contract changes** — no orval regeneration needed
