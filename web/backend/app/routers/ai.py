import json

from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse

from app.core.exceptions import AIServiceError
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.ai import ChatRequest
from app.services import ai_service

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post("/stream")
async def stream_chat(body: ChatRequest, user: User = Depends(get_current_user)):
    """Streams the reply as Server-Sent Events: token events, then one with done=true."""

    async def events():
        try:
            async for token in ai_service.stream_reply(body.prompt, body.history):
                yield {"event": "token", "data": json.dumps({"content": token, "done": False})}
            yield {"event": "token", "data": json.dumps({"content": "", "done": True})}
        except AIServiceError as error:
            yield {"event": "error", "data": json.dumps({"error": error.message})}

    return EventSourceResponse(events())
