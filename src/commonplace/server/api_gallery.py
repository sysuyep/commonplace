"""极简阅读馆接口：直接读取配置的 Obsidian 阅读文件夹（或本地书库/演示数据）并返回展示数据。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ..config import (
    add_ignored_book,
    clear_ignored_books,
    remove_ignored_book,
    save_app_config,
)
from ..demo import seed_demo_library
from ..gallery import (
    build_gallery_from_repo,
    build_gallery_from_vault,
    find_vault_book_ref,
    render_gallery_html,
)
from .deps import AppRuntime, get_runtime

router = APIRouter(prefix="/api/v1/gallery", tags=["gallery"])


class FolderUpdateRequest(BaseModel):
    vault_dir: str = ""


class RestoreBookRequest(BaseModel):
    book_id: str = ""
    title: str = ""
    external_id: str = ""
    all: bool = False


def _resolve_active_vault(rt: AppRuntime) -> Path | None:
    if rt.vault_dir:
        p = Path(rt.vault_dir).expanduser().resolve()
        if p.is_dir():
            return p
    cfg_vault = str((rt.config().get("exporters") or {}).get("obsidian_vault") or "").strip()
    if cfg_vault:
        p = Path(cfg_vault).expanduser().resolve()
        if p.is_dir():
            return p
    return None


def _load_gallery_payload(rt: AppRuntime, *, fetch_online: bool = False) -> dict[str, Any]:
    cache_dir = rt.paths.home / "cache" / "covers"
    ignored_books = rt.config().get("ignored_books")
    vault = _resolve_active_vault(rt)
    if vault is not None:
        payload = build_gallery_from_vault(
            vault,
            cache_dir=cache_dir,
            fetch_online=fetch_online,
            ignored_books=ignored_books,
        )
        return {**payload, "demo_mode": rt.demo_mode}

    label = "示例书房" if rt.demo_mode else "本地书库"
    payload = build_gallery_from_repo(
        rt.repo,
        cache_dir=cache_dir,
        fetch_online=fetch_online,
        source_label=label,
        vault_dir="",
        ignored_books=ignored_books,
    )
    return {**payload, "demo_mode": rt.demo_mode}


@router.get("")
def get_gallery(
    fetch_covers: bool = Query(default=False),
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    payload = _load_gallery_payload(rt, fetch_online=fetch_covers)
    return {"ok": True, **payload}


@router.put("/folder")
def set_gallery_folder(
    body: FolderUpdateRequest,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    raw = body.vault_dir.strip()
    if raw:
        target = Path(raw).expanduser().resolve()
        if not target.is_dir():
            raise HTTPException(status_code=400, detail=f"找不到指定文件夹：{target}")
        save_app_config(rt.paths, {"exporters": {"obsidian_vault": str(target)}})
        rt.vault_dir = target
    else:
        save_app_config(rt.paths, {"exporters": {"obsidian_vault": ""}})
        rt.vault_dir = None

    payload = _load_gallery_payload(rt, fetch_online=False)
    return {"ok": True, **payload}


@router.delete("/books/{book_id}")
def remove_gallery_book(
    book_id: str,
    title: str = Query(default=""),
    external_id: str = Query(default=""),
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """移出书架：正式本地书库模式删除数据库记录并写入忽略列表；vault 与示例书房模式仅写入忽略列表以便随时恢复。"""
    vault = _resolve_active_vault(rt)
    if vault is not None:
        ref = find_vault_book_ref(vault, book_id=book_id, title=title, external_id=external_id)
        if ref is None:
            raise HTTPException(status_code=404, detail=f"未在当前目录找到指定书籍：{book_id}")
        removed_info = {
            "book_id": ref["book_id"],
            "external_id": ref["external_id"],
            "title": ref["title"],
            "author": ref["author"],
            "source_mode": "vault",
            "deleted_from_db": False,
        }
        add_ignored_book(
            rt.paths,
            external_id=removed_info["external_id"],
            title=removed_info["title"],
            book_id=removed_info["book_id"],
            author=removed_info["author"],
            source_mode="vault",
        )
    else:
        book = rt.repo.get_book(book_id)
        if not book:
            raise HTTPException(status_code=404, detail=f"未找到指定书籍：{book_id}")
        mode_tag = "demo" if rt.demo_mode else "library"
        removed_info = {
            "book_id": book["id"],
            "external_id": str(book.get("external_book_id") or external_id.strip()),
            "title": str(book.get("title_clean") or book.get("title") or title.strip()),
            "author": str(book.get("author") or ""),
            "source_mode": mode_tag,
            "deleted_from_db": not rt.demo_mode,
        }
        add_ignored_book(
            rt.paths,
            external_id=removed_info["external_id"],
            title=removed_info["title"],
            book_id=removed_info["book_id"],
            author=removed_info["author"],
            source_mode=mode_tag,
        )
        if not rt.demo_mode:
            rt.repo.delete_book(book["id"])

    payload = _load_gallery_payload(rt, fetch_online=False)
    return {"ok": True, "removed": removed_info, **payload}


@router.post("/books/restore")
def restore_gallery_book(
    body: RestoreBookRequest,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """从忽略列表恢复书目（vault 与示例书房模式立即重现；正式本地书库模式解除忽略限制以便重新同步）。"""
    if body.all:
        clear_ignored_books(rt.paths)
    else:
        if not (body.book_id.strip() or body.title.strip() or body.external_id.strip()):
            raise HTTPException(status_code=400, detail="请提供 book_id、title、external_id 或设置 all=true。")
        remove_ignored_book(
            rt.paths,
            external_id=body.external_id,
            title=body.title,
            book_id=body.book_id,
        )
    if rt.demo_mode and _resolve_active_vault(rt) is None and len(rt.repo.list_books()) < 5:
        seed_demo_library(rt.repo, force_reset=True)
    payload = _load_gallery_payload(rt, fetch_online=False)
    return {"ok": True, **payload}


@router.get("/standalone.html", response_class=HTMLResponse)
def get_standalone_gallery_html(
    fetch_covers: bool = Query(default=False),
    rt: AppRuntime = Depends(get_runtime),
) -> HTMLResponse:
    payload = _load_gallery_payload(rt, fetch_online=fetch_covers)
    return HTMLResponse(content=render_gallery_html(payload))
