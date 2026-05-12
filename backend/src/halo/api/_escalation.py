from __future__ import annotations

import asyncio
from typing import Any

from halo.domain.chat.models import ConversationStatus
from halo.domain.chat.service import ChatService


async def handle_escalation(
    conversation_id: str,
    reason: str,
    chat_svc: ChatService,
    app_state: Any,
) -> None:
    await chat_svc.update_status(conversation_id, ConversationStatus.PENDING_HUMAN)
    await chat_svc.set_handover_summary(conversation_id, reason)

    sse_queues: list = getattr(app_state, "sse_queues", [])
    conversation = await chat_svc.get_conversation(conversation_id)
    event_data = {
        "type": "escalation",
        "conversation_id": conversation_id,
        "customer_id": conversation.customer_id,
        "outlet_id": conversation.outlet_id,  # None = unassigned, admin-only
        "reason": reason,
    }
    summary_text = conversation.handover_summary
    if summary_text:
        event_data["summary"] = summary_text

    for q in sse_queues:
        try:
            q.put_nowait(event_data)
        except asyncio.QueueFull:
            pass
