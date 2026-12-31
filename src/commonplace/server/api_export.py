"""六大平台原生投影导出接口（Obsidian 含 Canvas / Notion / flomo / 印象笔记 ENEX / Word / 单页 HTML）。"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ..config import resolve_notes_dir
from ..exporters import (
    execute_enex_export,
    execute_flomo_export,
    execute_html_export,
    execute_notion_export,
    execute_obsidian_export,
    export_book_to_docx,
    preview_docx_export,
    preview_enex_export,
    preview_flomo_export,
    preview_html_export,
    preview_notion_export,
    preview_obsidian_export,
    render_book_html_report,
)
from .deps import AppRuntime, get_runtime

router = APIRouter(prefix="/api/v1", tags=["export"])


class ExportRequest(BaseModel):
    book_id: str
    target: str  # obsidian | notion | flomo | evernote_enex | docx | html_report
    include_canvas: bool = True
    vault_path_override: str = ""
    output_dir_override: str = ""
    force_resend_uncertain: bool = False
    skip_uncertain: bool = False
    resend_uncertain: bool = False


def _load_book_or_404(rt: AppRuntime, book_id: str) -> dict[str, Any]:
    book = rt.repo.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="未找到指定书籍。")
    return book


def _hydrate_books_for_topics(
    rt: AppRuntime,
    current_book: dict[str, Any],
    all_books: list[dict[str, Any]],
    topics: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    needed_ids: set[str] = set()
    for topic in topics:
        if current_book["id"] in (topic.get("source_book_ids") or []):
            needed_ids.update(topic.get("source_book_ids") or [])
    hydrated: list[dict[str, Any]] = []
    for item in all_books:
        bid = item["id"]
        if bid == current_book["id"]:
            hydrated.append(current_book)
        elif bid in needed_ids:
            hydrated.append(rt.repo.get_book(bid) or item)
        else:
            hydrated.append(item)
    return hydrated


@router.post("/export/preview")
def api_export_preview(req: ExportRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    book = _load_book_or_404(rt, req.book_id)
    exp_cfg = rt.config().get("exporters") or {}
    topics = rt.repo.list_topic_cards()
    all_books = _hydrate_books_for_topics(rt, book, rt.repo.list_books(), topics)
    cross_links = rt.repo.list_cross_links()
    target = req.target.strip().lower()

    if target == "obsidian":
        full_cfg = rt.config()
        resolution = resolve_notes_dir(
            full_cfg,
            vault_override=req.vault_path_override.strip() or None,
        )
        preview = preview_obsidian_export(
            book,
            vault_path=str(resolution.notes_dir or ""),
            folder_name=resolution.relative_folder,
            notes_dir=resolution.notes_dir,
            topics=topics,
            all_books=all_books,
            cross_links=cross_links,
            include_canvas=req.include_canvas,
        )
    elif target == "notion":
        preview = preview_notion_export(
            book,
            database_id=str(exp_cfg.get("notion_books_db_id") or ""),
            token=str(exp_cfg.get("notion_token") or ""),
        )
    elif target == "flomo":
        preview = preview_flomo_export(book, webhook_url=str(exp_cfg.get("flomo_webhook_url") or ""))
    elif target == "evernote_enex":
        preview = preview_enex_export(book)
    elif target == "docx":
        preview = preview_docx_export(book)
    elif target == "html_report":
        preview = preview_html_export(book, topics=topics)
    else:
        raise HTTPException(status_code=400, detail=f"不支持的导出目标：{req.target}")

    return {"ok": True, "preview": asdict(preview)}


@router.post("/export/execute")
def api_export_execute(req: ExportRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    book = _load_book_or_404(rt, req.book_id)
    exp_cfg = rt.config().get("exporters") or {}
    topics = rt.repo.list_topic_cards()
    all_books = _hydrate_books_for_topics(rt, book, rt.repo.list_books(), topics)
    cross_links = rt.repo.list_cross_links()
    target = req.target.strip().lower()
    out_dir = Path(req.output_dir_override).expanduser() if req.output_dir_override.strip() else rt.paths.exports_dir

    if target == "obsidian":
        full_cfg = rt.config()
        resolution = resolve_notes_dir(
            full_cfg,
            vault_override=req.vault_path_override.strip() or None,
            fallback_dir=out_dir / "obsidian",
        )
        result = execute_obsidian_export(
            book,
            notes_dir=resolution.notes_dir,
            canvas_folder=resolution.relative_folder,
            topics=topics,
            all_books=all_books,
            cross_links=cross_links,
            include_canvas=req.include_canvas,
        )
    elif target == "notion":
        result = execute_notion_export(
            book,
            token=str(exp_cfg.get("notion_token") or ""),
            database_id=str(exp_cfg.get("notion_books_db_id") or ""),
            repo=rt.repo,
            force_resend_uncertain=req.force_resend_uncertain,
        )
    elif target == "flomo":
        result = execute_flomo_export(
            book,
            webhook_url=str(exp_cfg.get("flomo_webhook_url") or ""),
            fallback_dir=out_dir / "flomo",
            repo=rt.repo,
            skip_uncertain=req.skip_uncertain,
            resend_uncertain=req.resend_uncertain,
        )
    elif target == "evernote_enex":
        result = execute_enex_export(book, output_dir=out_dir / "enex")
    elif target == "docx":
        result = export_book_to_docx(book, output_dir=out_dir / "word")
    elif target == "html_report":
        result = execute_html_export(book, output_dir=out_dir / "html", topics=topics)
    else:
        raise HTTPException(status_code=400, detail=f"不支持的导出目标：{req.target}")

    return {"ok": result.ok, "result": asdict(result)}


@router.get("/books/{book_id}/report.html", response_class=HTMLResponse)
def get_book_html_report(book_id: str, rt: AppRuntime = Depends(get_runtime)) -> HTMLResponse:
    book = _load_book_or_404(rt, book_id)
    topics = rt.repo.list_topic_cards()
    return HTMLResponse(content=render_book_html_report(book, topics=topics))
