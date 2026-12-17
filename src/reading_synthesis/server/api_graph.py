"""跨书思想星图查询、扫描与人工晋升专题接口。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..synthesis import get_graph_payload, promote_links_to_topic_card, scan_cross_book_resonance
from .deps import AppRuntime, get_runtime

router = APIRouter(prefix="/api/v1/graph", tags=["graph"])


class UpdateLinkStatusRequest(BaseModel):
    status: str = Field(..., pattern="^(candidate|confirmed|promoted|dismissed)$")


class PromoteTopicRequest(BaseModel):
    title: str = Field(..., min_length=1)
    summary: str = ""
    body_markdown: str = ""
    cross_link_ids: list[str] = Field(default_factory=list)
    source_book_ids: list[str] = Field(default_factory=list)
    open_tensions: list[str] = Field(default_factory=list)


@router.get("")
def api_get_graph(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    return get_graph_payload(rt.repo)


@router.post("/scan")
def api_scan_graph(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    return scan_cross_book_resonance(rt.repo, llm_config=rt.config().get("llm"))


@router.patch("/links/{link_id}")
def api_update_link_status(
    link_id: str,
    req: UpdateLinkStatusRequest,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    updated = rt.repo.update_cross_link_status(link_id, req.status)
    if not updated:
        raise HTTPException(status_code=404, detail="跨书关联不存在。")
    return {"ok": True, "link": updated}


@router.post("/promote")
def api_promote_topic(req: PromoteTopicRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    try:
        card = promote_links_to_topic_card(
            rt.repo,
            title=req.title,
            summary=req.summary,
            body_markdown=req.body_markdown,
            cross_link_ids=req.cross_link_ids,
            source_book_ids=req.source_book_ids,
            open_tensions=req.open_tensions,
        )
        return {"ok": True, "topic_card": card, "graph": get_graph_payload(rt.repo)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
