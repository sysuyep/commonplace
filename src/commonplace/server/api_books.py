"""书库、多平台导入、L1–L4 语境增强、公版/直链书源定位与灵感池接口。"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from ..config import is_book_ignored
from ..context import (
    align_book_evidence_with_ebook,
    attach_context_snippet,
    build_l1_context_pack,
    identify_ambiguous_highlights,
    ocr_book_page_via_llm,
)
from ..ingestors import (
    WeReadClient,
    auto_parse_input,
    find_macos_apple_books_dbs,
    read_apple_books_sqlite,
    sync_book_payload,
    sync_book_payloads,
)
from ..models import NormalizedBookPayload, SyncDiffSummary
from ..sources import resolve_all_book_sources
from ..synthesis import compose_book_synthesis, scan_cross_book_resonance
from .deps import AppRuntime, get_runtime

router = APIRouter(prefix="/api/v1", tags=["books"])


class TextImportRequest(BaseModel):
    raw_text: str = Field(..., min_length=1)
    platform: str = "auto"
    filename: str = ""
    title_hint: str = ""
    author_hint: str = ""
    auto_scan_graph: bool = True


class WeReadApiSyncRequest(BaseModel):
    book_id: str = ""
    keyword: str = ""
    include_crowd_highlights: bool = True
    next_cursor: int | None = Field(default=None, ge=0, strict=True)
    max_pages: int = Field(default=40, ge=1, le=200)


class PatchContextRequest(BaseModel):
    evidence_id: str | None = None
    snippet_text: str = Field(..., min_length=1)
    source_label: str = "用户阅读器局部补段"


class IngestLocalEbookRequest(BaseModel):
    ebook_path: str = Field(..., min_length=1)
    before: int = 2
    after: int = 3
    max_attach: int | None = None
    confirmed: bool = False


class SparkCreateRequest(BaseModel):
    content: str = Field(..., min_length=1)
    session_id: str | None = None
    related_evidence_ids: list[str] = Field(default_factory=list)


class SparkUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(parked|merged|archived)$")


class ComposeBookRequest(BaseModel):
    research_markdown: str | None = None
    themes: list[str] | None = None


@router.get("/books")
def list_books(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    books = rt.repo.list_visible_books()
    bk_db, ae_db = find_macos_apple_books_dbs()
    return {
        "books": books,
        "apple_books_available": bool(bk_db and ae_db),
    }


@router.get("/books/{book_id}")
def get_book_detail(book_id: str, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    book = rt.repo.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="未找到指定书籍。")
    ambiguous = identify_ambiguous_highlights(rt.repo, book_id, limit=4)
    latest_dialogue = rt.repo.get_latest_dialogue_for_book(book_id)
    all_links = [
        l
        for l in rt.repo.list_cross_links()
        if l["source_book_id"] == book_id or l["target_book_id"] == book_id
    ]
    return {
        "book": book,
        "ambiguous_highlights": ambiguous,
        "latest_dialogue": latest_dialogue,
        "related_cross_links": all_links,
    }


@router.delete("/books/{book_id}")
def delete_book(book_id: str, confirm: str = "", rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    if confirm != "true":
        raise HTTPException(status_code=400, detail="彻底删除将清除书籍和关联记录，无法撤销。请再次确认。")
    counts = rt.repo.permanently_delete_book(book_id, confirm=True)
    if not counts:
        raise HTTPException(status_code=404, detail="书籍不存在。")
    return {
        "ok": True, "deleted_book_id": book_id, "deleted_counts": counts,
        "message": "已彻底删除该书、划线、语境、对话、思考主线、灵感与跨书关联。专题卡、圆桌记录、年度回顾和笔记文件均保留。",
    }


def _import_payloads(rt: AppRuntime, payloads: list[NormalizedBookPayload], *, scan: bool = True) -> dict[str, Any]:
    result = sync_book_payloads(rt.repo, payloads)
    if scan and result["imported_count"] and len(rt.repo.list_visible_books()) >= 2:
        scan_cross_book_resonance(rt.repo, llm_config=None)
    return result


@router.post("/books/import")
def import_text_notes(req: TextImportRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    try:
        payloads = auto_parse_input(
            req.raw_text,
            platform=req.platform,
            filename=req.filename,
            title_hint=req.title_hint,
            author_hint=req.author_hint,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return _import_payloads(rt, payloads, scan=req.auto_scan_graph)


@router.post("/books/import-file")
async def import_file_notes(
    file: UploadFile = File(...),
    platform: str = Form("auto"),
    title_hint: str = Form(""),
    author_hint: str = Form(""),
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    raw_bytes = await file.read()
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("gb18030", errors="replace")
    try:
        payloads = auto_parse_input(
            text,
            platform=platform,
            filename=file.filename or "",
            title_hint=title_hint,
            author_hint=author_hint,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {**_import_payloads(rt, payloads), "filename": file.filename}


@router.post("/books/import-apple-books")
def import_apple_books(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    payloads = read_apple_books_sqlite()
    if not payloads:
        raise HTTPException(
            status_code=404,
            detail="未在本机检测到包含有效划线的 Apple Books 本地数据库（仅支持 macOS 自动直读，其余系统可导入共享文本）。",
        )
    return _import_payloads(rt, payloads)


@router.post("/books/import-weread-api")
def import_weread_api(req: WeReadApiSyncRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    full_cfg = rt.config()
    target_id = req.book_id.strip()
    if target_id and is_book_ignored(full_cfg.get("ignored_books"), external_id=target_id):
        diff = SyncDiffSummary.ignored("")
        return {"ok": True, "skipped_ignored": True, "applied": False, "result": asdict(diff), "book_id": target_id,
                "is_complete": False, "truncated_reason": "", "next_cursor": None}
    cfg = full_cfg.get("weread") or {}
    api_key = str(cfg.get("api_key") or "").strip()
    if not api_key:
        raise HTTPException(status_code=400, detail="尚未配置微信读书 WEREAD_API_KEY，请在设置页填写或改用零配置纯文本粘贴导入。")
    try:
        client = WeReadClient(api_key, skill_version=str(cfg.get("skill_version") or "1.0.4"))
        if not target_id and req.keyword.strip():
            hits = client.search_books(req.keyword.strip(), count=5)
            if not hits:
                raise HTTPException(status_code=404, detail=f"未在微信读书检索到「{req.keyword}」。")
            first = hits[0]
            target_id = str(first.get("bookId") or first.get("bookInfo", {}).get("bookId") or "")
        if not target_id:
            raise HTTPException(status_code=400, detail="请提供微信读书 book_id 或书名关键词。")
        resume = None
        if req.next_cursor is not None:
            resume = rt.repo.review_checkpoint(target_id)
            if not resume or resume.get("next_cursor") != req.next_cursor:
                raise HTTPException(status_code=409, detail="续传位置与书库记录不符，请从首页重新同步。")
        payload = client.fetch_book_payload(
            target_id, include_crowd_highlights=req.include_crowd_highlights,
            max_pages=req.max_pages, resume=resume,
        )
        complete = payload.metadata.get("is_complete") is True
        diff = sync_book_payload(
            rt.repo,
            payload,
            mark_missing_deleted=complete,
        )
        if not diff.skipped_ignored:
            rt.repo.save_review_checkpoint(target_id, payload.review_checkpoint)
        return {
            "ok": True, "skipped_ignored": diff.skipped_ignored, "result": asdict(diff),
            "book_id": target_id, "is_complete": complete, "applied": complete and not diff.skipped_ignored,
            "truncated_reason": payload.metadata.get("truncated_reason", ""),
            "next_cursor": payload.metadata.get("next_cursor") if not diff.skipped_ignored else None,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail="微信读书同步失败，请检查网络和授权后重试。") from exc


@router.get("/books/{book_id}/resolve-sources")
def resolve_sources(
    book_id: str,
    enable_network: bool = Query(True),
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    book = rt.repo.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="未找到指定书籍。")
    providers_doc = rt.providers()
    resolved = resolve_all_book_sources(book, providers_doc, enable_network=enable_network)
    l1_pack = build_l1_context_pack(rt.repo, book_id, enable_network=False)
    return {
        **resolved,
        "l1_summary": {
            "context_level": l1_pack["context_level"],
            "crowd_highlight_count": l1_pack["crowd_highlight_count"],
        },
    }


@router.post("/books/{book_id}/patch-context")
def patch_book_context(
    book_id: str,
    req: PatchContextRequest,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    if not rt.repo.get_book(book_id):
        raise HTTPException(status_code=404, detail="未找到指定书籍。")
    block = attach_context_snippet(
        rt.repo,
        book_id=book_id,
        evidence_id=req.evidence_id,
        snippet_text=req.snippet_text,
        source_label=req.source_label,
    )
    return {"ok": True, "context_block": block, "book": rt.repo.get_book(book_id)}


@router.post("/books/{book_id}/patch-context-image")
async def patch_context_from_image(
    book_id: str,
    file: UploadFile = File(...),
    evidence_id: str = Form(""),
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    if not rt.repo.get_book(book_id):
        raise HTTPException(status_code=404, detail="未找到指定书籍。")
    img_bytes = await file.read()
    try:
        extracted = ocr_book_page_via_llm(
            img_bytes,
            mime_type=file.content_type or "image/png",
            llm_config=rt.config().get("llm") or {},
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    block = attach_context_snippet(
        rt.repo,
        book_id=book_id,
        evidence_id=evidence_id or None,
        snippet_text=extracted,
        source_label=f"阅读界面截图识别｜{file.filename or 'image'}",
    )
    return {"ok": True, "extracted_text": extracted, "context_block": block}


@router.post("/books/{book_id}/ingest-local")
def ingest_local_for_book(
    book_id: str,
    req: IngestLocalEbookRequest,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    try:
        result = align_book_evidence_with_ebook(
            rt.repo,
            book_id=book_id,
            ebook_path=Path(req.ebook_path),
            cache_root=rt.paths.book_cache_dir,
            before=req.before,
            after=req.after,
            max_attach=req.max_attach,
            confirmed=req.confirmed,
        )
        return result
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/books/{book_id}/compose")
def compose_book_notes(
    book_id: str,
    req: ComposeBookRequest | None = None,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    try:
        res = compose_book_synthesis(
            rt.repo,
            book_id,
            llm_config=rt.config().get("llm"),
            research_markdown=req.research_markdown if req else None,
            themes=req.themes if req else None,
        )
        return res
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/books/{book_id}/sparks")
def create_spark(book_id: str, req: SparkCreateRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    if not rt.repo.get_book(book_id):
        raise HTTPException(status_code=404, detail="未找到指定书籍。")
    spark = rt.repo.add_idea_spark(
        book_id=book_id,
        session_id=req.session_id,
        content=req.content,
        related_evidence_ids=req.related_evidence_ids,
    )
    return {"ok": True, "spark": spark}


@router.patch("/sparks/{spark_id}")
def update_spark(spark_id: str, req: SparkUpdateRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    updated = rt.repo.update_idea_spark_status(spark_id, req.status)
    if not updated:
        raise HTTPException(status_code=404, detail="灵感记录不存在。")
    return {"ok": True, "spark_id": spark_id, "status": req.status}
