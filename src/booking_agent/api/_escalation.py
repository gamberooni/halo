from __future__ import annotations

import json

from booking_agent.domain.chat.models import ConversationStatus
from booking_agent.domain.chat.service import ChatService


async def handle_escalation(
    conversation_id: str,
    reason: str,
    chat_svc: ChatService,
    app_state,
) -> None:
    await chat_svc.update_status(conversation_id, ConversationStatus.PENDING_HUMAN)

    history = await chat_svc.get_history(conversation_id)
    transcript = "\n".join(f"[{m.role}]: {m.content}" for m in history)

    summarisation_agent = getattr(app_state, "summarisation_agent", None)
    if summarisation_agent is not None:
        try:
            summary_result = await summarisation_agent.run(
                f"Summarise this conversation:\n\n{transcript}"
            )
            summary = summary_result.data
            await chat_svc.set_handover_summary(
                conversation_id, summary.model_dump_json()
            )
        except Exception:
            await chat_svc.set_handover_summary(
                conversation_id, json.dumps({"full_summary_text": reason})
            )

    sse_queues: list = getattr(app_state, "sse_queues", [])
    conversation = await chat_svc.get_conversation(conversation_id)
    event_data = {
        "type": "escalation",
        "conversation_id": conversation_id,
        "customer_id": conversation.customer_id,
        "reason": reason,
    }
    summary_text = conversation.handover_summary
    if summary_text:
        event_data["summary"] = summary_text
    for q in sse_queues:
        try:
            q.put_nowait(event_data)
        except Exception:
            pass
