from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.chat.models import Platform
from booking_agent.domain.customers.service import CustomerService

logger = logging.getLogger(__name__)


async def _update_preferred_channel(
    customer_id: str,
    platform: Platform,
    session: AsyncSession,
) -> None:
    try:
        svc = CustomerService(session=session)
        await svc.set_preferred_channel_if_unset(customer_id, platform)
    except Exception:
        logger.exception("Failed to update preferred_channel for customer %s", customer_id)
