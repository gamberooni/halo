from __future__ import annotations

from collections.abc import AsyncGenerator

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.appointments.service import AppointmentService
from booking_agent.domain.auth.models import UserRole
from booking_agent.domain.auth.service import AuthService
from booking_agent.domain.availability.service import AvailabilityService
from booking_agent.domain.chat.service import ChatService
from booking_agent.domain.closures.service import BusinessClosureService
from booking_agent.domain.customers.service import CustomerService
from booking_agent.domain.employees.service import EmployeeService
from booking_agent.domain.leaves.service import EmployeeLeaveService
from booking_agent.domain.outlets.service import OutletService
from booking_agent.domain.services.service import ServiceService
from booking_agent.domain.smart_booking.service import SmartBookingService
from booking_agent.infrastructure.database import Database
from booking_agent.settings import settings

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
    return AppointmentService(session=session)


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
):
    from booking_agent.domain.templates.service import TemplateService

    return TemplateService(session=session)


async def get_auth_service(
    session: AsyncSession = Depends(get_db),
) -> AuthService:
    return AuthService(session=session)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    auth_svc: AuthService = Depends(get_auth_service),
):
    token: str | None = None
    if credentials is not None:
        token = credentials.credentials
    else:
        token = request.query_params.get("token")

    if token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        user = await auth_svc.verify_access_token(token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from None
    return user


async def require_admin(
    user=Depends(get_current_user),
):
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


async def require_staff(
    user=Depends(get_current_user),
):
    if user.role not in (UserRole.ADMIN, UserRole.OUTLET_ADMIN, UserRole.STAFF):
        raise HTTPException(status_code=403, detail="Staff access required")
    return user


async def require_outlet_admin_or_admin(
    user=Depends(get_current_user),
):
    if user.role not in (UserRole.ADMIN, UserRole.OUTLET_ADMIN):
        raise HTTPException(status_code=403, detail="Admin or outlet admin access required")
    return user


async def require_staff_scope(
    user=Depends(get_current_user),
):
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
