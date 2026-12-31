"""DeepSeek Harness 插件后端桥接脚本：直接复用 commonplace.gallery 模块读写阅读目录与生成离线页。"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# 允许在源码目录或已安装环境中直接导入 commonplace
REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from commonplace import config as app_config  # noqa: E402
from commonplace.config import (  # noqa: E402
    add_ignored_book,
    clear_ignored_books,
    get_app_paths,
    load_app_config,
    normalize_ignored_books,
    normalize_ignored_title,
    remove_ignored_book,
    save_app_config,
)
from commonplace.demo import seed_demo_library  # noqa: E402
from commonplace.gallery import (  # noqa: E402
    build_gallery_from_repo,
    build_gallery_from_vault,
    find_vault_book_ref,
    render_gallery_html,
    write_gallery_html,
)
from commonplace.storage import Database, LibraryRepository  # noqa: E402


_TOPIC_SUBDIR_NAMES = ("主题阅读", "主题对读", "对比视角", "跨书专题", "核心专题", "专题")


@dataclass(frozen=True)
class _FallbackNotesDirResolution:
    notes_dir: Path | None
    vault_root: Path | None
    relative_folder: str
    source: str
    is_configured: bool
    warnings: list[str]
    legacy_dirs: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "notes_dir": str(self.notes_dir) if self.notes_dir is not None else "",
            "vault_root": str(self.vault_root) if self.vault_root is not None else "",
            "relative_folder": self.relative_folder,
            "source": self.source,
            "is_configured": self.is_configured,
            "warnings": list(self.warnings),
            "legacy_dirs": list(self.legacy_dirs),
        }


def _clean_folder_name(raw: Any) -> str:
    text = str(raw or "").strip().strip("/\\")
    if text in {"", "."}:
        return ""
    return text


def _has_obsidian_marker(directory: Path) -> bool:
    try:
        return (directory / ".obsidian").is_dir()
    except OSError:
        return False


def _collect_note_files(directory: Path) -> list[str]:
    if not directory.is_dir():
        return []
    found: list[str] = []
    for fp in sorted(directory.glob("*.md")):
        if not fp.name.startswith("."):
            found.append(fp.name)
    for fp in sorted(directory.glob("*.canvas")):
        if not fp.name.startswith("."):
            found.append(fp.name)
    for sub in _TOPIC_SUBDIR_NAMES:
        sub_dir = directory / sub
        if sub_dir.is_dir():
            for fp in sorted(sub_dir.glob("*.md")):
                if not fp.name.startswith("."):
                    found.append(f"{sub}/{fp.name}")
    return found


def _inspect_notes_dir_differences(
    notes_dir: Path | None,
    *,
    legacy_folder_name: str = "阅读",
    previous_dir: Path | None = None,
) -> list[dict[str, Any]]:
    shared_fn = getattr(app_config, "inspect_notes_dir_differences", None)
    if callable(shared_fn):
        return shared_fn(
            notes_dir,
            legacy_folder_name=legacy_folder_name,
            previous_dir=previous_dir,
        )
    if notes_dir is None:
        return []
    target = notes_dir.expanduser().resolve()
    diffs: list[dict[str, Any]] = []
    seen_paths: set[Path] = {target}

    folder = _clean_folder_name(legacy_folder_name) or "阅读"
    nested = (target / folder).resolve()
    if nested not in seen_paths and nested.is_dir():
        files = _collect_note_files(nested)
        if files:
            seen_paths.add(nested)
            diffs.append(
                {
                    "kind": "legacy_nested_dir",
                    "path": str(nested),
                    "note_files": files,
                    "note_count": len(files),
                    "message": (
                        f"检测到旧嵌套目录 {nested} 中仍有 {len(files)} 个笔记文件，"
                        "系统未自动移动这些文件，请按需手动核对整理。"
                    ),
                }
            )

    if previous_dir is not None:
        prev = previous_dir.expanduser().resolve()
        if prev not in seen_paths and prev.is_dir():
            files = _collect_note_files(prev)
            if files:
                seen_paths.add(prev)
                diffs.append(
                    {
                        "kind": "previous_notes_dir",
                        "path": str(prev),
                        "note_files": files,
                        "note_count": len(files),
                        "message": (
                            f"原笔记目录 {prev} 中保留有 {len(files)} 个笔记文件，"
                            "更改目录不会自动移动已有文件。"
                        ),
                    }
                )
    return diffs


def _disambiguate_vault_dir(
    base_dir: Path,
    folder: str,
    *,
    treat_as_override: bool = False,
) -> tuple[Path, Path, str, str]:
    if not folder:
        if _has_obsidian_marker(base_dir.parent):
            return base_dir, base_dir.parent, base_dir.name, ("override" if treat_as_override else "direct_vault_dir")
        return base_dir, base_dir, "", ("override" if treat_as_override else "direct_vault_dir")
    if base_dir.name == folder:
        return base_dir, base_dir.parent, folder, "direct_vault_dir"
    if _has_obsidian_marker(base_dir):
        return base_dir / folder, base_dir, folder, "legacy_vault_subfolder"
    if _collect_note_files(base_dir):
        if _has_obsidian_marker(base_dir.parent):
            return base_dir, base_dir.parent, base_dir.name, "direct_vault_dir"
        return base_dir, base_dir, "", "direct_vault_dir"
    return base_dir / folder, base_dir, folder, "legacy_vault_subfolder"


def _resolve_notes_dir(
    config: dict[str, Any] | None = None,
    *,
    vault_override: str | Path | None = None,
    folder_override: str | None = None,
    fallback_dir: Path | None = None,
    previous_dir: Path | None = None,
) -> Any:
    shared_fn = getattr(app_config, "resolve_notes_dir", None)
    if callable(shared_fn):
        return shared_fn(
            config,
            vault_override=vault_override,
            folder_override=folder_override,
            fallback_dir=fallback_dir,
            previous_dir=previous_dir,
        )

    if isinstance(config, dict) and isinstance(config.get("exporters"), dict):
        exp_cfg: dict[str, Any] = config["exporters"]
    elif isinstance(config, dict):
        exp_cfg = config
    else:
        exp_cfg = {}

    cfg_notes_dir = str(exp_cfg.get("obsidian_notes_dir") or "").strip()
    cfg_vault = str(exp_cfg.get("obsidian_vault") or "").strip()
    has_cfg_folder = "obsidian_folder" in exp_cfg
    cfg_folder = _clean_folder_name(exp_cfg.get("obsidian_folder")) if has_cfg_folder else "阅读"
    legacy_folder_hint = _clean_folder_name(folder_override) or cfg_folder or "阅读"

    notes_dir: Path | None = None
    vault_root: Path | None = None
    relative_folder = ""
    source = "unconfigured"
    is_configured = False

    override_raw = str(vault_override).strip() if vault_override is not None else ""
    if override_raw:
        base = Path(override_raw).expanduser().resolve()
        eff_folder = _clean_folder_name(folder_override) if folder_override is not None else cfg_folder
        notes_dir, vault_root, relative_folder, source = _disambiguate_vault_dir(
            base,
            eff_folder,
            treat_as_override=True,
        )
        is_configured = True
    elif cfg_notes_dir:
        notes_dir = Path(cfg_notes_dir).expanduser().resolve()
        if _has_obsidian_marker(notes_dir.parent):
            vault_root = notes_dir.parent
            relative_folder = notes_dir.name
        else:
            vault_root = notes_dir
            relative_folder = ""
        source = "explicit_notes_dir"
        is_configured = True
    elif cfg_vault:
        base = Path(cfg_vault).expanduser().resolve()
        eff_folder = _clean_folder_name(folder_override) if folder_override is not None else cfg_folder
        notes_dir, vault_root, relative_folder, source = _disambiguate_vault_dir(
            base,
            eff_folder,
            treat_as_override=False,
        )
        is_configured = True
    elif fallback_dir is not None:
        fb = Path(fallback_dir).expanduser().resolve()
        eff_folder = _clean_folder_name(folder_override) if folder_override is not None else (cfg_folder or "阅读")
        if not eff_folder or fb.name == eff_folder:
            notes_dir = fb
            vault_root = fb
            relative_folder = ""
        else:
            notes_dir = fb / eff_folder
            vault_root = fb
            relative_folder = eff_folder
        source = "fallback"
        is_configured = False

    legacy_dirs = _inspect_notes_dir_differences(
        notes_dir,
        legacy_folder_name=legacy_folder_hint,
        previous_dir=previous_dir,
    )
    warnings = [item["message"] for item in legacy_dirs]
    return _FallbackNotesDirResolution(
        notes_dir=notes_dir,
        vault_root=vault_root,
        relative_folder=relative_folder,
        source=source,
        is_configured=is_configured,
        warnings=warnings,
        legacy_dirs=legacy_dirs,
    )


def _resolve_active_notes_dir(cfg: dict[str, Any]) -> tuple[Path | None, Any]:
    resolution = _resolve_notes_dir(cfg)
    if resolution.notes_dir and resolution.notes_dir.is_dir():
        return resolution.notes_dir, resolution
    return None, resolution


def _find_repo_book(
    repo: LibraryRepository,
    *,
    book_id: str = "",
    title: str = "",
    external_id: str = "",
) -> dict[str, Any] | None:
    bid = str(book_id or "").strip()
    eid = str(external_id or "").strip()
    title_key = normalize_ignored_title(title).casefold()
    if bid:
        return repo.get_book(bid)
    if not (eid or title_key):
        return None
    for summary in repo.list_books():
        s_eid = str(summary.get("external_book_id") or "").strip()
        s_title = normalize_ignored_title(str(summary.get("title_clean") or summary.get("title") or "")).casefold()
        if (eid and s_eid == eid) or (title_key and s_title == title_key):
            return repo.get_book(summary["id"])
    return None


def _load_payload(
    home_override: str | None,
    *,
    fetch_online: bool = False,
    extra_legacy_dirs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    paths = get_app_paths(home_override, demo=False)
    cache_dir = paths.home / "cache" / "covers"
    cfg = load_app_config(paths)
    ignored_books = normalize_ignored_books(cfg.get("ignored_books"))
    vault_path, resolution = _resolve_active_notes_dir(cfg)
    legacy_dirs = list(resolution.legacy_dirs)
    seen_paths = {item["path"] for item in legacy_dirs}
    for item in extra_legacy_dirs or []:
        if item["path"] not in seen_paths:
            legacy_dirs.append(item)
            seen_paths.add(item["path"])
    dir_warnings = [item["message"] for item in legacy_dirs]

    if vault_path is not None:
        payload = build_gallery_from_vault(
            vault_path,
            cache_dir=cache_dir,
            fetch_online=fetch_online,
            ignored_books=ignored_books,
        )
        return {
            **payload,
            "notes_dir": str(vault_path),
            "legacy_dirs": legacy_dirs,
            "directory_warnings": dir_warnings,
            "demo_mode": False,
        }

    # 若本地正式书库已有书籍（或用户曾从本地正式书库移出书籍）则展示正式书库；否则加载 5 册示例书房
    has_real_books = False
    repo: LibraryRepository | None = None
    if paths.db_file.is_file():
        repo = LibraryRepository(Database(paths.db_file))
        has_real_books = bool(repo.list_books())
    has_removed_real_books = any(
        entry.get("source_mode") == "library" for entry in ignored_books.get("entries", [])
    )
    if has_real_books or has_removed_real_books:
        if repo is None:
            repo = LibraryRepository(Database(paths.db_file))
        payload = build_gallery_from_repo(
            repo,
            cache_dir=cache_dir,
            fetch_online=fetch_online,
            source_label="本地书库",
            vault_dir="",
            ignored_books=ignored_books,
        )
        return {
            **payload,
            "notes_dir": "",
            "legacy_dirs": legacy_dirs,
            "directory_warnings": dir_warnings,
            "demo_mode": False,
        }

    demo_paths = get_app_paths(home_override, demo=True)
    demo_cfg = load_app_config(demo_paths)
    demo_ignored = normalize_ignored_books(demo_cfg.get("ignored_books"))
    demo_repo = LibraryRepository(Database(demo_paths.db_file))
    if not demo_repo.list_books():
        seed_demo_library(demo_repo, force_reset=False)
    payload = build_gallery_from_repo(
        demo_repo,
        cache_dir=cache_dir,
        fetch_online=fetch_online,
        source_label="示例书房",
        vault_dir="",
        ignored_books=demo_ignored,
    )
    return {
        **payload,
        "notes_dir": "",
        "legacy_dirs": legacy_dirs,
        "directory_warnings": dir_warnings,
        "demo_mode": True,
    }


def _handle_remove_book(
    home_override: str | None,
    *,
    book_id: str = "",
    title: str = "",
    external_id: str = "",
) -> dict[str, Any]:
    bid = str(book_id or "").strip()
    raw_title = str(title or "").strip()
    eid = str(external_id or "").strip()
    if not (bid or raw_title or eid):
        return {"ok": False, "status": 400, "error": "请提供 book_id、title 或 external_id。"}

    paths = get_app_paths(home_override, demo=False)
    cfg = load_app_config(paths)
    ignored_books = normalize_ignored_books(cfg.get("ignored_books"))
    vault_path, _ = _resolve_active_notes_dir(cfg)

    if vault_path is not None:
        ref = find_vault_book_ref(vault_path, book_id=bid, title=raw_title, external_id=eid)
        if ref is None and (bid or not (raw_title or eid)):
            return {"ok": False, "status": 404, "error": f"未在当前目录找到指定书籍：{bid or raw_title or eid}"}
        removed_info = {
            "book_id": ref["book_id"] if ref else bid,
            "external_id": ref["external_id"] if ref else eid,
            "title": ref["title"] if ref else raw_title,
            "author": ref["author"] if ref else "",
            "source_mode": "vault",
            "deleted_from_db": False,
        }
        add_ignored_book(
            paths,
            external_id=removed_info["external_id"],
            title=removed_info["title"],
            book_id=removed_info["book_id"],
            author=removed_info["author"],
            source_mode="vault",
        )
        payload = _load_payload(home_override, fetch_online=False)
        return {"ok": True, "data": {**payload, "removed": removed_info}}

    has_real_books = False
    if paths.db_file.is_file():
        repo = LibraryRepository(Database(paths.db_file))
        found = _find_repo_book(repo, book_id=bid, title=raw_title, external_id=eid)
        if found is not None:
            removed_info = {
                "book_id": found["id"],
                "external_id": str(found.get("external_book_id") or eid),
                "title": str(found.get("title_clean") or found.get("title") or raw_title),
                "author": str(found.get("author") or ""),
                "source_mode": "library",
                "deleted_from_db": False,
            }
            add_ignored_book(
                paths,
                external_id=removed_info["external_id"],
                title=removed_info["title"],
                book_id=removed_info["book_id"],
                author=removed_info["author"],
                source_mode="library",
            )
            payload = _load_payload(home_override, fetch_online=False)
            return {"ok": True, "data": {**payload, "removed": removed_info}}
        has_real_books = bool(repo.list_books())

    has_removed_real_books = any(
        entry.get("source_mode") == "library" for entry in ignored_books.get("entries", [])
    )
    if not has_real_books and not has_removed_real_books:
        demo_paths = get_app_paths(home_override, demo=True)
        demo_repo = LibraryRepository(Database(demo_paths.db_file))
        if not demo_repo.list_books():
            seed_demo_library(demo_repo, force_reset=False)
        demo_found = _find_repo_book(demo_repo, book_id=bid, title=raw_title, external_id=eid)
        if demo_found is not None:
            removed_info = {
                "book_id": demo_found["id"],
                "external_id": str(demo_found.get("external_book_id") or eid),
                "title": str(demo_found.get("title_clean") or demo_found.get("title") or raw_title),
                "author": str(demo_found.get("author") or ""),
                "source_mode": "demo",
                "deleted_from_db": False,
            }
            add_ignored_book(
                demo_paths,
                external_id=removed_info["external_id"],
                title=removed_info["title"],
                book_id=removed_info["book_id"],
                author=removed_info["author"],
                source_mode="demo",
            )
            payload = _load_payload(home_override, fetch_online=False)
            return {"ok": True, "data": {**payload, "removed": removed_info}}

    if bid:
        return {"ok": False, "status": 404, "error": f"未找到指定书籍：{bid}"}

    if raw_title or eid:
        removed_info = {
            "book_id": "",
            "external_id": eid,
            "title": raw_title,
            "author": "",
            "source_mode": "ignore_rule",
            "deleted_from_db": False,
        }
        add_ignored_book(
            paths,
            external_id=eid,
            title=raw_title,
            book_id="",
            source_mode="ignore_rule",
        )
        payload = _load_payload(home_override, fetch_online=False)
        return {"ok": True, "data": {**payload, "removed": removed_info}}

    return {"ok": False, "status": 404, "error": f"未找到指定书籍：{bid}"}


def _handle_restore_book(
    home_override: str | None,
    *,
    book_id: str = "",
    title: str = "",
    external_id: str = "",
    restore_all: bool = False,
) -> dict[str, Any]:
    paths = get_app_paths(home_override, demo=False)
    cfg = load_app_config(paths)
    vault_path, _ = _resolve_active_notes_dir(cfg)
    has_vault = vault_path is not None
    has_real_books = bool(paths.db_file.is_file() and LibraryRepository(Database(paths.db_file)).list_books())
    ignored_books = normalize_ignored_books(cfg.get("ignored_books"))
    has_removed_real_books = any(
        entry.get("source_mode") == "library" for entry in ignored_books.get("entries", [])
    )
    in_demo_mode = not has_vault and not has_real_books and not has_removed_real_books

    if not restore_all and not (
        str(book_id or "").strip() or str(title or "").strip() or str(external_id or "").strip()
    ):
        return {"ok": False, "status": 400, "error": "请提供 book_id、title、external_id 或传入 --all。"}

    target = get_app_paths(home_override, demo=True) if in_demo_mode else paths
    restore = getattr(app_config, "restore_books", None)
    if restore is not None:
        result = restore(target, book_id=book_id, title=title, external_id=external_id, restore_all=restore_all)
    else:
        before = app_config.get_ignored_books(target)
        after = clear_ignored_books(target) if restore_all else remove_ignored_book(
            target, book_id=book_id, title=title, external_id=external_id,
        )
        count = len(before["entries"]) - len(after["entries"])
        result = {"restored_count": count,
                  "message": f"已解除 {count} 本书的隐藏设置。" if count else "未找到匹配的隐藏书目。"}
    payload = _load_payload(home_override, fetch_online=False)
    return {"ok": True, "data": {**result, **payload}}


def _delete_from_legacy_library(repo: LibraryRepository, book_id: str, *, confirm: bool) -> dict[str, int]:
    """旧书库没有独立的彻底删除方法。在同一事务内统计影响范围并清理检索记录。"""
    if confirm is not True:
        raise ValueError("彻底删除前请再次确认。")
    with repo.db.transaction() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone():
            return {}
        counts = {"books": 1, "weread_review_checkpoints": 0}
        for table in ("chapters", "evidence_items", "context_blocks", "synthesis_threads",
                      "dialogue_sessions", "idea_sparks", "evidence_fts", "threads_fts"):
            counts[table] = conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE book_id = ?", (book_id,)
            ).fetchone()[0]
        counts["dialogue_turns"] = conn.execute(
            "SELECT COUNT(*) FROM dialogue_turns WHERE session_id IN "
            "(SELECT id FROM dialogue_sessions WHERE book_id = ?)", (book_id,)
        ).fetchone()[0]
        counts["cross_links"] = conn.execute(
            "SELECT COUNT(*) FROM cross_links WHERE source_book_id = ? OR target_book_id = ?",
            (book_id, book_id),
        ).fetchone()[0]
        conn.execute("DELETE FROM evidence_fts WHERE book_id = ?", (book_id,))
        conn.execute("DELETE FROM threads_fts WHERE book_id = ?", (book_id,))
        conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        return counts


def _handle_delete_book(home_override: str | None, *, book_id: str, confirm: bool = False) -> dict[str, Any]:
    if confirm is not True:
        return {"ok": False, "status": 400,
                "error": "彻底删除将永久删除该书及其划线、语境、对话、整理笔记、思考主线、灵感和跨书关联，无法恢复。请再次确认。"}
    bid = book_id.strip()
    if not bid:
        return {"ok": False, "status": 400, "error": "请选择要彻底删除的书目。"}
    paths = get_app_paths(home_override, demo=False)
    vault_path, _ = _resolve_active_notes_dir(load_app_config(paths))
    if vault_path is not None or not paths.db_file.is_file():
        return {"ok": False, "status": 403, "error": "仅可彻底删除本地书库中的书目。"}
    repo = LibraryRepository(Database(paths.db_file))
    if not repo.list_books():
        return {"ok": False, "status": 403, "error": "仅可彻底删除本地书库中的书目。"}
    delete = getattr(repo, "permanently_delete_book", None)
    counts = delete(bid, confirm=True) if delete else _delete_from_legacy_library(repo, bid, confirm=True)
    if not counts:
        return {"ok": False, "status": 404, "error": "书籍不存在。"}
    return {"ok": True, "data": {
        "ok": True, "deleted_book_id": bid, "deleted_counts": counts,
        "message": "已彻底删除该书、划线、语境、对话、思考主线、灵感与跨书关联。专题卡、圆桌记录、年度回顾和笔记文件均保留。",
    }}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DeepSeek Harness Reading Gallery Bridge")
    parser.add_argument("--home", default="", help="可选：覆盖私有数据目录（默认 ~/.commonplace）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_get = sub.add_parser("get")
    p_get.add_argument("--fetch-covers", action="store_true")

    p_folder = sub.add_parser("set-folder")
    p_folder.add_argument("--vault", default="")

    p_remove = sub.add_parser("remove-book")
    p_remove.add_argument("--book-id", default="")
    p_remove.add_argument("--title", default="")
    p_remove.add_argument("--external-id", default="")

    p_delete = sub.add_parser("delete-book", allow_abbrev=False)
    p_delete.add_argument("--book-id", default="")
    p_delete.add_argument("--confirm", action="store_true")

    p_restore = sub.add_parser("restore-book")
    p_restore.add_argument("--book-id", default="")
    p_restore.add_argument("--title", default="")
    p_restore.add_argument("--external-id", default="")
    p_restore.add_argument("--all", dest="restore_all", action="store_true")

    p_html = sub.add_parser("standalone-html")
    p_html.add_argument("--fetch-covers", action="store_true")
    p_html.add_argument("--out", default="")

    args = parser.parse_args(argv)
    home_override = args.home.strip() or None

    try:
        if args.cmd == "get":
            payload = _load_payload(home_override, fetch_online=bool(args.fetch_covers))
            sys.stdout.write(json.dumps({"ok": True, "data": payload}, ensure_ascii=False))
            return 0

        if args.cmd == "set-folder":
            paths = get_app_paths(home_override, demo=False)
            prev_cfg = load_app_config(paths)
            prev_dir, _ = _resolve_active_notes_dir(prev_cfg)
            prev_folder = str((prev_cfg.get("exporters") or {}).get("obsidian_folder") or "阅读")
            raw = str(args.vault or "").strip()
            extra_legacy: list[dict[str, Any]] = []
            if raw:
                target = Path(raw).expanduser().resolve()
                if not target.is_dir():
                    sys.stdout.write(
                        json.dumps({"ok": False, "status": 400, "error": f"找不到指定文件夹：{target}"}, ensure_ascii=False)
                    )
                    return 0
                save_app_config(
                    paths,
                    {
                        "exporters": {
                            "obsidian_notes_dir": str(target),
                            "obsidian_vault": str(target),
                            "obsidian_folder": "",
                        }
                    },
                )
                extra_legacy = _inspect_notes_dir_differences(
                    target,
                    legacy_folder_name=prev_folder or "阅读",
                    previous_dir=prev_dir,
                )
            else:
                save_app_config(
                    paths,
                    {
                        "exporters": {
                            "obsidian_notes_dir": "",
                            "obsidian_vault": "",
                            "obsidian_folder": "阅读",
                        }
                    },
                )
            payload = _load_payload(home_override, fetch_online=False, extra_legacy_dirs=extra_legacy)
            sys.stdout.write(json.dumps({"ok": True, "data": payload}, ensure_ascii=False))
            return 0

        if args.cmd == "remove-book":
            res = _handle_remove_book(
                home_override,
                book_id=args.book_id,
                title=args.title,
                external_id=args.external_id,
            )
            sys.stdout.write(json.dumps(res, ensure_ascii=False))
            return 0

        if args.cmd == "delete-book":
            res = _handle_delete_book(home_override, book_id=args.book_id, confirm=args.confirm)
            sys.stdout.write(json.dumps(res, ensure_ascii=False))
            return 0

        if args.cmd == "restore-book":
            res = _handle_restore_book(
                home_override,
                book_id=args.book_id,
                title=args.title,
                external_id=args.external_id,
                restore_all=bool(args.restore_all),
            )
            sys.stdout.write(json.dumps(res, ensure_ascii=False))
            return 0

        if args.cmd == "standalone-html":
            payload = _load_payload(home_override, fetch_online=bool(args.fetch_covers))
            if args.out:
                written = write_gallery_html(payload, Path(args.out))
                sys.stdout.write(
                    json.dumps(
                        {
                            "ok": True,
                            "data": {
                                "output": str(written),
                                "source_mode": payload["source_mode"],
                                "book_count": len(payload["books"]),
                                "comparison_count": len(payload["comparisons"]),
                                "extended_count": len(payload["extended_books"]),
                            },
                        },
                        ensure_ascii=False,
                    )
                )
                return 0
            sys.stdout.write(render_gallery_html(payload))
            return 0
    except Exception as exc:
        sys.stdout.write(json.dumps({"ok": False, "status": 500, "error": str(exc)}, ensure_ascii=False))
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
