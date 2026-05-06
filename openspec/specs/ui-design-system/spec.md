## ADDED Requirements

### Requirement: shadcn/ui is initialized in the frontend project
The system SHALL have a `frontend/components.json` file produced by `npx shadcn@latest init`. The `components.json` SHALL configure component output to `frontend/src/components/ui/`, use the `radix` base, and target Tailwind v4 CSS variables. The old hand-rolled `frontend/src/components/ui/index.tsx` barrel SHALL be deleted after all shadcn component files are in place.

#### Scenario: components.json exists after init
- **WHEN** `npx shadcn@latest init` is run inside `frontend/`
- **THEN** `frontend/components.json` exists and `frontend/src/components/ui/` contains individual component files (e.g. `button.tsx`, `card.tsx`)

#### Scenario: Old barrel is gone
- **WHEN** the migration is complete
- **THEN** `frontend/src/components/ui/index.tsx` (the hand-rolled file) does not exist

### Requirement: CSS design tokens are defined in frontend/src/index.css
The system SHALL define shadcn/ui CSS custom properties (`--background`, `--foreground`, `--primary`, `--primary-foreground`, `--secondary`, `--secondary-foreground`, `--muted`, `--muted-foreground`, `--accent`, `--accent-foreground`, `--destructive`, `--destructive-foreground`, `--border`, `--input`, `--ring`, `--radius`) inside `frontend/src/index.css` using a Tailwind v4 `@theme inline` or `:root` block. No additional CSS files SHALL be created.

#### Scenario: Primary brand color is rose-based
- **WHEN** the design tokens are applied
- **THEN** the `--primary` CSS variable resolves to a rose/pink hue (approximately `oklch(0.45 0.16 15)` or equivalent rose-700) suitable for a spa/wellness product

#### Scenario: Tokens are available app-wide
- **WHEN** any component in `frontend/src/pages/` uses `bg-primary` or `text-primary-foreground`
- **THEN** the rose brand color renders correctly in both admin and chat widget entry points

### Requirement: shadcn/ui Radix-backed components replace all hand-rolled primitives
The following shadcn/ui components SHALL be installed and used in place of the hand-rolled equivalents: `Button`, `Input`, `Card` / `CardHeader` / `CardTitle` / `CardContent` / `CardFooter`, `Badge`, `Table` / `TableHeader` / `TableBody` / `TableRow` / `TableHead` / `TableCell`, `Sheet` / `SheetContent` / `SheetHeader` / `SheetTitle`, `Dialog` / `DialogContent` / `DialogHeader` / `DialogTitle`, `Skeleton`, `AlertDialog`, `Separator`, `Popover`, `Command`.

#### Scenario: Button renders with brand primary
- **WHEN** `<Button>` is rendered with no variant prop
- **THEN** it uses the `--primary` CSS variable for background and is keyboard-focusable with a visible focus ring

#### Scenario: Sheet has animated entrance
- **WHEN** a Sheet is opened (e.g. employee edit panel)
- **THEN** it slides in from the right with a smooth transition provided by Radix/shadcn

#### Scenario: Dialog traps focus
- **WHEN** a Dialog is open
- **THEN** keyboard focus is trapped inside the dialog and Tab cycles through focusable elements within it

#### Scenario: Card uses full composition
- **WHEN** a Card component is rendered
- **THEN** it uses `CardHeader`, `CardTitle`, `CardContent` sub-components rather than dumping all content directly into a single container

### Requirement: Dead Vite scaffold files are removed
The files `frontend/src/App.tsx`, `frontend/src/App.css`, `frontend/src/main.tsx`, `frontend/src/assets/react.svg`, and `frontend/src/assets/vite.svg` SHALL be deleted. No live entry point SHALL reference these files after removal.

#### Scenario: Build succeeds after deletion
- **WHEN** the scaffold files are deleted and `npm run build` is executed inside `frontend/`
- **THEN** the build completes without errors referencing the deleted files

#### Scenario: No orphaned imports
- **WHEN** the codebase is searched for imports of `App.css`, `src/main.tsx`, `react.svg`, or `vite.svg`
- **THEN** no results are found in any live source file
