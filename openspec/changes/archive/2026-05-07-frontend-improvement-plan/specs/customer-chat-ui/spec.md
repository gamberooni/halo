## MODIFIED Requirements

### Requirement: Customer chat UI is a React entry point in the Vite project
The customer chat UI SHALL be the `chat.html` entry point in the Vite project. It SHALL be served by FastAPI at `/chat`. The page has no sidebar or navigation — it is a full-screen chat interface. The chat widget SHALL continue to function correctly after shadcn/ui CSS custom properties are added to `frontend/src/index.css`. The chat widget's visual styles SHALL NOT depend on CSS custom property values introduced by shadcn/ui (e.g. `--primary`, `--background`) — all chat widget styles SHALL use Tailwind utility classes directly, ensuring the widget is unaffected by token changes.

#### Scenario: Chat widget renders correctly after design token migration
- **WHEN** shadcn/ui CSS variables are present in `frontend/src/index.css`
- **THEN** the customer chat widget's visual appearance (bubble colors, input, layout) is unchanged from before the migration

#### Scenario: Chat widget entry point is unaffected by admin component changes
- **WHEN** `frontend/src/components/ui/index.tsx` is replaced by shadcn component files
- **THEN** the chat widget builds and renders without errors (it does not import from `components/ui`)
