from __future__ import annotations


from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.api.deps import (
    get_current_user,
    get_customer_service,
    get_db,
    require_outlet_admin_or_admin,
    require_staff,
)
from booking_agent.api.models.customers import (
    CustomerCreate,
    CustomerInsightsOut,
    CustomerNoteCreate,
    CustomerNoteOut,
    CustomerNoteUpdate,
    CustomerOut,
    CustomerUpdate,
)
from booking_agent.api.models.errors import ErrorDetail
from booking_agent.domain.auth.models import User
from booking_agent.domain.customers.insights import CustomerInsightsService
from booking_agent.domain.customers.service import CustomerService
from booking_agent.infrastructure.orm import User as UserORM

router = APIRouter(prefix="/customers", tags=["customers"], dependencies=[Depends(require_staff)])


@router.get("", dependencies=[Depends(require_outlet_admin_or_admin)])
async def list_customers(
    include_inactive: bool = False,
    email: str | None = None,
    service: CustomerService = Depends(get_customer_service),
) -> list[CustomerOut]:
    if email is not None:
        customer = await service._dao.get_by_email(email)
        return [CustomerOut.from_domain(customer)] if customer else []
    customers = await service.list(include_inactive=include_inactive)
    return [CustomerOut.from_domain(c) for c in customers]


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


@router.post("/{customer_id}/opt-out", status_code=204)
async def opt_out_customer(
    customer_id: str,
    platform: str,
    session: AsyncSession = Depends(get_db),
) -> None:
    from booking_agent.domain.blasts.dao import OptOutDAO
    from booking_agent.domain.blasts.models import BlastOptOut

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
    from booking_agent.domain.blasts.dao import OptOutDAO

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
    from booking_agent.domain.blasts.dao import OptOutDAO

    dao = OptOutDAO(session)
    opt_outs = await dao.list_by_customer(customer_id)
    return [
        {"platform": oo.platform, "opted_out_at": oo.opted_out_at.isoformat()} for oo in opt_outs
    ]
