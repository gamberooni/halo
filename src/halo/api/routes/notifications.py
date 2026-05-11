from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from halo.api.deps import require_staff
from halo.domain.auth.models import User, UserRole

router = APIRouter(prefix="/admin", tags=["notifications"])


@router.get("/notifications")
async def notifications_stream(
    request: Request,
    user: User = Depends(require_staff),
) -> StreamingResponse:
    queue: asyncio.Queue = asyncio.Queue()
    sse_queues: list = request.app.state.sse_queues
    sse_queues.append(queue)
    MAX_QUEUES = 100
    while len(sse_queues) > MAX_QUEUES:
        removed = sse_queues.pop(0)
        removed.put_nowait(None)

    user_role = user.role
    user_outlet_ids = set(user.outlet_ids)

    def _should_deliver(data: dict) -> bool:
        """Decide whether this SSE event should be sent to this user."""
        if user_role == UserRole.ADMIN:
            # Admin receives all escalations
            return True
        event_outlet_id = data.get("outlet_id")
        if event_outlet_id is None:
            # Unassigned conversations go to admin only
            return False
        # outlet_admin / staff receive only events for their outlets
        return event_outlet_id in user_outlet_ids

    async def event_generator():
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=30.0)
                    if data is None:
                        break
                    if _should_deliver(data):
                        yield f"event: {data['type']}\ndata: {json.dumps(data)}\n\n"
                except TimeoutError:
                    yield "event: ping\ndata: {}\n\n"
        finally:
            try:
                sse_queues.remove(queue)
            except ValueError:
                pass

    return StreamingResponse(event_generator(), media_type="text/event-stream")
