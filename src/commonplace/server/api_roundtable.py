"""多书圆桌对话（Cross-Book Roundtable）接口：创建、SSE 流式交锋、引用校验与专题沉淀。"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ..synthesis import promote_roundtable_to_topic, run_roundtable, stream_roundtable_events
from .deps import AppRuntime, get_runtime

router = APIRouter(prefix="/api/v1/roundtable", tags=["roundtable"])


class CreateRoundtableRequest(BaseModel):
    question: str = Field(..., min_length=2)
    book_ids: list[str] = Field(..., min_length=2)


class PromoteRoundtableRequest(BaseModel):
    title: str = ""


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("")
def list_roundtables(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    return {"roundtables": rt.repo.list_roundtables()}


@router.get("/{rt_id}")
def get_roundtable(rt_id: str, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    item = rt.repo.get_roundtable(rt_id)
    if not item:
        raise HTTPException(status_code=404, detail="未找到指定圆桌记录。")
    return {"roundtable": item}


@router.post("")
def create_roundtable(req: CreateRoundtableRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    try:
        saved = run_roundtable(
            rt.repo,
            question=req.question,
            book_ids=req.book_ids,
            llm_config=rt.config().get("llm"),
        )
        return {"ok": True, "roundtable": saved}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/stream")
def stream_roundtable(req: CreateRoundtableRequest, rt: AppRuntime = Depends(get_runtime)) -> StreamingResponse:
    def generator():
        try:
            for evt in stream_roundtable_events(
                rt.repo,
                question=req.question,
                book_ids=req.book_ids,
                llm_config=rt.config().get("llm"),
            ):
                yield _sse(evt["event"], evt["data"])
        except Exception as exc:
            yield _sse("error", {"detail": str(exc)})

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/{rt_id}/promote")
def promote_roundtable(
    rt_id: str,
    req: PromoteRoundtableRequest | None = None,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    try:
        card = promote_roundtable_to_topic(
            rt.repo,
            rt_id,
            title_override=req.title if req else "",
        )
        return {"ok": True, "topic_card": card}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
