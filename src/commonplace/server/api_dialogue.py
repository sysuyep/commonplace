"""单书议程深谈与 SSE 流式回复接口。"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ..synthesis import (
    advance_dialogue_topic,
    confirm_dialogue_agenda,
    start_book_dialogue,
    stream_dialogue_turn,
)
from .deps import AppRuntime, get_runtime

router = APIRouter(prefix="/api/v1", tags=["dialogue"])


class StartDialogueRequest(BaseModel):
    force_new: bool = False


class ConfirmAgendaRequest(BaseModel):
    agenda: list[dict[str, Any]] = Field(default_factory=list)


class DialogueTurnRequest(BaseModel):
    message: str = Field(..., min_length=1)
    stage_override: str | None = None
    topic_idx: int | None = None


class AdvanceTopicRequest(BaseModel):
    next_topic_idx: int | None = None


def _sse_pack(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/books/{book_id}/dialogue/start")
def api_start_dialogue(
    book_id: str,
    req: StartDialogueRequest | None = None,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    try:
        return start_book_dialogue(
            rt.repo,
            book_id,
            llm_config=rt.config().get("llm"),
            force_new=bool(req.force_new) if req else False,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/dialogue/{session_id}/agenda")
def api_confirm_agenda(
    session_id: str,
    req: ConfirmAgendaRequest,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    try:
        session = confirm_dialogue_agenda(rt.repo, session_id, req.agenda)
        return {"ok": True, "session": session}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/dialogue/{session_id}/turn")
def api_dialogue_turn(
    session_id: str,
    req: DialogueTurnRequest,
    rt: AppRuntime = Depends(get_runtime),
) -> StreamingResponse:
    if not rt.repo.get_dialogue_session(session_id):
        raise HTTPException(status_code=404, detail="对话会话不存在。")

    def event_stream():
        for evt in stream_dialogue_turn(
            rt.repo,
            session_id=session_id,
            user_message=req.message,
            llm_config=rt.config().get("llm"),
            stage_override=req.stage_override,
            topic_idx_override=req.topic_idx,
        ):
            yield _sse_pack(evt["event"], evt["data"])

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/dialogue/{session_id}/advance")
def api_advance_topic(
    session_id: str,
    req: AdvanceTopicRequest | None = None,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    try:
        session = advance_dialogue_topic(
            rt.repo,
            session_id,
            next_topic_idx=req.next_topic_idx if req else None,
        )
        return {"ok": True, "session": session}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
