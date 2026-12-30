"""极简阅读馆接口：直接读取配置的 Obsidian 阅读文件夹（或本地书库/演示数据）并返回展示数据。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ..config import (
    NotesDirResolution,
    add_ignored_book,
    inspect_notes_dir_differences,
    resolve_notes_dir,
    restore_books,
    save_app_config,
)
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


def _resolve_active_notes_dir(rt: AppRuntime) -> tuple[Path | None, NotesDirResolution]:
    if rt.vault_dir:
        resolution = resolve_notes_dir(rt.config(), vault_override=rt.vault_dir, folder_override="")
        if resolution.notes_dir and resolution.notes_dir.is_dir():
            return resolution.notes_dir, resolution
    resolution = resolve_notes_dir(rt.config())
    if resolution.notes_dir and resolution.notes_dir.is_dir():
        return resolution.notes_dir, resolution
    return None, resolution


def _resolve_active_vault(rt: AppRuntime) -> Path | None:
    active, _ = _resolve_active_notes_dir(rt)
    return active


def _load_gallery_payload(
    rt: AppRuntime,
    *,
    fetch_online: bool = False,
    extra_legacy_dirs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    cache_dir = rt.paths.home / "cache" / "covers"
    ignored_books = rt.config().get("ignored_books")
    vault, resolution = _resolve_active_notes_dir(rt)
    legacy_dirs = list(resolution.legacy_dirs)
    seen_paths = {item["path"] for item in legacy_dirs}
    for item in extra_legacy_dirs or []:
        if item["path"] not in seen_paths:
            legacy_dirs.append(item)
            seen_paths.add(item["path"])
    dir_warnings = [item["message"] for item in legacy_dirs]

    if vault is not None:
        payload = build_gallery_from_vault(
            vault,
            cache_dir=cache_dir,
            fetch_online=fetch_online,
            ignored_books=ignored_books,
        )
        return {
            **payload,
            "notes_dir": str(vault),
            "legacy_dirs": legacy_dirs,
            "directory_warnings": dir_warnings,
            "demo_mode": rt.demo_mode,
        }

    label = "示例书房" if rt.demo_mode else "本地书库"
    payload = build_gallery_from_repo(
        rt.repo,
        cache_dir=cache_dir,
        fetch_online=fetch_online,
        source_label=label,
        vault_dir="",
        ignored_books=ignored_books,
    )
    return {
        **payload,
        "notes_dir": "",
        "legacy_dirs": legacy_dirs,
        "directory_warnings": dir_warnings,
        "demo_mode": rt.demo_mode,
    }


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
    prev_dir = _resolve_active_vault(rt)
    prev_folder = str((rt.config().get("exporters") or {}).get("obsidian_folder") or "阅读")
    raw = body.vault_dir.strip()
    extra_legacy: list[dict[str, Any]] = []
    if raw:
        target = Path(raw).expanduser().resolve()
        if not target.is_dir():
            raise HTTPException(status_code=400, detail=f"找不到指定文件夹：{target}")
        save_app_config(
            rt.paths,
            {
                "exporters": {
                    "obsidian_notes_dir": str(target),
                    "obsidian_vault": str(target),
                    "obsidian_folder": "",
                }
            },
        )
        rt.vault_dir = target
        extra_legacy = inspect_notes_dir_differences(
            target,
            legacy_folder_name=prev_folder or "阅读",
            previous_dir=prev_dir,
        )
    else:
        save_app_config(
            rt.paths,
            {
                "exporters": {
                    "obsidian_notes_dir": "",
                    "obsidian_vault": "",
                    "obsidian_folder": "阅读",
                }
            },
        )
        rt.vault_dir = None

    payload = _load_gallery_payload(rt, fetch_online=False, extra_legacy_dirs=extra_legacy)
    return {"ok": True, **payload}


@router.delete("/books/{book_id}")
def remove_gallery_book(
    book_id: str,
    title: str = Query(default=""),
    external_id: str = Query(default=""),
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """隐藏书目，保留原有笔记及关联记录。"""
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
            "deleted_from_db": False,
        }
        add_ignored_book(
            rt.paths,
            external_id=removed_info["external_id"],
            title=removed_info["title"],
            book_id=removed_info["book_id"],
            author=removed_info["author"],
            source_mode=mode_tag,
        )

    payload = _load_gallery_payload(rt, fetch_online=False)
    return {"ok": True, "removed": removed_info, **payload}


@router.post("/books/restore")
def restore_gallery_book(
    body: RestoreBookRequest,
    rt: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """解除隐藏，直接显示原书及原有记录。"""
    try:
        result = restore_books(rt.paths, book_id=body.book_id, external_id=body.external_id,
                               title=body.title, restore_all=body.all)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {**result, **_load_gallery_payload(rt, fetch_online=False)}


@router.get("/standalone.html", response_class=HTMLResponse)
def get_standalone_gallery_html(
    fetch_covers: bool = Query(default=False),
    rt: AppRuntime = Depends(get_runtime),
) -> HTMLResponse:
    payload = _load_gallery_payload(rt, fetch_online=fetch_covers)
    return HTMLResponse(content=render_gallery_html(payload))
