"""书库、多平台导入、L1–L4 语境增强、公版/直链书源定位与灵感池接口。"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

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
)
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


class PatchContextRequest(BaseModel):
    evidence_id: str | None = None
    snippet_text: str = Field(..., min_length=1)
    source_label: str = "用户阅读器局部补段"


class IngestLocalEbookRequest(BaseModel):
    ebook_path: str = Field(..., min_length=1)
    before: int = 2
    after: int = 3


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
    books = rt.repo.list_books()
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
def delete_book(book_id: str, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    deleted = rt.repo.delete_book(book_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="书籍不存在。")
    return {"ok": True, "deleted_book_id": book_id}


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

    summaries = [asdict(sync_book_payload(rt.repo, payload)) for payload in payloads]
    if req.auto_scan_graph and len(rt.repo.list_books()) >= 2:
        scan_cross_book_resonance(rt.repo, llm_config=None)
    return {
        "ok": True,
        "imported_count": len(summaries),
        "results": summaries,
    }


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
    summaries = [asdict(sync_book_payload(rt.repo, payload)) for payload in payloads]
    if len(rt.repo.list_books()) >= 2:
        scan_cross_book_resonance(rt.repo, llm_config=None)
    return {
        "ok": True,
        "filename": file.filename,
        "imported_count": len(summaries),
        "results": summaries,
    }


@router.post("/books/import-apple-books")
def import_apple_books(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    payloads = read_apple_books_sqlite()
    if not payloads:
        raise HTTPException(
            status_code=404,
            detail="未在本机检测到包含有效划线的 Apple Books 本地数据库（仅支持 macOS 自动直读，其余系统可导入共享文本）。",
        )
    ignored = rt.config().get("ignored_books")
    summaries = [asdict(sync_book_payload(rt.repo, payload, ignored_books=ignored)) for payload in payloads]
    if len(rt.repo.list_books()) >= 2:
        scan_cross_book_resonance(rt.repo, llm_config=None)
    return {
        "ok": True,
        "imported_count": len(summaries),
        "results": summaries,
    }


@router.post("/books/import-weread-api")
def import_weread_api(req: WeReadApiSyncRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    full_cfg = rt.config()
    cfg = full_cfg.get("weread") or {}
    api_key = str(cfg.get("api_key") or "").strip()
    if not api_key:
        raise HTTPException(status_code=400, detail="尚未配置微信读书 WEREAD_API_KEY，请在设置页填写或改用零配置纯文本粘贴导入。")
    try:
        client = WeReadClient(api_key, skill_version=str(cfg.get("skill_version") or "1.0.4"))
        target_id = req.book_id.strip()
        if not target_id and req.keyword.strip():
            hits = client.search_books(req.keyword.strip(), count=5)
            if not hits:
                raise HTTPException(status_code=404, detail=f"未在微信读书检索到「{req.keyword}」。")
            first = hits[0]
            target_id = str(first.get("bookId") or first.get("bookInfo", {}).get("bookId") or "")
        if not target_id:
            raise HTTPException(status_code=400, detail="请提供微信读书 book_id 或书名关键词。")
        payload = client.fetch_book_payload(target_id, include_crowd_highlights=req.include_crowd_highlights)
        diff = sync_book_payload(
            rt.repo,
            payload,
            mark_missing_deleted=True,
            ignored_books=full_cfg.get("ignored_books"),
        )
        return {"ok": True, "skipped_ignored": diff.skipped_ignored, "result": asdict(diff)}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"微信读书接口同步失败：{exc}") from exc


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
