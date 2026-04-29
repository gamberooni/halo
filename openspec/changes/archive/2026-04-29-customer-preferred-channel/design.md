## Context

The `Customer` model currently has `name`, `email`, `phone`, and `is_active`. There is no field recording which messaging platform the customer prefers or last used. The Meta webhook handler creates or retrieves the customer on every inbound message but does not update any channel preference. Staff who want to follow up with a customer have no signal in the UI about whether to use WhatsApp, Messenger, or Instagram.

The `conversations` table records every platform interaction, so the data to derive a preference already exists — it just isn't surfaced on the customer record.

## Goals / Non-Goals

**Goals:**
- Add `preferred_channel: Platform | None` to the `Customer` domain model and DB
- Auto-detect: on every inbound Meta webhook message, set `preferred_channel` to the message's platform if it is not already set
- Manual override: staff can set or clear `preferred_channel` via `PATCH /customers/{id}`
- Auto-detect does not overwrite a manually-set preference (once a staff member sets it, inbound messages no longer change it)
- Surface preferred channel as a badge in the customer insights panel
- Use preferred channel as the default platform hint in blast recipient selection

**Non-Goals:**
- Inferring preferred channel from historical data retroactively (only forward-looking from when the feature ships)
- Preferred channel for web-only customers (field stays `None`)
- Multi-channel preference ranking (single preferred channel only)

## Decisions

### 1. `preferred_channel_manual: bool` flag to distinguish auto-detect from override

**Choice**: Add two columns to `customers`: `preferred_channel: str | None` and `preferred_channel_manual: bool` (default `False`). When `preferred_channel_manual=False`, the inbound webhook may update `preferred_channel`. When `True`, the webhook skips the update.

When a staff member sets `preferred_channel` via `PATCH /customers/{id}`, `preferred_channel_manual` is set to `True`. When staff explicitly clears it (sets to `null`), `preferred_channel_manual` is reset to `False`, re-enabling auto-detect.

**Rationale**: Without a flag, there is no way to distinguish "auto-detected WhatsApp" from "staff explicitly chose WhatsApp". If a customer subsequently messages on Instagram, should the preference flip? With the flag, the answer is clear: only flip if it wasn't manually set.

**Alternatives considered**:
- Single `preferred_channel` column, always overwritten by latest inbound — loses the manual override intent. Rejected.
- Separate `preferred_channel_source: Literal["auto", "manual"]` enum column — equivalent to a bool but more verbose. Rejected in favour of simplicity.

### 2. Inbound webhook updates preferred_channel after customer is resolved

**Choice**: In the webhook handler, after `CustomerService.get_or_create()` resolves the customer, call `CustomerService.set_preferred_channel_if_unset(customer_id, platform)`. This method checks `preferred_channel_manual`; if `False`, it updates `preferred_channel` to the current platform only if it differs.

The update is fire-and-forget within the same request (not a background task) — it is a single indexed UPDATE and adds negligible latency.

**Rationale**: Updating in-request keeps the preferred channel fresh without extra async machinery. The condition (`preferred_channel_manual=False AND preferred_channel != new_platform`) means most calls are no-ops after the first message.

### 3. `CustomerOut` exposes `preferred_channel` and `preferred_channel_manual`

**Choice**: Both fields are included in `CustomerOut`. The frontend uses `preferred_channel_manual` to render a "(manual)" label on the badge and to decide whether to show a "Reset to auto" action.

**Rationale**: Staff need to know whether the channel shown is auto-detected or explicitly set, so they can trust it appropriately.

### 4. No migration for existing customers

**Choice**: The Alembic migration adds `preferred_channel` as `NULL` and `preferred_channel_manual` as `FALSE` for all existing rows. No backfill is run — existing customers start with no preference and acquire one on their next inbound message.

**Rationale**: Backfilling by querying `conversations` and picking the most recent platform is possible but adds migration complexity. The cost of starting fresh is low — most customers will message again soon.

## Risks / Trade-offs

- **[Customer messages on multiple platforms]** → Auto-detect only sets the channel once (first inbound after deploy). If a customer later switches to a different platform, `preferred_channel` becomes stale unless staff corrects it or the customer sends a new message and `preferred_channel_manual=False`. Mitigation: the auto-detect could be updated to always update when `preferred_channel_manual=False`. Current plan is first-inbound-wins for simplicity; can be changed without a schema change.
- **[preferred_channel_manual adds UI complexity]** → Two fields instead of one requires a slightly more complex edit control. Mitigation: the "Reset to auto" action is a single clear button in the Sheet; acceptable UX overhead.

## Resolved Questions

- **preferred_channel in blast routing**: `preferred_channel` is surfaced as a display hint in the blast recipient list (e.g. a badge showing each customer's preferred channel) but does not constrain or auto-select the blast platform. Blast composition always requires explicit platform selection by staff. `preferred_channel` informs that decision but does not enforce it. For appointment update notifications (which route to a single customer), `preferred_channel` is used as the primary routing hint if set, falling back to the customer's most recent conversation platform if `None`.
