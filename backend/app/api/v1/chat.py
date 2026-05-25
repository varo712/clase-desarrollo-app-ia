from fastapi import APIRouter, HTTPException, Request

from app.core.config import settings
from app.schemas.chat import ChatMessageRequest, ChatMessageResponseWrapper, ChatSessionResponse

router = APIRouter()


def _get_checkpointer(request: Request):
    return request.app.state.checkpointer


@router.post("/message", response_model=ChatMessageResponseWrapper)
async def send_message(
    request: ChatMessageRequest, http_request: Request
) -> ChatMessageResponseWrapper:
    if settings.USE_MOCKS:
        from app.services.mock_chat_service import process_message

        return await process_message(request)

    from app.services.chat_service import process_message as real_process_message

    checkpointer = _get_checkpointer(http_request)
    return await real_process_message(request, checkpointer)


@router.get("/sessions/{session_id}", response_model=ChatSessionResponse)
async def get_session(session_id: str, http_request: Request) -> ChatSessionResponse:
    if settings.USE_MOCKS:
        from app.services.mock_chat_service import get_session_mock

        return await get_session_mock(session_id)

    from app.services.chat_service import get_session as real_get_session

    checkpointer = _get_checkpointer(http_request)
    result = await real_get_session(session_id, checkpointer)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")
    return result
