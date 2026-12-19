"""DeepSeek Harness 插件后端桥接脚本：直接复用 commonplace.gallery 模块读写阅读目录与生成离线页。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# 允许在源码目录或已安装环境中直接导入 commonplace
REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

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
        found = repo.get_book(bid)
        if found:
            return found
    if not (eid or title_key):
        return None
    for summary in repo.list_books():
        s_eid = str(summary.get("external_book_id") or "").strip()
        s_title = normalize_ignored_title(str(summary.get("title_clean") or summary.get("title") or "")).casefold()
        if (eid and s_eid == eid) or (title_key and s_title == title_key):
            return repo.get_book(summary["id"])
    return None


def _load_payload(home_override: str | None, *, fetch_online: bool = False) -> dict[str, Any]:
    paths = get_app_paths(home_override, demo=False)
    cache_dir = paths.home / "cache" / "covers"
    cfg = load_app_config(paths)
    ignored_books = normalize_ignored_books(cfg.get("ignored_books"))
    vault_raw = str((cfg.get("exporters") or {}).get("obsidian_vault") or "").strip()

    if vault_raw:
        vault_path = Path(vault_raw).expanduser().resolve()
        if vault_path.is_dir():
            payload = build_gallery_from_vault(
                vault_path,
                cache_dir=cache_dir,
                fetch_online=fetch_online,
                ignored_books=ignored_books,
            )
            return {**payload, "demo_mode": False}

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
        return {**payload, "demo_mode": False}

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
    return {**payload, "demo_mode": True}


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
    vault_raw = str((cfg.get("exporters") or {}).get("obsidian_vault") or "").strip()

    if vault_raw:
        vault_path = Path(vault_raw).expanduser().resolve()
        if vault_path.is_dir():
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
                "deleted_from_db": True,
            }
            add_ignored_book(
                paths,
                external_id=removed_info["external_id"],
                title=removed_info["title"],
                book_id=removed_info["book_id"],
                author=removed_info["author"],
                source_mode="library",
            )
            repo.delete_book(found["id"])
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
    vault_raw = str((cfg.get("exporters") or {}).get("obsidian_vault") or "").strip()
    has_vault = bool(vault_raw and Path(vault_raw).expanduser().resolve().is_dir())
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

    if in_demo_mode:
        demo_paths = get_app_paths(home_override, demo=True)
        if restore_all:
            clear_ignored_books(demo_paths)
        else:
            remove_ignored_book(
                demo_paths,
                external_id=external_id,
                title=title,
                book_id=book_id,
            )
        if demo_paths.db_file.is_file():
            demo_repo = LibraryRepository(Database(demo_paths.db_file))
            if len(demo_repo.list_books()) < 5:
                seed_demo_library(demo_repo, force_reset=True)
    else:
        if restore_all:
            clear_ignored_books(paths)
        else:
            remove_ignored_book(
                paths,
                external_id=external_id,
                title=title,
                book_id=book_id,
            )

    payload = _load_payload(home_override, fetch_online=False)
    return {"ok": True, "data": payload}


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
            raw = str(args.vault or "").strip()
            if raw:
                target = Path(raw).expanduser().resolve()
                if not target.is_dir():
                    sys.stdout.write(
                        json.dumps({"ok": False, "status": 400, "error": f"找不到指定文件夹：{target}"}, ensure_ascii=False)
                    )
                    return 0
                save_app_config(paths, {"exporters": {"obsidian_vault": str(target)}})
            else:
                save_app_config(paths, {"exporters": {"obsidian_vault": ""}})
            payload = _load_payload(home_override, fetch_online=False)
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
