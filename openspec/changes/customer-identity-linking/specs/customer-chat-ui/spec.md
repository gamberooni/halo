## MODIFIED Requirements

### Requirement: Email gate resolves primary identity on customer lookup
On first load, the customer chat UI SHALL display an email + name form (Shadcn Card). On submit, it SHALL first call `GET /customers?email={email}` to look up the existing customer. If a customer is found and is an alias linked to a primary, the UI SHALL use the primary's `id` for the conversation. If no customer exists, it SHALL call `POST /customers` to create one. Finally, it SHALL call `POST /chat/conversations` with `platform="web"` and the resolved customer ID. On success, the conversation thread view is shown and the `conversation_id` is stored in `sessionStorage`.

#### Scenario: Returning customer in same browser session
- **WHEN** a customer refreshes the page and `sessionStorage` contains a `conversation_id`
- **THEN** the email gate is skipped and the conversation thread is shown directly

#### Scenario: New customer submits email
- **WHEN** the customer submits their name and email and no existing customer is found
- **THEN** a new customer is created, a conversation is created with that customer ID, and the chat thread renders

#### Scenario: Existing customer with linked primary
- **WHEN** the customer submits an email that matches a linked alias (customer B linked to primary A)
- **THEN** the conversation is created with primary A's customer ID, ensuring the agent sees the unified identity
