from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from booking_agent.api.deps import require_staff
from booking_agent.domain.auth.models import User

router = APIRouter(prefix="/admin", tags=["notifications"])


@router.get("/notifications")
async def notifications_stream(
    request: Request,
    user: User = Depends(require_staff),
) -> StreamingResponse:
    queue: asyncio.Queue = asyncio.Queue()
    sse_queues: list = request.app.state.sse_queues
    sse_queues.append(queue)

    async def event_generator():
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield f"event: {data['type']}\ndata: {json.dumps(data)}\n\n"
                except TimeoutError:
                    yield "event: ping\ndata: {}\n\n"
        finally:
            sse_queues.remove(queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
