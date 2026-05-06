## ADDED Requirements

### Requirement: Destructive actions use AlertDialog instead of window.confirm()
All destructive or irreversible actions in the admin SPA that currently call `window.confirm()` SHALL be replaced with a shadcn/ui `AlertDialog`. Each page that has destructive actions SHALL maintain a local `confirmState` object with shape `{ open: boolean; message: string; onConfirm: () => void }`. Clicking a destructive action button SHALL set this state to open with the appropriate message and callback. The `AlertDialog` SHALL render once per page, driven by this state.

The `AlertDialog` SHALL contain:
- An `AlertDialogTitle` with the action name (e.g. "Deactivate Employee")
- An `AlertDialogDescription` with the specific warning message
- A cancel button (`AlertDialogCancel`) labelled "Cancel"
- A confirm button (`AlertDialogAction`) labelled with the destructive action (e.g. "Deactivate", "Delete", "Remove") styled with `variant="destructive"`

The following destructive actions SHALL be migrated:

| Page | Action | Dialog title | Confirm button label |
|---|---|---|---|
| Employees | Deactivate employee | Deactivate Employee | Deactivate |
| Employees | Reactivate employee | Reactivate Employee | Reactivate |
| Employees | Delete leave record | Delete Leave | Delete |
| Services | Deactivate service | Deactivate Service | Deactivate |
| Customers | Deactivate customer | Deactivate Customer | Deactivate |
| Customers | Delete staff note | Delete Note | Delete |
| Outlets | Remove employee from outlet | Remove Employee | Remove |
| Closures | Delete closure | Delete Closure | Delete |
| Users | Delete user | Delete User | Delete |
| Blasts | Cancel in-progress blast | Cancel Blast | Cancel Blast |

#### Scenario: Destructive action opens AlertDialog
- **WHEN** an admin clicks a destructive action button (e.g. "Deactivate" on an employee row)
- **THEN** an `AlertDialog` opens with the action title, warning message, and Cancel / confirm buttons — no browser native dialog appears

#### Scenario: Confirm button executes the action
- **WHEN** the admin clicks the confirm button inside the `AlertDialog`
- **THEN** the AlertDialog closes and the destructive API call is made

#### Scenario: Cancel button aborts the action
- **WHEN** the admin clicks "Cancel" inside the `AlertDialog`
- **THEN** the dialog closes and no API call is made; the record is unchanged

#### Scenario: Pressing Escape aborts the action
- **WHEN** the `AlertDialog` is open and the admin presses the Escape key
- **THEN** the dialog closes and no API call is made

### Requirement: No window.confirm() calls remain in the codebase
After this change, no file under `frontend/src/` SHALL contain a call to `window.confirm()`.

#### Scenario: Codebase search finds no window.confirm
- **WHEN** the codebase under `frontend/src/` is searched for `window.confirm`
- **THEN** zero matches are found
