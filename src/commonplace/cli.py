"""Commonplace 统一命令行入口（serve / import / resolve / roundtable / checkup / export / mcp）。"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import webbrowser
from dataclasses import asdict
from pathlib import Path

import uvicorn

from . import __version__
from .config import get_app_paths, load_app_config, load_providers_config, resolve_notes_dir, restore_books
from .demo import seed_demo_library
from .exporters import (
    execute_enex_export,
    execute_flomo_export,
    execute_html_export,
    execute_notion_export,
    execute_obsidian_export,
    export_book_to_docx,
)
from .gallery import build_gallery_from_repo, build_gallery_from_vault, write_gallery_html
from .ingestors import auto_parse_input, read_apple_books_sqlite, sync_book_payloads
from .server import create_app
from .sources import resolve_all_book_sources
from .storage import Database, LibraryRepository
from .synthesis import generate_annual_checkup, run_roundtable


def _open_browser_later(url: str) -> None:
    time.sleep(0.9)
    try:
        webbrowser.open(url)
    except Exception:
        pass


def cmd_serve(args: argparse.Namespace) -> int:
    app = create_app(home_override=args.home, demo=args.demo, vault_dir=getattr(args, "vault", None))
    url = f"http://{args.host}:{args.port}"
    print(f"书斋 · Commonplace {__version__} 已启动：{url}")
    if getattr(args, "vault", None):
        print(f"正在读取笔记文件夹：{Path(args.vault).expanduser().resolve()}")
    elif args.demo:
        print("当前为示例书房模式（含 5 部真实封面书目、2 篇主题对读与 3 册思辨书单）。")
    if not args.no_browser:
        threading.Thread(target=_open_browser_later, args=(url,), daemon=True).start()
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


def cmd_gallery(args: argparse.Namespace) -> int:
    paths = get_app_paths(args.home, demo=args.demo)
    cache_dir = paths.home / "cache" / "covers"
    ignored_books = load_app_config(paths).get("ignored_books")
    vault_arg = getattr(args, "vault", "") or ""
    if vault_arg:
        payload = build_gallery_from_vault(
            Path(vault_arg),
            cache_dir=cache_dir,
            fetch_online=bool(getattr(args, "fetch_covers", False)),
            ignored_books=ignored_books,
        )
    else:
        repo = LibraryRepository(Database(paths.db_file))
        if args.demo and not repo.list_books():
            seed_demo_library(repo)
        payload = build_gallery_from_repo(
            repo,
            cache_dir=cache_dir,
            fetch_online=bool(getattr(args, "fetch_covers", False)),
            source_label="示例书房" if args.demo else "本地书库",
            ignored_books=ignored_books,
        )
    out_file = (
        Path(args.out).expanduser().resolve()
        if args.out
        else (paths.exports_dir / "reading-gallery.html")
    )
    written = write_gallery_html(payload, out_file)
    print(
        json.dumps(
            {
                "ok": True,
                "output": str(written),
                "source_mode": payload["source_mode"],
                "book_count": len(payload["books"]),
                "comparison_count": len(payload["comparisons"]),
                "extended_count": len(payload["extended_books"]),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    paths = get_app_paths(args.home, demo=args.demo)
    repo = LibraryRepository(Database(paths.db_file))
    if args.apple_books:
        payloads = read_apple_books_sqlite()
    else:
        src = Path(args.file).expanduser().resolve()
        raw_text = src.read_text(encoding="utf-8-sig")
        payloads = auto_parse_input(
            raw_text,
            platform=args.platform,
            filename=src.name,
            title_hint=args.title or "",
            author_hint=args.author or "",
        )
    result = sync_book_payloads(repo, payloads)
    result["imported"] = result.pop("results")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    paths = get_app_paths(args.home, demo=args.demo)
    try:
        result = restore_books(paths, book_id=args.book_id, external_id=args.external_id,
                               title=args.title, restore_all=args.all)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    paths = get_app_paths(args.home, demo=args.demo)
    repo = LibraryRepository(Database(paths.db_file))
    book = repo.get_book(args.book_id)
    if not book:
        print(json.dumps({"ok": False, "error": f"未找到书籍：{args.book_id}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    res = resolve_all_book_sources(book, load_providers_config(paths), enable_network=not args.offline)
    print(json.dumps({"ok": True, **res}, ensure_ascii=False, indent=2))
    return 0


def cmd_roundtable(args: argparse.Namespace) -> int:
    paths = get_app_paths(args.home, demo=args.demo)
    repo = LibraryRepository(Database(paths.db_file))
    if args.demo and not repo.list_books():
        seed_demo_library(repo)
    book_ids = [b.strip() for b in args.books.split(",") if b.strip()]
    saved = run_roundtable(repo, question=args.question, book_ids=book_ids, llm_config=load_app_config(paths).get("llm"))
    print(json.dumps({"ok": True, "roundtable": saved}, ensure_ascii=False, indent=2))
    return 0


def cmd_checkup(args: argparse.Namespace) -> int:
    paths = get_app_paths(args.home, demo=args.demo)
    repo = LibraryRepository(Database(paths.db_file))
    if args.demo and not repo.list_books():
        seed_demo_library(repo)
    saved = generate_annual_checkup(
        repo,
        period_label=args.period,
        date_from=args.date_from or "",
        date_to=args.date_to or "",
        llm_config=load_app_config(paths).get("llm"),
        providers_doc=load_providers_config(paths),
    )
    print(json.dumps({"ok": True, "checkup": saved}, ensure_ascii=False, indent=2))
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    paths = get_app_paths(args.home, demo=args.demo)
    repo = LibraryRepository(Database(paths.db_file))
    book = repo.get_book(args.book_id)
    if not book:
        print(json.dumps({"ok": False, "error": f"未找到书籍：{args.book_id}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    full_cfg = load_app_config(paths)
    cfg = full_cfg.get("exporters") or {}
    out = Path(args.out).expanduser() if args.out else paths.exports_dir
    topics = repo.list_topic_cards()
    target = args.target.lower()
    if target == "obsidian":
        resolution = resolve_notes_dir(
            full_cfg,
            vault_override=args.out.strip() if args.out else None,
            fallback_dir=paths.exports_dir / "obsidian",
        )
        needed_ids = {
            bid
            for t in topics
            if book["id"] in (t.get("source_book_ids") or [])
            for bid in (t.get("source_book_ids") or [])
        }
        all_books = [
            book if b["id"] == book["id"] else (repo.get_book(b["id"]) or b if b["id"] in needed_ids else b)
            for b in repo.list_books()
        ]
        res = execute_obsidian_export(
            book,
            notes_dir=resolution.notes_dir,
            canvas_folder=resolution.relative_folder,
            topics=topics,
            all_books=all_books,
            cross_links=repo.list_cross_links(),
        )
    elif target == "notion":
        res = execute_notion_export(book, token=str(cfg.get("notion_token") or ""), database_id=str(cfg.get("notion_books_db_id") or ""))
    elif target == "flomo":
        res = execute_flomo_export(book, webhook_url=str(cfg.get("flomo_webhook_url") or ""), fallback_dir=out)
    elif target == "evernote_enex":
        res = execute_enex_export(book, output_dir=out)
    elif target == "docx":
        res = export_book_to_docx(book, output_dir=out)
    elif target == "html_report":
        res = execute_html_export(book, output_dir=out, topics=topics)
    else:
        print(json.dumps({"ok": False, "error": f"不支持的导出目标：{args.target}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(asdict(res), ensure_ascii=False, indent=2))
    return 0 if res.ok else 1


def cmd_mcp(args: argparse.Namespace) -> int:
    from .mcp_server.server import run_stdio_mcp_server

    run_stdio_mcp_server(home_override=args.home, demo=args.demo)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="commonplace", description="Commonplace 个人阅读思考与思想体检引擎")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--home", help="覆盖默认私有数据目录（默认 ~/.commonplace）")
    parser.add_argument("--demo", action="store_true", help="启用开箱演示模式（内置 5 部跨书对照示例书）")

    sub = parser.add_subparsers(dest="command")

    p_serve = sub.add_parser("serve", help="启动本地人文阅读馆 Web 服务")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8765)
    p_serve.add_argument("--vault", default="", help="指定 Obsidian / Markdown 阅读笔记文件夹，启动后自动提取展示")
    p_serve.add_argument("--no-browser", action="store_true", help="启动后不自动打开系统浏览器")
    p_serve.set_defaults(func=cmd_serve)

    p_gal = sub.add_parser("gallery", help="扫描 Obsidian 文件夹或书库，生成单文件离线阅读馆 HTML（适配 WorkBuddy / Codex / 本地预览）")
    p_gal.add_argument("--vault", default="", help="指定 Obsidian / Markdown 阅读笔记文件夹")
    p_gal.add_argument("--out", default="", help="输出 HTML 文件路径（默认写入导出目录 reading-gallery.html）")
    p_gal.add_argument("--fetch-covers", action="store_true", help="联网补全本地未缓存的真实出版封面与豆瓣条目直链")
    p_gal.set_defaults(func=cmd_gallery)

    p_imp = sub.add_parser("import", help="导入微信读书文本 / Kindle / 得到 / Apple Books 笔记")
    p_imp.add_argument("file", nargs="?", help="待导入的笔记文件路径")
    p_imp.add_argument("--platform", default="auto")
    p_imp.add_argument("--title", default="")
    p_imp.add_argument("--author", default="")
    p_imp.add_argument("--apple-books", action="store_true", help="在 macOS 上只读导入 Apple Books 全部标注")
    p_imp.set_defaults(func=cmd_import)

    restore = sub.add_parser("restore", help="恢复已隐藏的书目")
    target = restore.add_mutually_exclusive_group(required=True)
    target.add_argument("--book-id", default="")
    target.add_argument("--external-id", default="")
    target.add_argument("--title", default="")
    target.add_argument("--all", action="store_true", help="恢复全部隐藏书目")
    restore.set_defaults(func=cmd_restore)

    p_res = sub.add_parser("resolve", help="按 ISBN 与清洗书名生成书目跳转链接与公版/自有库定位结果")
    p_res.add_argument("book_id")
    p_res.add_argument("--offline", action="store_true")
    p_res.set_defaults(func=cmd_resolve)

    p_rt = sub.add_parser("roundtable", help="围绕现实问题发起多书圆桌对话")
    p_rt.add_argument("--question", required=True)
    p_rt.add_argument("--books", required=True, help="逗号分隔的 book_id 列表（至少 2 本）")
    p_rt.set_defaults(func=cmd_roundtable)

    p_chk = sub.add_parser("checkup", help="生成年度阅读思想体检与新年反向书单")
    p_chk.add_argument("--period", default="2026 年度")
    p_chk.add_argument("--from", dest="date_from", default="")
    p_chk.add_argument("--to", dest="date_to", default="")
    p_chk.set_defaults(func=cmd_checkup)

    p_exp = sub.add_parser("export", help="将单书成果导出至 Obsidian / Notion / flomo / ENEX / Word / HTML")
    p_exp.add_argument("book_id")
    p_exp.add_argument("--target", required=True, choices=["obsidian", "notion", "flomo", "evernote_enex", "docx", "html_report"])
    p_exp.add_argument("--out", default="")
    p_exp.set_defaults(func=cmd_export)

    p_mcp = sub.add_parser("mcp", help="启动标准 stdio 模型上下文协议（MCP）服务")
    p_mcp.set_defaults(func=cmd_mcp)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 0
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
