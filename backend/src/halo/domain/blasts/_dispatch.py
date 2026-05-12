from __future__ import annotations

import logging
from datetime import datetime, UTC

import httpx
from dbos import DBOS

from halo.domain.blasts.models import BlastStatus, RecipientStatus
from halo.exceptions import NotFoundError
from halo.integrations.meta.client import MetaClient, MetaClientError
from halo.domain.chat.models import Platform
from halo.settings import settings

logger = logging.getLogger(__name__)

_META_HTTP_TIMEOUT = 30.0


@DBOS.workflow()
async def dispatch_blast_workflow(blast_id: str) -> None:
    await _update_blast_status_step(blast_id, BlastStatus.SENDING)

    recipients = await _list_pending_recipients_step(blast_id)

    sleep_interval = 1.0 / settings.meta.blast_messages_per_second if settings.meta else 0.05

    sent_count = 0
    failed_count = 0

    for recipient in recipients:
        try:
            await _send_recipient_step(recipient["id"], blast_id)
            sent_count += 1
        except (MetaClientError, httpx.HTTPError) as e:
            logger.warning(
                "Failed to send blast %s to recipient %s: %s",
                blast_id,
                recipient["id"],
                e,
            )
            failed_count += 1

        await DBOS.sleep_async(sleep_interval)

    await _finalize_blast_step(blast_id, sent_count, failed_count, BlastStatus.COMPLETE)


@DBOS.step()
async def _update_blast_status_step(blast_id: str, status: str) -> None:
    from halo.api.deps import _get_db_instance
    from halo.domain.blasts.dao import BlastDAO

    db = _get_db_instance()
    session = db.session()
    try:
        dao = BlastDAO(session)
        await dao.update_status(blast_id, status)
    finally:
        await session.close()


@DBOS.step()
async def _list_pending_recipients_step(blast_id: str) -> list[dict]:
    from halo.api.deps import _get_db_instance
    from halo.domain.blasts.dao import BlastRecipientDAO
    from halo.domain.blasts.models import RecipientStatus as RS

    db = _get_db_instance()
    session = db.session()
    try:
        dao = BlastRecipientDAO(session)
        all_recipients = await dao.list_by_blast(blast_id)
        return [{"id": r.id} for r in all_recipients if r.status in (RS.PENDING, RS.FAILED)]
    finally:
        await session.close()


@DBOS.step()
async def _send_recipient_step(recipient_id: str, blast_id: str) -> None:
    from halo.api.deps import _get_db_instance
    from halo.domain.blasts.dao import BlastDAO, BlastRecipientDAO

    db = _get_db_instance()
    session = db.session()
    try:
        blast_dao = BlastDAO(session)
        recipient_dao = BlastRecipientDAO(session)

        blast = await blast_dao.get_by_id(blast_id)
        if blast is None:
            raise NotFoundError(f"Blast {blast_id} not found")

        from halo.infrastructure.orm import BlastRecipient as BlastRecipientORM

        row = await session.get(BlastRecipientORM, recipient_id)
        if row is None:
            raise NotFoundError(f"Recipient {recipient_id} not found in blast {blast_id}")
        recipient = row
        if recipient.blast_id != blast_id:
            raise NotFoundError(f"Recipient {recipient_id} not found in blast {blast_id}")

        if recipient.status == RecipientStatus.SENT:
            return
        if recipient.status == RecipientStatus.SKIPPED:
            return

        if settings.meta is None:
            raise MetaClientError("Meta integration not configured")

        token = _resolve_token(blast.filter_criteria, settings.meta.page_access_tokens)
        phone_number_id = _resolve_phone_number_id(
            blast.filter_criteria, settings.meta.phone_number_ids
        )
        target_id = recipient.platform_conversation_id or recipient.customer_id or ""
        if not target_id:
            raise MetaClientError("No recipient identifier available")

        async with httpx.AsyncClient(
            base_url="https://graph.facebook.com", timeout=_META_HTTP_TIMEOUT
        ) as client:
            meta_client = MetaClient(
                _client=client,
                graph_api_version=(settings.meta.graph_api_version if settings.meta else "v21.0"),
            )

            await meta_client.send_blast_message(
                Platform(blast.platform),
                target_id,
                blast.message_type,
                blast.message_body,
                blast.template_name,
                blast.template_variables,
                blast.media_url,
                blast.media_id,
                blast.buttons,
                blast.cards,
                token,
                phone_number_id,
            )

        await recipient_dao.update_status(
            recipient_id,
            status=RecipientStatus.SENT,
            sent_at=datetime.now(UTC),
        )
    finally:
        await session.close()


@DBOS.step()
async def _finalize_blast_step(
    blast_id: str, sent_count: int, failed_count: int, status: str
) -> None:
    from halo.api.deps import _get_db_instance
    from halo.domain.blasts.dao import BlastDAO

    db = _get_db_instance()
    session = db.session()
    try:
        dao = BlastDAO(session)
        await dao.update_counts(
            blast_id,
            sent_count=sent_count,
            failed_count=failed_count,
            status=status,
        )
    finally:
        await session.close()


def _resolve_token(
    filter_criteria: dict | None,
    page_access_tokens: dict[str, str],
) -> str:
    if filter_criteria and filter_criteria.get("page_id"):
        token = page_access_tokens.get(filter_criteria["page_id"])
        if token:
            return token
    if page_access_tokens:
        return list(page_access_tokens.values())[0]
    raise MetaClientError("No access token available")


def _resolve_phone_number_id(
    filter_criteria: dict | None,
    phone_number_ids: dict[str, str],
) -> str | None:
    if filter_criteria and filter_criteria.get("page_id"):
        return phone_number_ids.get(filter_criteria["page_id"])
    if phone_number_ids:
        return list(phone_number_ids.values())[0]
    return None
