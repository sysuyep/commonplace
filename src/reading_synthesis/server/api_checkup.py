"""年度阅读思想体检与新年反向书单接口（含杂志级离线 HTML 报告输出）。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ..exporters import render_annual_checkup_html
from ..synthesis import generate_annual_checkup
from .deps import AppRuntime, get_runtime

router = APIRouter(prefix="/api/v1/checkup", tags=["checkup"])


class GenerateCheckupRequest(BaseModel):
    period_label: str = "2026 年度"
    date_from: str = ""
    date_to: str = ""


@router.get("")
def list_checkups(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    return {"checkups": rt.repo.list_annual_checkups()}


@router.get("/{checkup_id}")
def get_checkup(checkup_id: str, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    item = rt.repo.get_annual_checkup(checkup_id)
    if not item:
        raise HTTPException(status_code=404, detail="未找到指定思想体检报告。")
    return {"checkup": item}


@router.post("/generate")
def api_generate_checkup(req: GenerateCheckupRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    try:
        saved = generate_annual_checkup(
            rt.repo,
            period_label=req.period_label.strip() or "2026 年度",
            date_from=req.date_from.strip(),
            date_to=req.date_to.strip(),
            llm_config=rt.config().get("llm"),
            providers_doc=rt.providers(),
        )
        return {"ok": True, "checkup": saved}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{checkup_id}/report.html", response_class=HTMLResponse)
def get_checkup_html_report(checkup_id: str, rt: AppRuntime = Depends(get_runtime)) -> HTMLResponse:
    item = rt.repo.get_annual_checkup(checkup_id)
    if not item:
        raise HTTPException(status_code=404, detail="未找到指定思想体检报告。")
    html = render_annual_checkup_html(item)
    return HTMLResponse(content=html)
