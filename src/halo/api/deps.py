from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.appointments.service import AppointmentService

if TYPE_CHECKING:
    from halo.domain.templates.service import TemplateService
from halo.domain.auth.models import User, UserRole
from halo.domain.auth.service import AuthService
from halo.domain.availability.service import AvailabilityService
from halo.domain.chat.service import ChatService
from halo.domain.closures.service import BusinessClosureService
from halo.domain.customers.service import CustomerService
from halo.domain.employees.service import EmployeeService
from halo.domain.leaves.service import EmployeeLeaveService
from halo.domain.outlets.service import OutletService
from halo.domain.services.service import ServiceService
from halo.domain.smart_booking.service import SmartBookingService
from halo.exceptions import BadRequestError, ForbiddenError
from halo.infrastructure.database import Database
from halo.settings import settings

_bearer_scheme = HTTPBearer(auto_error=False)
_db: Database | None = None


def _get_db_instance() -> Database:
    global _db
    if _db is None:
        _db = Database(settings.postgres.dsn)
        _db.connect()
    return _db


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    db = _get_db_instance()
    session = db.session()
    try:
        yield session
    finally:
        await session.close()


async def get_booking_service(
    session: AsyncSession = Depends(get_db),
) -> AppointmentService:
    return AppointmentService(session=session, db=_get_db_instance())


async def get_availability_service(
    session: AsyncSession = Depends(get_db),
) -> AvailabilityService:
    return AvailabilityService(session=session)


async def get_employee_service(
    session: AsyncSession = Depends(get_db),
) -> EmployeeService:
    return EmployeeService(session=session)


async def get_customer_service(
    session: AsyncSession = Depends(get_db),
) -> CustomerService:
    return CustomerService(session=session)


async def get_service_service(
    session: AsyncSession = Depends(get_db),
) -> ServiceService:
    return ServiceService(session=session)


async def get_smart_booking_service(
    session: AsyncSession = Depends(get_db),
) -> SmartBookingService:
    return SmartBookingService(session=session)


async def get_chat_service(
    session: AsyncSession = Depends(get_db),
) -> ChatService:
    return ChatService(session=session)


async def get_template_service(
    session: AsyncSession = Depends(get_db),
) -> TemplateService:
    from halo.domain.templates.service import TemplateService

    return TemplateService(session=session)


async def get_auth_service(
    session: AsyncSession = Depends(get_db),
) -> AuthService:
    return AuthService(session=session)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    auth_svc: AuthService = Depends(get_auth_service),
) -> User:
    """Resolve and validate the Bearer token from Authorization header or ?token= query param."""
    token: str | None = None
    if credentials is not None:
        token = credentials.credentials
    else:
        token = request.query_params.get("token")

    if token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        user = await auth_svc.verify_access_token(token)
    except BadRequestError:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from None
    return user


async def require_admin(
    user: User = Depends(get_current_user),
) -> User:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


async def require_staff(
    user: User = Depends(get_current_user),
) -> User:
    if user.role not in (UserRole.ADMIN, UserRole.OUTLET_ADMIN, UserRole.STAFF):
        raise HTTPException(status_code=403, detail="Staff access required")
    return user


async def require_outlet_admin_or_admin(
    user: User = Depends(get_current_user),
) -> User:
    if user.role not in (UserRole.ADMIN, UserRole.OUTLET_ADMIN):
        raise HTTPException(status_code=403, detail="Admin or outlet admin access required")
    return user


async def require_staff_scope(
    user: User = Depends(get_current_user),
) -> User:
    if user.role == UserRole.STAFF:
        if user.employee_id is None:
            raise HTTPException(status_code=403, detail="No employee linked to account")
    return user


async def get_outlet_service(
    session: AsyncSession = Depends(get_db),
) -> OutletService:
    return OutletService(session=session)


async def get_closure_service(
    session: AsyncSession = Depends(get_db),
) -> BusinessClosureService:
    return BusinessClosureService(session=session)


async def get_leave_service(
    session: AsyncSession = Depends(get_db),
) -> EmployeeLeaveService:
    return EmployeeLeaveService(session=session)


async def verify_outlet_access(outlet_id: str, current_user: User) -> None:
    """Raise ForbiddenError if current_user (outlet_admin or staff) is not assigned to outlet_id."""
    if current_user.role in (UserRole.OUTLET_ADMIN, UserRole.STAFF):
        if outlet_id not in current_user.outlet_ids:
            raise ForbiddenError("You do not have access to this outlet")
