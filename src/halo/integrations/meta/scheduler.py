from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from halo.api.deps import _get_db_instance
from halo.infrastructure.orm import (
    Appointment as AppointmentORM,
    Employee as EmployeeORM,
    Service as ServiceORM,
)
from halo.settings import settings

logger = logging.getLogger(__name__)

_HTTP_TIMEOUT = 30.0


def start_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=UTC)
    scheduler.add_job(_send_reminders, "interval", minutes=15, id="send_reminders")
    scheduler.start()
    logger.info("Meta reminder scheduler started (interval=15min)")
    return scheduler


async def _send_reminders() -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    db = _get_db_instance()
    async with db.session() as session:
        now = datetime.now(UTC)
        window_start = now + timedelta(hours=meta_settings.reminder_hours_before)
        window_end = window_start + timedelta(minutes=15)

        stmt = (
            select(AppointmentORM)
            .where(AppointmentORM.status == "confirmed")
            .where(AppointmentORM.reminder_sent.is_(False))
            .where(AppointmentORM.start_time >= window_start)
            .where(AppointmentORM.start_time <= window_end)
        )
        result = await session.execute(stmt)
        rows = result.scalars().all()

        if not rows:
            return

        from halo.domain.customers.dao import CustomerDAO

        customer_ids = list({row.customer_id for row in rows if row.customer_id})
        employee_ids = list({row.employee_id for row in rows if row.employee_id})
        service_ids = list({row.service_id for row in rows if row.service_id})

        customers = await CustomerDAO(session).get_by_ids(customer_ids)
        customer_map = {c.id: c for c in customers}

        emp_map: dict[str, EmployeeORM] = {}
        if employee_ids:
            emp_result = await session.execute(
                select(EmployeeORM).where(EmployeeORM.id.in_(employee_ids))
            )
            for emp in emp_result.scalars().all():
                emp_map[emp.id] = emp

        svc_map: dict[str, ServiceORM] = {}
        if service_ids:
            svc_result = await session.execute(
                select(ServiceORM).where(ServiceORM.id.in_(service_ids))
            )
            for svc in svc_result.scalars().all():
                svc_map[svc.id] = svc

        for row in rows:
            try:
                await _send_appointment_reminder(
                    session, row, meta_settings, customer_map, emp_map, svc_map
                )
            except Exception:
                logger.exception("Failed to send reminder for appointment %s", row.id)

        await session.commit()


async def _send_appointment_reminder(
    session,
    row,
    meta_settings,
    customer_map: dict,
    emp_map: dict,
    svc_map: dict,
) -> None:
    customer = customer_map.get(row.customer_id)
    if customer is None or not customer.phone:
        logger.debug("Skipping reminder for appointment %s: no customer phone", row.id)
        return

    phone_number_id = next(iter(meta_settings.phone_number_ids.values()), None)
    if phone_number_id is None:
        logger.warning("No phone_number_ids configured for reminder sending")
        return

    token = next(iter(meta_settings.page_access_tokens.values()), "")
    if not token:
        logger.warning("No page_access_tokens configured for reminder sending")
        return

    from halo.domain.templates.service import TemplateService

    template_svc = TemplateService(session)
    config = await template_svc.get_meta_config("appointment_reminder")
    template_name = (
        config.template_name if config is not None else meta_settings.template_appointment_reminder
    )
    language_code = (
        config.language_code if config is not None else meta_settings.template_language_code
    )

    employee_name = "Staff"
    if row.employee_id:
        emp = emp_map.get(row.employee_id)
        if emp:
            employee_name = emp.name

    service_name = row.title
    if row.service_id:
        svc = svc_map.get(row.service_id)
        if svc:
            service_name = svc.name

    appt_time = row.start_time.strftime("%B %d, %Y at %I:%M %p")

    components = [
        {
            "type": "body",
            "parameters": [
                {"type": "text", "text": customer.name},
                {"type": "text", "text": service_name},
                {"type": "text", "text": appt_time},
                {"type": "text", "text": employee_name},
            ],
        }
    ]

    import httpx

    from halo.integrations.meta.client import MetaClient, MetaClientError

    async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT) as http_client:
        meta_client = MetaClient(
            _client=http_client,
            graph_api_version=meta_settings.graph_api_version,
        )

        try:
            await meta_client.send_whatsapp_template(
                phone_number_id=phone_number_id,
                to=customer.phone,
                template_name=template_name,
                language_code=language_code,
                components=components,
                token=token,
            )
        except MetaClientError:
            logger.exception("Failed to send reminder template for appointment %s", row.id)
            return

    row.reminder_sent = True
