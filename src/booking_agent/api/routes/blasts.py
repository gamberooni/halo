from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.api.deps import (
    get_db,
    get_current_user,
    require_staff,
)
from booking_agent.api.models.blasts import (
    BlastCreate,
    BlastDetailOut,
    BlastOut,
    BlastRecipientOut,
    BlastUpdate,
    BlastAnalyticsSummary,
    MediaUploadOut,
)
from booking_agent.api.models.errors import ErrorDetail
from booking_agent.domain.blasts.dao import BlastDAO, BlastRecipientDAO
from booking_agent.domain.blasts.service import BlastService
from booking_agent.settings import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/blasts", tags=["blasts"], dependencies=[Depends(require_staff)])


@router.get("")
async def list_blasts(
    limit: int = 50,
    status: str | None = None,
    session: AsyncSession = Depends(get_db),
) -> list[BlastOut]:
    dao = BlastDAO(session)
    blasts = await dao.list_all(limit=limit, status_filter=status)
    return [BlastOut.from_domain(b) for b in blasts]


@router.get("/{blast_id}")
async def get_blast(
    blast_id: str,
    session: AsyncSession = Depends(get_db),
) -> BlastDetailOut:
    blast_dao = BlastDAO(session)
    recipient_dao = BlastRecipientDAO(session)

    blast = await blast_dao.get_by_id(blast_id)
    if blast is None:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                code="NOT_FOUND", message=f"Blast {blast_id} not found"
            ).model_dump(),
        )

    recipients = await recipient_dao.list_by_blast(blast_id)
    recipient_outs = [BlastRecipientOut.from_domain(r) for r in recipients]

    sent = blast.sent_count
    failed = blast.failed_count
    skipped = blast.skipped_count
    delivered = sum(1 for r in recipients if r.delivery_status == "delivered")
    read = sum(1 for r in recipients if r.delivery_status == "read")
    total_sent = sent if sent > 0 else 1
    delivered_pct = round(delivered / total_sent * 100, 1) if total_sent > 0 else 0.0
    read_pct = round(read / total_sent * 100, 1) if total_sent > 0 else 0.0

    return BlastDetailOut(
        blast=BlastOut.from_domain(blast),
        recipients=recipient_outs,
        analytics_summary=BlastAnalyticsSummary(
            sent_count=sent,
            delivered_count=delivered,
            read_count=read,
            failed_count=failed,
            skipped_count=skipped,
            delivered_pct=delivered_pct,
            read_pct=read_pct,
        ),
    )


@router.post("", status_code=201)
async def create_blast(
    body: BlastCreate,
    session: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
) -> BlastOut:
    svc = BlastService(session)
    blast = await svc.create_blast(
        platform=body.platform,
        message_type=body.message_type,
        message_body=body.message_body,
        template_name=body.template_name,
        template_variables=body.template_variables,
        media_url=body.media_url,
        media_id=body.media_id,
        buttons=body.buttons,
        cards=body.cards,
        filter_criteria=body.filter_criteria,
        manual_customer_ids=body.manual_customer_ids,
        draft=body.draft,
        created_by=user.id,
    )

    if not body.draft:
        from booking_agent.domain.blasts._dispatch import dispatch_blast_workflow
        from dbos import DBOS

        await DBOS.start_workflow_async(dispatch_blast_workflow, blast.id)

    return BlastOut.from_domain(blast)


@router.patch("/{blast_id}")
async def update_blast(
    blast_id: str,
    body: BlastUpdate,
    session: AsyncSession = Depends(get_db),
) -> BlastOut:
    svc = BlastService(session)
    try:
        dumped = body.model_dump(exclude_none=True)
        update_fields = {k: v for k, v in dumped.items() if v is not None}
        blast = await svc.update_draft(blast_id, **update_fields)
    except ValueError as e:
        if "not a draft" in str(e).lower():
            raise HTTPException(
                status_code=409,
                detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
            ) from e
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e

    return BlastOut.from_domain(blast)


@router.post("/{blast_id}/send")
async def send_blast(
    blast_id: str,
    session: AsyncSession = Depends(get_db),
) -> BlastOut:
    svc = BlastService(session)
    try:
        blast = await svc.send_draft(blast_id)
    except ValueError as e:
        if "not a draft" in str(e).lower():
            raise HTTPException(
                status_code=409,
                detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
            ) from e
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e

    from booking_agent.domain.blasts._dispatch import dispatch_blast_workflow
    from dbos import DBOS

    await DBOS.start_workflow_async(dispatch_blast_workflow, blast.id)

    return BlastOut.from_domain(blast)


@router.post("/media")
async def upload_media(
    file: UploadFile,
) -> MediaUploadOut:
    if settings.storage is None:
        raise HTTPException(
            status_code=503,
            detail=ErrorDetail(
                code="SERVICE_UNAVAILABLE", message="Storage is not configured"
            ).model_dump(),
        )

    from booking_agent.integrations.storage.client import StorageClient

    content_type = file.content_type or "application/octet-stream"
    data = await file.read()
    import uuid

    key = f"blasts/{uuid.uuid4()}/{file.filename or 'media'}"

    storage_client = StorageClient(settings.storage)
    media_url = await storage_client.upload_file(key, data, content_type)

    media_id = None
    if settings.meta is not None:
        try:
            from booking_agent.integrations.meta.client import MetaClient, Platform
            import httpx

            page_tokens = settings.meta.page_access_tokens
            phone_ids = settings.meta.phone_number_ids
            token = list(page_tokens.values())[0] if page_tokens else ""
            phone_number_id = list(phone_ids.values())[0] if phone_ids else None

            if token:
                async with httpx.AsyncClient(
                    base_url="https://graph.facebook.com", timeout=30.0
                ) as client:
                    meta_client = MetaClient(
                        _client=client,
                        graph_api_version=settings.meta.graph_api_version,
                    )
                    media_id = await meta_client.upload_media(
                        Platform.WHATSAPP, data, content_type, token, phone_number_id
                    )
        except Exception:
            logger.warning("Media upload to Meta failed, returning only storage URL", exc_info=True)

    return MediaUploadOut(
        media_url=media_url,
        media_id=media_id,
        content_type=content_type,
    )
