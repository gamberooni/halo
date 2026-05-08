from __future__ import annotations


from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from halo.api.deps import (
    get_current_user,
    get_customer_service,
    get_db,
    require_outlet_admin_or_admin,
    require_staff,
)
from halo.api.models.customers import (
    CustomerCreate,
    CustomerInsightsOut,
    CustomerLinkOut,
    CustomerNoteCreate,
    CustomerNoteOut,
    CustomerNoteUpdate,
    CustomerOut,
    CustomerProfileOut,
    CustomerSearchOut,
    CustomerUpdate,
    MergeDismissRequest,
    MergeExecuteRequest,
    MergeFlagRequest,
    MergePreviewOut,
    MergePreviewRequest,
    MergeScanResult,
    MergeSuggestionOut,
)
from halo.api.models.errors import ErrorDetail
from halo.domain.auth.models import User
from halo.domain.customers.dao import CustomerLinkDAO
from halo.domain.customers.detection import DuplicateDetectionService
from halo.domain.customers.insights import CustomerInsightsService
from halo.domain.customers.merge_service import CustomerMergeService
from halo.domain.customers.service import CustomerService
from halo.domain.customers.suggestion_store import MergeSuggestionDAO
from halo.infrastructure.orm import User as UserORM

router = APIRouter(prefix="/customers", tags=["customers"], dependencies=[Depends(require_staff)])


@router.get("", dependencies=[Depends(require_outlet_admin_or_admin)])
async def list_customers(
    include_inactive: bool = False,
    email: str | None = None,
    search: str | None = None,
    service: CustomerService = Depends(get_customer_service),
    session: AsyncSession = Depends(get_db),
) -> list[CustomerSearchOut]:
    if email is not None:
        customer = await service._dao.get_by_email(email)
        if customer is None:
            return []
        link_dao = CustomerLinkDAO(session)
        link_info = await _get_link_info(customer.id, service, link_dao)
        return [CustomerSearchOut.from_domain_with_link(customer, link_info)]
    if search is not None:
        results = await _search_customers(search, service, session)
        return results
    customers = await service.list(include_inactive=include_inactive)
    return [CustomerSearchOut.from_domain_with_link(c) for c in customers]


async def _search_customers(
    query: str, service: CustomerService, session: AsyncSession
) -> list[CustomerSearchOut]:
    link_dao = CustomerLinkDAO(session)
    seen = set()
    results = []

    by_name = await service._dao.search_by_name(query)
    for c in by_name:
        if c.id not in seen:
            seen.add(c.id)
            link_info = await _get_link_info(c.id, service, link_dao)
            if link_info is not None:
                primary = await service._dao.get_by_id(link_info["id"])
                if primary is not None:
                    results.append(CustomerSearchOut.from_domain_with_link(c, link_info))
            else:
                results.append(CustomerSearchOut.from_domain_with_link(c))

    by_phone = await service._dao.search_by_phone(query)
    for c in by_phone:
        if c.id not in seen:
            seen.add(c.id)
            link_info = await _get_link_info(c.id, service, link_dao)
            if link_info is not None:
                results.append(CustomerSearchOut.from_domain_with_link(c, link_info))
            else:
                results.append(CustomerSearchOut.from_domain_with_link(c))

    by_email = await service._dao.get_by_email(query)
    if by_email is not None and by_email.id not in seen:
        link_info = await _get_link_info(by_email.id, service, link_dao)
        if link_info is not None:
            results.append(CustomerSearchOut.from_domain_with_link(by_email, link_info))
        else:
            results.append(CustomerSearchOut.from_domain_with_link(by_email))

    return results


async def _get_link_info(
    customer_id: str, service: CustomerService, link_dao: CustomerLinkDAO
) -> dict | None:
    is_linked = await link_dao.is_linked(customer_id)
    if is_linked:
        link = await link_dao.get_link(customer_id)
        if link is not None:
            primary = await service._dao.get_by_id(link.primary_customer_id)
            if primary is not None:
                return {"id": primary.id, "name": primary.name}
    return None


@router.post("", status_code=201)
async def create_customer(
    body: CustomerCreate,
    service: CustomerService = Depends(get_customer_service),
) -> CustomerOut:
    try:
        customer = await service.create(
            name=body.name, email=body.email, phone=body.phone, notes=body.notes
        )
    except Exception as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e
    return CustomerOut.from_domain(customer)


@router.get("/{customer_id}")
async def get_customer(
    customer_id: str,
    service: CustomerService = Depends(get_customer_service),
) -> CustomerOut:
    try:
        customer = await service.get(customer_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return CustomerOut.from_domain(customer)


@router.patch("/{customer_id}")
async def update_customer(
    customer_id: str,
    body: CustomerUpdate,
    service: CustomerService = Depends(get_customer_service),
) -> CustomerOut:
    try:
        customer = await service.update(
            customer_id,
            name=body.name,
            email=body.email,
            phone=body.phone,
            preferred_channel=body.preferred_channel,
            clear_preferred_channel=body.clear_preferred_channel,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return CustomerOut.from_domain(customer)


@router.delete("/{customer_id}")
async def deactivate_customer(
    customer_id: str,
    service: CustomerService = Depends(get_customer_service),
) -> CustomerOut:
    try:
        await service.deactivate(customer_id)
        customer = await service.get(customer_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return CustomerOut.from_domain(customer)


@router.post("/{customer_id}/reactivate")
async def reactivate_customer(
    customer_id: str,
    service: CustomerService = Depends(get_customer_service),
) -> CustomerOut:
    try:
        await service.reactivate(customer_id)
        customer = await service.get(customer_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return CustomerOut.from_domain(customer)


# --- Staff Notes ---


@router.get("/{customer_id}/notes")
async def list_notes(
    customer_id: str,
    service: CustomerService = Depends(get_customer_service),
    session: AsyncSession = Depends(get_db),
) -> list[CustomerNoteOut]:
    notes = await service.list_notes(customer_id)
    results = []
    for note in notes:
        author_name: str | None = None
        if note.author_id:
            user_row = await session.get(UserORM, note.author_id)
            if user_row:
                author_name = user_row.email
        results.append(CustomerNoteOut.from_domain(note, author_name=author_name))
    return results


@router.post("/{customer_id}/notes", status_code=201)
async def create_note(
    customer_id: str,
    body: CustomerNoteCreate,
    service: CustomerService = Depends(get_customer_service),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> CustomerNoteOut:
    try:
        note = await service.add_note(
            customer_id=customer_id, author_id=current_user.id, content=body.content
        )
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    user_row = await session.get(UserORM, current_user.id)
    author_name = user_row.email if user_row else None
    return CustomerNoteOut.from_domain(note, author_name=author_name)


@router.patch("/{customer_id}/notes/{note_id}")
async def update_note(
    customer_id: str,
    note_id: str,
    body: CustomerNoteUpdate,
    service: CustomerService = Depends(get_customer_service),
) -> CustomerNoteOut:
    try:
        note = await service.update_note(note_id=note_id, content=body.content)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return CustomerNoteOut.from_domain(note)


@router.delete("/{customer_id}/notes/{note_id}", status_code=204)
async def delete_note(
    customer_id: str,
    note_id: str,
    service: CustomerService = Depends(get_customer_service),
) -> Response:
    try:
        await service.delete_note(note_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return Response(status_code=204)


# --- AI Insights ---


@router.get("/{customer_id}/insights")
async def get_insights(
    customer_id: str,
    session: AsyncSession = Depends(get_db),
) -> CustomerInsightsOut:
    svc = CustomerInsightsService(session=session)
    record = await svc.get_insights(customer_id)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message="No insights cached").model_dump(),
        )
    return CustomerInsightsOut.from_domain(record)


@router.post("/{customer_id}/insights/refresh")
async def refresh_insights(
    customer_id: str,
    session: AsyncSession = Depends(get_db),
) -> CustomerInsightsOut:
    svc = CustomerInsightsService(session=session)
    record = await svc.refresh_insights(customer_id)
    return CustomerInsightsOut.from_domain(record)


# --- Merge / Link endpoints ---


@router.post("/merge/preview")
async def merge_preview(
    body: MergePreviewRequest,
    service: CustomerService = Depends(get_customer_service),
    session: AsyncSession = Depends(get_db),
) -> MergePreviewOut:
    try:
        merge_svc = CustomerMergeService(session=session)
        preview = await merge_svc.preview(body.primary_id, body.linked_id)
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=ErrorDetail(code="BAD_REQUEST", message=str(e)).model_dump(),
        ) from e
    return MergePreviewOut(
        primary=CustomerProfileOut(
            id=preview.primary.id,
            name=preview.primary.name,
            email=preview.primary.email,
            phone=preview.primary.phone,
        ),
        linked=CustomerProfileOut(
            id=preview.linked.id,
            name=preview.linked.name,
            email=preview.linked.email,
            phone=preview.linked.phone,
        ),
        appointments=preview.appointments,
        conversations=preview.conversations,
        notes=preview.notes,
        blasts=preview.blasts,
    )


@router.post("/merge/execute")
async def merge_execute(
    body: MergeExecuteRequest,
    service: CustomerService = Depends(get_customer_service),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> CustomerLinkOut:
    try:
        merge_svc = CustomerMergeService(session=session)
        link = await merge_svc.execute(body.primary_id, body.linked_id, current_user.id)
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=ErrorDetail(code="BAD_REQUEST", message=str(e)).model_dump(),
        ) from e
    # Clean up any suggestion for this pair now that it's resolved
    suggestion_dao = MergeSuggestionDAO(session)
    await suggestion_dao.delete_for_pair(body.primary_id, body.linked_id)
    await session.commit()
    return CustomerLinkOut.from_domain(link)


@router.delete("/merge/{linked_customer_id}")
async def merge_unlink(
    linked_customer_id: str,
    service: CustomerService = Depends(get_customer_service),
) -> dict:
    try:
        await service.unlink(linked_customer_id)
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=ErrorDetail(code="BAD_REQUEST", message=str(e)).model_dump(),
        ) from e
    return {"status": "unlinked"}


@router.get("/{customer_id}/linked")
async def get_linked_customers(
    customer_id: str,
    service: CustomerService = Depends(get_customer_service),
) -> list[CustomerOut]:
    try:
        linked = await service.get_linked(customer_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return [CustomerOut.from_domain(c) for c in linked]


@router.post("/merge/flag")
async def flag_merge(
    body: MergeFlagRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> dict:
    dao = MergeSuggestionDAO(session)
    suggestion = await dao.add(
        customer_id=body.primary_id,
        suspected_customer_id=body.suspected_id,
        source="manual",
    )
    await session.commit()
    if suggestion is None:
        return {"status": "already_exists"}
    return {"status": "flagged", "suggestion_id": suggestion.id}


@router.post("/merge/scan", dependencies=[Depends(require_outlet_admin_or_admin)])
async def scan_for_duplicates(
    session: AsyncSession = Depends(get_db),
) -> MergeScanResult:
    svc = DuplicateDetectionService(session=session)
    added = await svc.run()
    return MergeScanResult(added=added)


@router.get("/merge/suggestions", dependencies=[Depends(require_outlet_admin_or_admin)])
async def get_suggestions(
    service: CustomerService = Depends(get_customer_service),
    session: AsyncSession = Depends(get_db),
) -> list[MergeSuggestionOut]:
    dao = MergeSuggestionDAO(session)
    suggestions = await dao.list_active()
    results = []
    for s in suggestions:
        primary_customer = await service._dao.get_by_id(s.customer_id)
        suspected_customer = await service._dao.get_by_id(s.suspected_customer_id)
        results.append(
            MergeSuggestionOut(
                id=s.id,
                customer_id=s.customer_id,
                suspected_customer_id=s.suspected_customer_id,
                source=s.source,
                created_at=s.created_at,
                dismissed_at=s.dismissed_at,
                dismissed_permanently=s.dismissed_permanently,
                primary_profile=CustomerProfileOut(
                    id=primary_customer.id,
                    name=primary_customer.name,
                    email=primary_customer.email,
                    phone=primary_customer.phone,
                )
                if primary_customer
                else None,
                suspected_profile=CustomerProfileOut(
                    id=suspected_customer.id,
                    name=suspected_customer.name,
                    email=suspected_customer.email,
                    phone=suspected_customer.phone,
                )
                if suspected_customer
                else None,
            )
        )
    return results


@router.post(
    "/merge/suggestions/{suggestion_id}/dismiss",
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
async def dismiss_suggestion(
    suggestion_id: str,
    body: MergeDismissRequest,
    session: AsyncSession = Depends(get_db),
) -> dict:
    dao = MergeSuggestionDAO(session)
    dismissed = await dao.dismiss(suggestion_id, permanently=body.permanently)
    if not dismissed:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message="Suggestion not found").model_dump(),
        )
    return {"status": "dismissed", "permanently": body.permanently}


@router.post("/{customer_id}/opt-out", status_code=204)
async def opt_out_customer(
    customer_id: str,
    platform: str,
    session: AsyncSession = Depends(get_db),
) -> None:
    from halo.domain.blasts.dao import OptOutDAO
    from halo.domain.blasts.models import BlastOptOut

    dao = OptOutDAO(session)
    existing = await dao.get(customer_id, platform)
    if existing is None:
        opt_out = BlastOptOut.new(customer_id=customer_id, platform=platform)
        await dao.create(opt_out)


@router.delete("/{customer_id}/opt-out", status_code=204)
async def clear_opt_out(
    customer_id: str,
    platform: str,
    session: AsyncSession = Depends(get_db),
) -> None:
    from halo.domain.blasts.dao import OptOutDAO

    dao = OptOutDAO(session)
    deleted = await dao.delete(customer_id, platform)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message="Opt-out not found").model_dump(),
        )


@router.get("/{customer_id}/opt-outs")
async def list_opt_outs(
    customer_id: str,
    session: AsyncSession = Depends(get_db),
) -> list[dict]:
    from halo.domain.blasts.dao import OptOutDAO

    dao = OptOutDAO(session)
    opt_outs = await dao.list_by_customer(customer_id)
    return [
        {"platform": oo.platform, "opted_out_at": oo.opted_out_at.isoformat()} for oo in opt_outs
    ]
