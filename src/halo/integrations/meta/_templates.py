from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from halo.domain.appointments.models import Appointment
from halo.domain.chat.models import Platform
from halo.domain.customers.models import Customer
from halo.settings import settings

logger = logging.getLogger(__name__)


def _build_body_params(name: str, service: str, date_time: str, employee: str) -> list[dict]:
    return [
        {"type": "text", "text": name},
        {"type": "text", "text": service},
        {"type": "text", "text": date_time},
        {"type": "text", "text": employee},
    ]


def _format_appointment_time(start_time: datetime) -> str:
    return start_time.strftime("%B %d, %Y at %I:%M %p")


async def _resolve_meta_config(
    event_type: str,
    session,
    fallback_template_name: str,
    fallback_language_code: str,
) -> tuple[str, str]:
    from halo.domain.templates.service import TemplateService

    svc = TemplateService(session)
    config = await svc.get_meta_config(event_type)
    if config is not None:
        return config.template_name, config.language_code
    return fallback_template_name, fallback_language_code


async def _open_meta_session(session):
    if session is not None:
        return session, False
    from halo.api.deps import _get_db_instance

    db = _get_db_instance()
    return db.session(), True


async def _send_booking_confirmation_template(
    appointment: Appointment,
    customer: Customer,
    employee_name: str = "Staff",
    service_name: str = "",
    session=None,
) -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    _fire_and_forget(
        _do_send_confirmation(appointment, customer, employee_name, service_name, session)
    )


async def _do_send_confirmation(
    appointment: Appointment,
    customer: Customer,
    employee_name: str,
    service_name: str,
    session=None,
) -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    if not customer.phone:
        return

    s, should_close = await _open_meta_session(session)
    try:
        template_name, language_code = await _resolve_meta_config(
            "booking_confirmation",
            s,
            meta_settings.template_booking_confirmation,
            meta_settings.template_language_code,
        )
    finally:
        if should_close:
            await s.close()

    phone_number_id = next(iter(meta_settings.phone_number_ids.values()), None)
    token = next(iter(meta_settings.page_access_tokens.values()), "")
    if not phone_number_id or not token:
        return

    appt_time = _format_appointment_time(appointment.start_time)
    components = [
        {
            "type": "body",
            "parameters": _build_body_params(
                customer.name, service_name or appointment.title, appt_time, employee_name
            ),
        }
    ]

    from halo.integrations.meta.client import MetaClient, MetaClientError

    try:
        import httpx

        async with httpx.AsyncClient(timeout=30.0) as http_client:
            client = MetaClient(
                _client=http_client,
                graph_api_version=meta_settings.graph_api_version,
            )
            await client.send_whatsapp_template(
                phone_number_id=phone_number_id,
                to=customer.phone,
                template_name=template_name,
                language_code=language_code,
                components=components,
                token=token,
            )
    except MetaClientError:
        logger.exception("Failed to send booking confirmation template")


async def _send_booking_cancellation_template(
    appointment: Appointment,
    customer: Customer,
    service_name: str = "",
    session=None,
) -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    _fire_and_forget(_do_send_cancellation(appointment, customer, service_name, session))


async def _do_send_cancellation(
    appointment: Appointment,
    customer: Customer,
    service_name: str,
    session=None,
) -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    if not customer.phone:
        return

    s, should_close = await _open_meta_session(session)
    try:
        template_name, language_code = await _resolve_meta_config(
            "booking_cancellation",
            s,
            meta_settings.template_booking_cancellation,
            meta_settings.template_language_code,
        )
    finally:
        if should_close:
            await s.close()

    phone_number_id = next(iter(meta_settings.phone_number_ids.values()), None)
    token = next(iter(meta_settings.page_access_tokens.values()), "")
    if not phone_number_id or not token:
        return

    appt_time = _format_appointment_time(appointment.start_time)
    components = [
        {
            "type": "body",
            "parameters": _build_body_params(
                customer.name,
                service_name or appointment.title,
                appt_time,
                "Staff",
            ),
        }
    ]

    from halo.integrations.meta.client import MetaClient, MetaClientError

    try:
        import httpx

        async with httpx.AsyncClient(timeout=30.0) as http_client:
            client = MetaClient(
                _client=http_client,
                graph_api_version=meta_settings.graph_api_version,
            )
            await client.send_whatsapp_template(
                phone_number_id=phone_number_id,
                to=customer.phone,
                template_name=template_name,
                language_code=language_code,
                components=components,
                token=token,
            )
    except MetaClientError:
        logger.exception("Failed to send booking cancellation template")


async def _send_appointment_updated_template(
    appointment: Appointment,
    customer: Customer,
    old_start_time: datetime | None,
    old_end_time: datetime | None,
    platform: Platform,
    employee_name: str = "Staff",
    service_name: str = "",
    session=None,
) -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    _fire_and_forget(
        _do_send_update(
            appointment,
            customer,
            old_start_time,
            old_end_time,
            platform,
            employee_name,
            service_name,
            session,
        )
    )


async def _do_send_update(
    appointment: Appointment,
    customer: Customer,
    old_start_time: datetime | None,
    old_end_time: datetime | None,
    platform: Platform,
    employee_name: str,
    service_name: str,
    session=None,
) -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    s, should_close = await _open_meta_session(session)
    try:
        template_name, language_code = await _resolve_meta_config(
            "appointment_updated",
            s,
            meta_settings.template_appointment_updated,
            meta_settings.template_language_code,
        )
    finally:
        if should_close:
            await s.close()

    from halo.integrations.meta.client import MetaClient, MetaClientError

    token = next(iter(meta_settings.page_access_tokens.values()), "")
    if not token:
        return

    import httpx

    async with httpx.AsyncClient(timeout=30.0) as http_client:
        client = MetaClient(
            _client=http_client,
            graph_api_version=meta_settings.graph_api_version,
        )

        if platform == Platform.WHATSAPP and customer.phone:
            phone_number_id = next(iter(meta_settings.phone_number_ids.values()), None)
            if phone_number_id:
                new_time = _format_appointment_time(appointment.start_time)
                old_time = (
                    _format_appointment_time(old_start_time)
                    if old_start_time
                    else "previously scheduled"
                )
                components = [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": customer.name},
                            {"type": "text", "text": service_name or appointment.title},
                            {"type": "text", "text": old_time},
                            {"type": "text", "text": new_time},
                            {"type": "text", "text": employee_name},
                        ],
                    }
                ]
                try:
                    await client.send_whatsapp_template(
                        phone_number_id=phone_number_id,
                        to=customer.phone,
                        template_name=template_name,
                        language_code=language_code,
                        components=components,
                        token=token,
                    )
                except MetaClientError:
                    logger.exception("Failed to send appointment update template")
                return

        text = (
            f"Your appointment for {service_name or appointment.title} "
            f"has been updated. "
            f"New time: {_format_appointment_time(appointment.start_time)} "
            f"with {employee_name}."
        )
        if platform == Platform.WHATSAPP:
            to = customer.phone or customer.id
        else:
            to = customer.messenger_id or customer.instagram_id or customer.id
        try:
            await client.send_text(platform, to, text, token)
        except MetaClientError:
            logger.exception("Failed to send appointment update text")


async def _send_re_engagement_template(customer: Customer, session=None) -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    _fire_and_forget(_do_send_re_engagement(customer, session))


async def _do_send_re_engagement(customer: Customer, session=None) -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    if not customer.phone:
        return

    s, should_close = await _open_meta_session(session)
    try:
        template_name, language_code = await _resolve_meta_config(
            "re_engagement",
            s,
            meta_settings.template_re_engagement,
            meta_settings.template_language_code,
        )
    finally:
        if should_close:
            await s.close()

    phone_number_id = next(iter(meta_settings.phone_number_ids.values()), None)
    token = next(iter(meta_settings.page_access_tokens.values()), "")
    if not phone_number_id or not token:
        return

    components: list[dict] = []

    from halo.integrations.meta.client import MetaClient, MetaClientError

    try:
        import httpx

        async with httpx.AsyncClient(timeout=30.0) as http_client:
            client = MetaClient(
                _client=http_client,
                graph_api_version=meta_settings.graph_api_version,
            )
            await client.send_whatsapp_template(
                phone_number_id=phone_number_id,
                to=customer.phone,
                template_name=template_name,
                language_code=language_code,
                components=components,
                token=token,
            )
    except MetaClientError:
        logger.exception("Failed to send re-engagement template")


def _fire_and_forget(coro):
    asyncio.create_task(_safe_fire(coro))


async def _safe_fire(coro):
    try:
        await coro
    except Exception:
        logger.exception("Fire-and-forget task failed")
