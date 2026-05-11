# halo — Admin SPA

React 19 + Vite + TypeScript admin interface for the booking agent system.

## Setup

```bash
cp .env.example .env     # copy and customize as needed
npm install
npm run dev              # Vite dev server (port 5173)
```

## Test

```bash
npm test                 # vitest run (504 tests)
npm run test:watch       # vitest in watch mode
```

Tests use `jsdom` via vitest with `@testing-library/react`. The test setup
monkey-patches `ResizeObserver` and `scrollIntoView` in `src/test/setup.ts`.

## Lint & Type Check

```bash
npm run lint             # eslint
npx tsc -b --noEmit      # TypeScript type check
```

## API Client

```bash
make orval               # Regenerate from http://localhost:8000/openapi.json
```

## Build

```bash
npm run build            # tsc -b + vite build → frontend/dist/
```

The build produces two entry points:
- `index.html` — admin/outlet/staff SPA
- `chat.html` — customer-facing chat widget
