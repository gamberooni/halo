## Context

The admin SPA (`frontend/`) is a Vite + React 19 + TypeScript project using Tailwind v4 (CSS-first, no config file). It has two entry points: `index.html` (admin) and `chat.html` (customer chat widget). Currently all UI primitives live in a single `frontend/src/components/ui/index.tsx` file with hardcoded gray/red/blue values and no accessibility primitives. shadcn/ui is not installed; there is no `components.json`.

The project uses `npm` as its package manager. Tailwind v4 is configured via `@tailwindcss/vite` plugin only — there is no `tailwind.config.js` and no `postcss.config.js`.

The customer chat widget (`chat.html` / `frontend/src/pages/chat/`) shares `frontend/src/index.css`. Any design token additions must not break the chat widget's visual styles.

## Goals / Non-Goals

**Goals:**
- Install shadcn/ui with Radix primitives, replacing all hand-rolled components
- Establish a branded CSS custom property layer (spa/wellness palette: rose-adjacent primary, warm neutrals)
- Add Lucide icons to sidebar nav items
- Swap the custom Toast + manual toast state for `sonner`
- Add Skeleton loading states to all data tables and detail sheets
- Add empty state UI to all zero-result tables
- Replace all `window.confirm()` destructive actions with `AlertDialog`
- Delete dead Vite scaffold files

**Non-Goals:**
- Redesigning page layouts or information architecture
- Adding new features or API endpoints
- Making the admin SPA mobile-responsive (out of scope for this pass)
- Migrating the customer chat widget UI beyond CSS token compatibility
- Adding dark mode (token layer enables it later, but no dark-mode styles in this change)
- Migrating form layout to shadcn `FieldGroup`/`Field` (addresses only primitive components and UX polish)

## Decisions

### Decision 1: shadcn/ui init strategy — new `components.json` in `frontend/`

**Decision:** Run `npx shadcn@latest init` inside `frontend/` to create `frontend/components.json`. All shadcn component files will be placed at `frontend/src/components/ui/`.

**Rationale:** The project is not a monorepo and has a single frontend package at `frontend/`. Running init there follows the standard Vite SPA setup. The existing `frontend/src/components/ui/index.tsx` is replaced wholesale — its named exports are deleted and replaced by the individual shadcn component files (`button.tsx`, `card.tsx`, etc.) that shadcn init generates.

**Alternative considered:** Keep the hand-rolled barrel and shim shadcn components through it. Rejected — it creates an indirection layer with no benefit and prevents IDE auto-import of individual components.

### Decision 2: CSS design tokens — extend `frontend/src/index.css`, not a new file

**Decision:** Add `@theme inline { ... }` blocks with CSS custom properties directly to `frontend/src/index.css` (the existing single CSS file). shadcn/ui's CSS variable block (`--background`, `--foreground`, `--primary`, etc.) is added here alongside the Tailwind v4 import.

**Rationale:** Tailwind v4 uses CSS-first configuration. The project has exactly one CSS file. Creating a second file would require changing the Vite entry or adding an import chain. shadcn's `init` command writes to whatever CSS file is detected or specified.

**Brand palette decision:** Primary = rose-700 / rose-600 (light), neutral backgrounds (zinc-50/100). This suits a spa/wellness booking product and differentiates from the current gray-900 default. The `--primary` token controls Button default, active nav, badges.

### Decision 3: Sonner replaces custom Toast + manual state

**Decision:** Install `sonner`, add `<Toaster />` once in `AdminLayout`, and replace every `const [toast, setToast] = useState<string | null>(null)` + `<Toast>` pattern with `toast()` calls from `sonner`.

**Rationale:** The custom Toast has no auto-dismiss, no stacking, no position config. At least 8 page components manage their own toast state today. Sonner handles all of this with a single global `<Toaster>`. The existing `useSSE` hook's `toast` state (used for escalation notifications in `AdminLayout`) is also replaced by a direct `toast()` call inside the SSE handler.

**Alternative considered:** Keep the custom Toast and add a queue/timeout. Rejected — reimplements what sonner already solves.

### Decision 4: MultiSelectFilter → shadcn Popover + Command

**Decision:** Replace the hand-rolled `MultiSelectFilter` with a composition of shadcn `Popover` + `Command` + `CommandInput` + `CommandItem` + `Checkbox`. The external API (`label`, `items`, `selected`, `onChange`) remains identical so all call sites require only an import change.

**Rationale:** The hand-rolled version uses raw `document.addEventListener` for click-outside, manual `z-50` stacking, and a raw `<input>` for search. Radix Popover handles dismiss, focus trap, and z-index automatically. Command provides accessible keyboard navigation through the list.

**Note:** The multi-select-filter spec's behavioral requirements (select-all toggle, search filtering, click-outside close, combined filter intersection) are fully preserved — only the implementation changes.

### Decision 5: Skeleton loading — wrap TanStack Query `isLoading` at page level

**Decision:** Each page component checks `isLoading` from its primary `useQuery` hook and renders a `<Skeleton>` grid instead of the real table. Sheet loading states (when fetching detail data) use inline `Skeleton` rows inside the sheet content area.

**Rationale:** TanStack Query already exposes `isLoading`. Adding skeletons at the page level requires minimal structural change — the existing JSX tree is kept intact, only conditional rendering is added above the table.

**Skeleton shape:** For tables, render 5 `Skeleton` rows (matching approximate real row height `h-10`) inside the table container. For sheets, render 3-4 `Skeleton` blocks sized to match the form fields.

### Decision 6: Empty states — inline per-page, not a shared component

**Decision:** Each page renders its own empty state markup (an icon + heading + subtext) inline when `data.length === 0 && !isLoading`. No shared `<EmptyState>` wrapper component is introduced.

**Rationale:** Empty state copy is specific per page ("No employees found", "No appointments match your filters"). A shared component would need too many props to be useful. Inline markup using `lucide-react` icons stays simple and readable.

### Decision 7: AlertDialog replaces window.confirm()

**Decision:** Add shadcn `AlertDialog` to the project. Each page that uses `window.confirm()` gets a local `confirmState: { open: boolean; onConfirm: () => void; message: string }` state object. Destructive action handlers set this state; the `AlertDialog` renders with the stored `onConfirm` callback.

**Rationale:** `window.confirm()` blocks the JS thread, cannot be styled, and fails in some embedded contexts. An `AlertDialog` is already the correct shadcn component for destructive confirmations and requires no new dependencies beyond what shadcn init provides.

### Decision 8: Dead file cleanup — delete not archive

**Decision:** Hard-delete `frontend/src/App.tsx`, `frontend/src/App.css`, `frontend/src/main.tsx`, `frontend/src/assets/react.svg`, `frontend/src/assets/vite.svg`. These are Vite scaffold files that are not imported by any live entry point.

**Verification:** `frontend/index.html` references `src/pages/admin/App.tsx` directly (not `src/main.tsx`), and `frontend/chat.html` references `src/pages/chat/main.tsx`. The root `src/main.tsx` and `src/App.tsx` are truly orphaned.

## Risks / Trade-offs

- **Call-site churn** → All ~15 page components import from `components/ui`. Replacing the barrel with individual shadcn files means every import path changes. Mitigation: re-export all shadcn components from a new barrel `frontend/src/components/ui/index.ts` so existing `import { Button } from "../../components/ui"` paths keep working during migration; remove the barrel as a cleanup step after all pages are verified.

- **shadcn init may prompt interactively** → Running `npx shadcn@latest init` non-interactively requires `--yes` and explicit flags (`--base-color`, `--css-variables`). Mitigation: use `npx shadcn@latest init --yes` with the correct flags, or answer prompts manually and document the chosen options.

- **Tailwind v4 + shadcn compatibility** → shadcn's default init assumes Tailwind v3 config file. Tailwind v4 (CSS-first) is supported but requires the `--tailwind-version 4` flag or manual CSS variable setup. Mitigation: verify the generated `index.css` uses `@theme inline` blocks, not `tailwind.config.js` extensions.

- **Sonner + SSE toast deduplication** → The current `useSSE` hook debounces escalation events and stores a single `toast` string. Migrating to `toast()` calls removes the deduplication. Mitigation: call `toast.dismiss()` before each new escalation toast, or use a named toast ID so sonner deduplicates automatically.

- **Chat widget CSS isolation** → The customer chat widget has no explicit CSS isolation. Adding shadcn CSS variables to `index.css` (shared file) changes CSS custom property values globally. Mitigation: audit chat widget components to confirm they use Tailwind utility classes (not CSS variables directly); shadcn variables are additive and do not override Tailwind color utilities.

## Migration Plan

1. Run `npx shadcn@latest init` inside `frontend/` — generates `components.json` and updates `index.css`
2. Add all required shadcn components via `npx shadcn@latest add` (button, card, badge, table, sheet, dialog, alert-dialog, skeleton, popover, command, separator, avatar, input)
3. Install `sonner`: `npm install sonner` inside `frontend/`
4. Create re-export barrel `frontend/src/components/ui/index.ts` pointing to shadcn files — existing import paths continue to resolve
5. Delete `frontend/src/components/ui/index.tsx` (the old hand-rolled file)
6. Update `AdminLayout`: add Lucide icons to nav items, swap `<Toast>` for `<Toaster>` from sonner, update escalation toast call
7. Update each page component: skeleton loading, empty states, AlertDialog for confirms, updated imports
8. Replace `MultiSelectFilter` with Popover+Command composition
9. Delete dead scaffold files
10. Run `npm run build` to verify no TypeScript errors or missing imports

**Rollback:** The hand-rolled `index.tsx` is in version control. Reverting is a single file restore + `npm uninstall` of added packages.

## Open Questions

- Should the brand primary color be rose (warm, feminine, spa-appropriate) or a more neutral slate-blue (professional, gender-neutral)? This affects the `--primary` CSS variable choice. **Default assumption: rose-700** unless directed otherwise.
- Should `sonner` toasts appear bottom-right (current custom Toast position) or bottom-center (sonner default)? **Default assumption: bottom-right** to match existing muscle memory.
- Does `@tanstack/react-table` get removed from `package.json` in this change, or left for a future migration? **Default assumption: leave it** — removal is a separate concern and carries no visual impact.
