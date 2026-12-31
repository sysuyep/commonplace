"""标准 stdio 模型上下文协议（MCP）服务：让外部 AI 工具直接读写本地 Commonplace 书库。"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .. import __version__
from ..config import (
    add_ignored_book,
    get_app_paths,
    load_app_config,
    load_providers_config,
    resolve_notes_dir,
    restore_books,
)
from ..context import (
    align_book_evidence_with_ebook,
    attach_context_snippet,
    build_l1_context_pack,
    identify_ambiguous_highlights,
    record_paper_book_capture,
)
from ..demo import seed_demo_library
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
)
from ..gallery import build_gallery_from_repo, build_gallery_from_vault, write_gallery_html
from ..ingestors import auto_parse_input, read_apple_books_sqlite, sync_book_payloads
from ..sources import resolve_all_book_sources
from ..storage import Database, LibraryRepository
from ..synthesis import (
    generate_annual_checkup,
    get_graph_payload,
    prepare_roundtable_evidence_pack,
    promote_links_to_topic_card,
    run_roundtable,
    scan_cross_book_resonance,
)

MCP_PROTOCOL_VERSION = "2024-11-05"

TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "list_books",
        "description": "列出本地 Commonplace 书库中的所有书籍、来源平台、语境等级（L1–L4）与划线统计。",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "remove_book",
        "description": "可撤销地隐藏指定书目（加入忽略清单，不删除数据库记录与笔记原件），可通过 restore_book 随时恢复。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "book_id": {"type": "string", "description": "本地书库中的书籍 ID"},
                "external_id": {"type": "string", "description": "可选：原平台书籍编号"},
                "title": {"type": "string", "description": "可选：书名"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "restore_book",
        "description": "根据书目编号、来源编号或书名恢复隐藏的书目，也可明确选择恢复全部。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "book_id": {"type": "string"}, "external_id": {"type": "string"},
                "title": {"type": "string"}, "all": {"type": "boolean", "default": False},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "align_book_fulltext",
        "description": "使用用户本地自有电子书（EPUB/PDF/无加密 AZW3）对齐全书个人划线，返回完整匹配率、覆盖率与版本确认状态；匹配率低于 55% 自动拒绝，55%–85% 需显式传 confirmed=true 后才写入 L3 语境，重复执行幂等去重。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "book_id": {"type": "string", "description": "本地书库中的书籍 ID"},
                "ebook_path": {"type": "string", "description": "本地电子书文件绝对路径"},
                "before": {"type": "integer", "default": 2, "description": "每条划线前附带段落数"},
                "after": {"type": "integer", "default": 3, "description": "每条划线后附带段落数"},
                "max_attach": {"type": "integer", "description": "可选：写入语境的条数上限，省略时默认覆盖全部命中划线"},
                "confirmed": {"type": "boolean", "default": False, "description": "当版本处于 55%–85% 部分匹配区间时，传 true 确认写入语境"},
            },
            "required": ["book_id", "ebook_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "patch_book_context",
        "description": "为单条划线补充局部前后文（L2_snippet）或记录单条纸质书拍照/手工摘录语境（L4_photo_voice），只更新该条目的语境来源与覆盖状态，不篡改其余未匹配条目的依据有限状态。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "book_id": {"type": "string", "description": "本地书库中的书籍 ID"},
                "evidence_id": {"type": "string", "description": "可选：关联的具体划线 ID"},
                "snippet_text": {"type": "string", "description": "补充的前后文段落内容"},
                "source_label": {"type": "string", "default": "", "description": "语境来源说明"},
                "context_level": {
                    "type": "string",
                    "enum": ["L2_snippet", "L4_photo_voice"],
                    "default": "L2_snippet",
                },
                "quote_text": {"type": "string", "default": "", "description": "可选：新增纸质书摘录原文（与 snippet_text 配合写入 L4）"},
                "thought_text": {"type": "string", "default": "", "description": "可选：纸质书摘录对应的个人想法"},
                "chapter_title": {"type": "string", "default": "纸质书摘录"},
                "page_location": {"type": "string", "default": ""},
            },
            "required": ["book_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "import_reading_notes",
        "description": "导入多平台阅读笔记与划线（支持微信读书复制文本、Kindle Clippings/HTML/CSV、得到文本/JSON、macOS 本地 Apple Books 只读库、Readwise CSV 与通用摘录）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "raw_text": {"type": "string", "description": "待导入的笔记原文内容（与 file_path、apple_books 三选一）"},
                "file_path": {"type": "string", "description": "待导入的本地笔记文件绝对路径"},
                "apple_books": {"type": "boolean", "description": "设为 true 时在 macOS 上以只读方式自动读取本机 Apple Books 标注"},
                "platform": {
                    "type": "string",
                    "description": "平台标识：auto / weread_text / kindle_clippings / kindle_html / kindle_csv / dedao / apple_books / readwise_csv / universal",
                    "default": "auto",
                },
                "title_hint": {"type": "string", "default": ""},
                "author_hint": {"type": "string", "default": ""},
            },
        },
    },
    {
        "name": "resolve_book_sources",
        "description": "依据书目 ISBN 与清洗后主书名，返回正规书目直链模板、本地电子书库匹配、OPDS 个人书库与公版书开放接口定位结果。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "book_id": {"type": "string", "description": "本地书库中的书籍 ID"},
                "enable_network": {"type": "boolean", "default": True, "description": "是否联网检索维基文库、古登堡计划与 Standard Ebooks"},
            },
            "required": ["book_id"],
        },
    },
    {
        "name": "prepare_book_context",
        "description": "为指定书籍打包完整语境材料，返回全量个人划线与想法（绝不截断）、章节目录、L1–L4 语境说明、已保存主题/延展研究，以及可选的高歧义句子参考清单（不阻塞全书读取）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "book_id": {"type": "string", "description": "本地书库中的书籍 ID"},
                "enable_network": {"type": "boolean", "default": False, "description": "是否同时向 Open Library 补充公开书目主题"},
                "include_ambiguous": {"type": "boolean", "default": True, "description": "可选：是否附带高歧义句子参考清单（默认 true，仅作辅助提示，不阻塞全书读取）"},
            },
            "required": ["book_id"],
        },
    },
    {
        "name": "save_book_synthesis",
        "description": "将外部 AI 整理好的单书整体回顾、跨章节思考主线、延展研究、主题标签与阶段性综合写回本地共享 SQLite 书库，并自动扫描跨书语义共振。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "book_id": {"type": "string"},
                "intro": {
                    "type": "string",
                    "description": "可选：1–2 句客观平实的书目简介（约 50–95 字，用于书架卡片展示，严禁写入个人进度或划线摘录）",
                },
                "overview_markdown": {"type": "string"},
                "conclusion_markdown": {"type": "string"},
                "research_markdown": {"type": "string", "description": "可选：外部延展研究、史实考证或背景脉络补充（Markdown）"},
                "themes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "可选：本书显式归属的主题标签列表（用于主题阅读聚合）",
                },
                "threads": {
                    "type": "array",
                    "description": "可选：未设置 clear_threads=true 时省略不改动现有全部思考主线与跨书关联；传入非空列表时原地更新、新增或移除主线",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "order_no": {"type": "integer"},
                            "title": {"type": "string"},
                            "evidence_ids": {"type": "array", "items": {"type": "string"}},
                            "prose_markdown": {"type": "string"},
                            "open_tension": {"type": "string"},
                        },
                        "required": ["title", "prose_markdown"],
                    },
                },
                "clear_threads": {
                    "type": "boolean",
                    "default": False,
                    "description": "仅当明确需要清空全部已有思考主线时设为 true（可省略 threads 或传入空列表）；默认 false 防止空列表静默清空",
                },
                "remove_thread_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "可选：按主线编号精确删除指定思考主线，其余主线及关联保持不变",
                },
                "scan_cross_links": {"type": "boolean", "default": True},
            },
            "required": ["book_id"],
        },
    },
    {
        "name": "query_cross_book_links",
        "description": "查询本地跨书思想星图（书目、跨书关系边、已晋升常青专题），可选触发重扫或直接晋升常青专题。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "rescan": {"type": "boolean", "default": False},
                "promote_title": {"type": "string", "description": "若提供标题则将对应关联晋升为常青跨书专题"},
                "cross_link_ids": {"type": "array", "items": {"type": "string"}},
                "source_book_ids": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    {
        "name": "prepare_roundtable_evidence",
        "description": "围绕一个现实问题，从 2–4 本书中召回带编号（E-1, E-2...）的真实划线证据包，供外部智能体直接主持多书圆桌，或直接执行并保存已校验引用的圆桌实录。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "需要多书交锋的现实问题"},
                "book_ids": {"type": "array", "items": {"type": "string"}, "minItems": 2},
                "execute": {"type": "boolean", "default": False, "description": "设为 true 时立即运行并保存完整三轮圆桌"},
            },
            "required": ["question", "book_ids"],
        },
    },
    {
        "name": "generate_annual_checkup",
        "description": "基于指定时间范围的书库记录生成《年度阅读思想体检报告》与新年反向书单。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "period_label": {"type": "string", "default": "2026 年度"},
                "date_from": {"type": "string", "default": ""},
                "date_to": {"type": "string", "default": ""},
            },
        },
    },
    {
        "name": "export_reading_artifacts",
        "description": "将单书整理成果预览或写入至 Obsidian（含原生 .canvas 白板）、Notion、flomo、印象笔记 .enex、Word (.docx) 或杂志级离线单页 HTML。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "book_id": {"type": "string"},
                "target": {
                    "type": "string",
                    "enum": ["obsidian", "notion", "flomo", "evernote_enex", "docx", "html_report"],
                },
                "preview_only": {"type": "boolean", "default": False},
                "include_canvas": {"type": "boolean", "default": True},
                "output_dir": {"type": "string", "default": ""},
                "skip_uncertain": {"type": "boolean", "default": False, "description": "flomo 断点续传时跳过上次超时且人工已确认到达的卡片"},
                "resend_uncertain": {"type": "boolean", "default": False, "description": "flomo 断点续传时重发上次超时且人工确认未送达的卡片"},
                "force_resend_uncertain": {"type": "boolean", "default": False, "description": "Notion 远端核对不可用时强制重发不确定批次"},
            },
            "required": ["book_id", "target"],
        },
    },
    {
        "name": "build_reading_gallery",
        "description": "扫描指定 Obsidian / Markdown 阅读文件夹（或本地书库），生成包含书架、主题阅读（含思想脉络）与思辨书单的单文件离线 HTML 阅读馆页面，适配 DeepSeek Harness、WorkBuddy 预览与本地浏览器。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "vault_dir": {
                    "type": "string",
                    "default": "",
                    "description": "可选：Obsidian 或本地 Markdown 阅读笔记文件夹路径；留空时优先读取本地书库",
                },
                "output_path": {
                    "type": "string",
                    "default": "",
                    "description": "可选：单文件 HTML 输出路径，默认写入本地导出目录 reading-gallery.html",
                },
                "fetch_covers": {
                    "type": "boolean",
                    "default": False,
                    "description": "是否联网补全本地尚未缓存的真实出版封面与豆瓣条目直链",
                },
            },
        },
    },
]


class ReadingSynthesisMCPServer:
    """实现 MCP JSON-RPC 2.0 方法分发，与本地 Web 工作台共用同一套数据层。"""

    def __init__(self, *, home_override: str | Path | None = None, demo: bool = False) -> None:
        self.paths = get_app_paths(home_override, demo=demo)
        self.db = Database(self.paths.db_file)
        self.repo = LibraryRepository(self.db)
        if demo and not self.repo.list_books():
            seed_demo_library(self.repo, force_reset=False)

    def handle_request(self, message: dict[str, Any]) -> dict[str, Any] | None:
        req_id = message.get("id")
        method = str(message.get("method") or "")
        params = message.get("params") or {}

        # Notifications without an id do not return responses
        if req_id is None:
            return None

        try:
            if method == "initialize":
                return self._ok(
                    req_id,
                    {
                        "protocolVersion": MCP_PROTOCOL_VERSION,
                        "capabilities": {"tools": {}},
                        "serverInfo": {
                            "name": "commonplace",
                            "version": __version__,
                        },
                    },
                )
            if method == "ping":
                return self._ok(req_id, {})
            if method == "tools/list":
                return self._ok(req_id, {"tools": TOOLS_SPEC})
            if method == "tools/call":
                tool_name = str(params.get("name") or "")
                arguments = params.get("arguments") or {}
                result_obj = self.call_tool(tool_name, arguments)
                return self._ok(
                    req_id,
                    {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result_obj, ensure_ascii=False, indent=2),
                            }
                        ],
                        "isError": False,
                    },
                )
            return self._err(req_id, -32601, f"Method not found: {method}")
        except Exception as exc:
            if method == "tools/call":
                return self._ok(
                    req_id,
                    {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False),
                            }
                        ],
                        "isError": True,
                    },
                )
            return self._err(req_id, -32000, str(exc))

    def call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "list_books":
            return {"ok": True, "books": self.repo.list_visible_books()}

        if name == "remove_book":
            book_id = str(args.get("book_id") or "").strip()
            external_id = str(args.get("external_id") or "").strip()
            title = str(args.get("title") or "").strip()
            if not (book_id or external_id or title):
                raise ValueError("请提供 book_id、external_id 或 title 中的至少一项。")
            author = ""
            if book_id:
                book = self.repo.get_book(book_id)
                if not book:
                    raise ValueError(f"未找到书籍：{book_id}")
                external_id = external_id or str(book.get("external_book_id") or "")
                title = title or str(book.get("title_clean") or book.get("title") or "")
                author = str(book.get("author") or "")
            updated = add_ignored_book(
                self.paths,
                book_id=book_id,
                external_id=external_id,
                title=title,
                author=author,
                source_mode="library",
            )
            return {
                "ok": True,
                "removed": {
                    "book_id": book_id,
                    "external_id": external_id,
                    "title": title,
                    "deleted_from_db": False,
                },
                "ignored_books": updated,
                "available_actions": ["restore_book", "list_books"],
                "message": "已将该书移出可见列表并加入隐藏清单，原数据库记录与笔记文件保留，可随时调用 restore_book 恢复。",
            }

        if name == "restore_book":
            res = restore_books(self.paths, book_id=str(args.get("book_id") or ""),
                                external_id=str(args.get("external_id") or ""),
                                title=str(args.get("title") or ""), restore_all=args.get("all") is True)
            return {**res, "available_actions": ["list_books", "prepare_book_context"]}

        if name == "align_book_fulltext":
            book_id = str(args["book_id"])
            ebook_path = Path(str(args["ebook_path"]))
            max_attach_raw = args.get("max_attach")
            max_attach = int(max_attach_raw) if max_attach_raw is not None else None
            res = align_book_evidence_with_ebook(
                self.repo,
                book_id=book_id,
                ebook_path=ebook_path,
                cache_root=self.paths.book_cache_dir,
                before=int(args.get("before", 2)),
                after=int(args.get("after", 3)),
                max_attach=max_attach,
                confirmed=bool(args.get("confirmed", False)),
            )
            actions = (
                ["align_book_fulltext(confirmed=true)", "patch_book_context"]
                if res.get("requires_confirmation")
                else ["prepare_book_context", "patch_book_context", "save_book_synthesis"]
            )
            return {**res, "available_actions": actions}

        if name == "patch_book_context":
            book_id = str(args["book_id"])
            book = self.repo.get_book(book_id)
            if not book:
                raise ValueError(f"未找到书籍：{book_id}")
            evidence_id = str(args.get("evidence_id") or "").strip() or None
            snippet_text = str(args.get("snippet_text") or "").strip()
            quote_text = str(args.get("quote_text") or "").strip()
            thought_text = str(args.get("thought_text") or "").strip()
            level = str(args.get("context_level") or "L2_snippet")
            source_label = str(args.get("source_label") or "").strip()

            if quote_text and not evidence_id:
                cap = record_paper_book_capture(
                    self.repo,
                    book_id=book_id,
                    quote_text=quote_text,
                    thought_text=thought_text,
                    chapter_title=str(args.get("chapter_title") or "纸质书摘录"),
                    page_location=str(args.get("page_location") or ""),
                    surrounding_context=snippet_text,
                )
                evidence_id = cap.get("evidence_id")
                block = cap.get("context_block")
            else:
                if not snippet_text:
                    raise ValueError("补充语境内容 snippet_text 不能为空。")
                if evidence_id and not any(ev["id"] == evidence_id for ev in (book.get("evidence") or [])):
                    raise ValueError(f"书籍中未找到指定划线：{evidence_id}")
                if level == "L4_photo_voice":
                    block = self.repo.add_context_block(
                        book_id=book_id,
                        evidence_id=evidence_id,
                        context_level="L4_photo_voice",
                        source_label=source_label or "手工补录纸书语境",
                        content_text=snippet_text,
                    )
                else:
                    block = attach_context_snippet(
                        self.repo,
                        book_id=book_id,
                        evidence_id=evidence_id,
                        snippet_text=snippet_text,
                        source_label=source_label or "用户阅读器局部补段",
                    )

            updated = self.repo.get_book(book_id) or book
            ev_item = (
                next((ev for ev in (updated.get("evidence") or []) if ev["id"] == evidence_id), None)
                if evidence_id
                else None
            )
            return {
                "ok": True,
                "book_id": book_id,
                "context_block": block,
                "evidence_item": ev_item,
                "context_coverage": updated.get("context_coverage") or {},
                "available_actions": ["prepare_book_context", "align_book_fulltext", "save_book_synthesis"],
            }

        if name == "import_reading_notes":
            if args.get("apple_books"):
                payloads = read_apple_books_sqlite()
            elif args.get("file_path"):
                src = Path(str(args["file_path"])).expanduser().resolve()
                raw_text = src.read_text(encoding="utf-8-sig")
                payloads = auto_parse_input(
                    raw_text,
                    platform=str(args.get("platform") or "auto"),
                    filename=src.name,
                    title_hint=str(args.get("title_hint") or ""),
                    author_hint=str(args.get("author_hint") or ""),
                )
            else:
                raw_text = str(args.get("raw_text") or "")
                payloads = auto_parse_input(
                    raw_text,
                    platform=str(args.get("platform") or "auto"),
                    title_hint=str(args.get("title_hint") or ""),
                    author_hint=str(args.get("author_hint") or ""),
                )
            result = sync_book_payloads(self.repo, payloads)
            if result["imported_count"] and len(self.repo.list_visible_books()) >= 2:
                scan_cross_book_resonance(self.repo, llm_config=None)
            return result

        if name == "resolve_book_sources":
            book_id = str(args["book_id"])
            book = self.repo.get_book(book_id)
            if not book:
                raise ValueError(f"未找到书籍：{book_id}")
            resolved = resolve_all_book_sources(
                book,
                load_providers_config(self.paths),
                enable_network=bool(args.get("enable_network", True)),
            )
            return {"ok": True, **resolved}

        if name == "prepare_book_context":
            book_id = str(args["book_id"])
            book = self.repo.get_book(book_id)
            if not book:
                raise ValueError(f"未找到书籍：{book_id}")
            l1_pack = build_l1_context_pack(
                self.repo,
                book_id,
                enable_network=bool(args.get("enable_network", False)),
            )
            include_ambiguous = bool(args.get("include_ambiguous", True))
            ambiguous = (
                identify_ambiguous_highlights(self.repo, book_id, limit=4)
                if include_ambiguous
                else []
            )
            all_evidence = [
                {
                    "id": ev["id"],
                    "chapter_title": ev["chapter_title"],
                    "quote_text": ev["quote_text"],
                    "thought_text": ev["thought_text"],
                    "has_context": bool(ev.get("has_context")),
                    "context_status": str(ev.get("context_status") or "limited_evidence"),
                    "context_sources": list(ev.get("context_sources") or []),
                    "limited_evidence": bool(ev.get("limited_evidence", True)),
                    "basis_note": str(ev.get("basis_note") or ""),
                }
                for ev in (book.get("evidence") or [])
            ]
            return {
                "ok": True,
                "book_id": book_id,
                "title": book["title"],
                "author": book["author"],
                "context_level": book["context_level"],
                "context_coverage": book.get("context_coverage") or l1_pack.get("context_coverage") or {},
                "themes": book.get("themes") or [],
                "research_markdown": book.get("research_markdown") or "",
                "chapters": [ch.get("title") or "" for ch in (book.get("chapters") or [])],
                "l1_markdown": l1_pack["markdown"],
                "ambiguous_highlights": ambiguous,
                "context_blocks": book.get("context_blocks") or [],
                "evidence_count": len(all_evidence),
                "evidence": all_evidence,
                "available_actions": ["align_book_fulltext", "patch_book_context", "save_book_synthesis"],
            }

        if name == "save_book_synthesis":
            book_id = str(args["book_id"])
            existing_book = self.repo.get_book(book_id)
            if not existing_book:
                raise ValueError(f"未找到书籍：{book_id}")
            raw_themes = args.get("themes")
            raw_intro = str(args.get("intro") or "").strip()
            if raw_intro:
                self.repo.update_book_fields(book_id, intro=raw_intro)

            remove_ids = args.get("remove_thread_ids")
            deleted_thread_ids: list[str] = []
            if isinstance(remove_ids, list) and remove_ids:
                deleted_thread_ids = self.repo.delete_threads_by_ids(book_id, remove_ids)

            raw_threads = args.get("threads")
            clear_threads = bool(args.get("clear_threads", False))
            threads_arg: list[dict[str, Any]] | None = list(raw_threads) if isinstance(raw_threads, list) else None
            threads_preserved = False
            warning_msg = ""
            if threads_arg is not None and len(threads_arg) == 0 and not clear_threads and existing_book.get("threads"):
                threads_preserved = True
                warning_msg = "传入空主线列表且未设置 clear_threads=true，已保留原有思考主线与跨书关联。"

            saved_threads = self.repo.replace_threads(
                book_id,
                threads_arg,
                overview_markdown=args.get("overview_markdown"),
                conclusion_markdown=args.get("conclusion_markdown"),
                research_markdown=args.get("research_markdown"),
                themes=list(raw_themes) if isinstance(raw_themes, list) else None,
                clear_threads=clear_threads,
            )
            updated_book = self.repo.get_book(book_id) or {}
            scan_res = None
            if args.get("scan_cross_links", True) and len(self.repo.list_books()) >= 2:
                scan_res = scan_cross_book_resonance(self.repo, llm_config=None)
            payload: dict[str, Any] = {
                "ok": True,
                "book_id": book_id,
                "thread_count": len(saved_threads),
                "thread_ids": [t["id"] for t in saved_threads],
                "themes": updated_book.get("themes") or [],
                "has_research_markdown": bool(updated_book.get("research_markdown")),
                "cross_links_scanned": scan_res["scanned_candidates"] if scan_res else 0,
            }
            if deleted_thread_ids:
                payload["deleted_thread_ids"] = deleted_thread_ids
            if threads_preserved:
                payload["threads_preserved"] = True
                payload["warning"] = warning_msg
            return payload

        if name == "query_cross_book_links":
            if args.get("promote_title"):
                card = promote_links_to_topic_card(
                    self.repo,
                    title=str(args["promote_title"]),
                    cross_link_ids=list(args.get("cross_link_ids") or []),
                    source_book_ids=list(args.get("source_book_ids") or []),
                )
                return {"ok": True, "promoted_topic_card": card, "graph": get_graph_payload(self.repo)}
            if args.get("rescan"):
                res = scan_cross_book_resonance(self.repo, llm_config=None)
                return {"ok": True, "scanned_candidates": res["scanned_candidates"], "graph": res["graph"]}
            return {"ok": True, "graph": get_graph_payload(self.repo)}

        if name == "prepare_roundtable_evidence":
            question = str(args["question"])
            book_ids = list(args["book_ids"])
            if args.get("execute"):
                rt = run_roundtable(
                    self.repo,
                    question=question,
                    book_ids=book_ids,
                    llm_config=load_app_config(self.paths).get("llm"),
                )
                return {"ok": True, "roundtable": rt}
            pack = prepare_roundtable_evidence_pack(self.repo, question=question, book_ids=book_ids)
            return {"ok": True, "evidence_pack": pack}

        if name == "generate_annual_checkup":
            saved = generate_annual_checkup(
                self.repo,
                period_label=str(args.get("period_label") or "2026 年度"),
                date_from=str(args.get("date_from") or ""),
                date_to=str(args.get("date_to") or ""),
                llm_config=load_app_config(self.paths).get("llm"),
                providers_doc=load_providers_config(self.paths),
            )
            return {"ok": True, "checkup": saved}

        if name == "export_reading_artifacts":
            book_id = str(args["book_id"])
            book = self.repo.get_book(book_id)
            if not book:
                raise ValueError(f"未找到书籍：{book_id}")
            target = str(args["target"]).lower()
            preview_only = bool(args.get("preview_only", False))
            include_canvas = bool(args.get("include_canvas", True))
            full_cfg = load_app_config(self.paths)
            cfg = full_cfg.get("exporters") or {}
            topics = self.repo.list_topic_cards()
            needed_ids = {
                bid
                for t in topics
                if book["id"] in (t.get("source_book_ids") or [])
                for bid in (t.get("source_book_ids") or [])
            }
            all_books = [
                book if b["id"] == book["id"] else (self.repo.get_book(b["id"]) or b if b["id"] in needed_ids else b)
                for b in self.repo.list_books()
            ]
            cross_links = self.repo.list_cross_links()
            out_dir = Path(str(args["output_dir"])).expanduser() if args.get("output_dir") else self.paths.exports_dir

            if preview_only:
                if target == "obsidian":
                    resolution = resolve_notes_dir(
                        full_cfg,
                        vault_override=str(args.get("output_dir") or "").strip() or None,
                    )
                    prev = preview_obsidian_export(
                        book,
                        vault_path=str(resolution.notes_dir or ""),
                        folder_name=resolution.relative_folder,
                        notes_dir=resolution.notes_dir,
                        topics=topics,
                        all_books=all_books,
                        cross_links=cross_links,
                        include_canvas=include_canvas,
                    )
                elif target == "notion":
                    prev = preview_notion_export(
                        book,
                        database_id=str(cfg.get("notion_books_db_id") or ""),
                        token=str(cfg.get("notion_token") or ""),
                    )
                elif target == "flomo":
                    prev = preview_flomo_export(book, webhook_url=str(cfg.get("flomo_webhook_url") or ""))
                elif target == "evernote_enex":
                    prev = preview_enex_export(book)
                elif target == "docx":
                    prev = preview_docx_export(book)
                else:
                    prev = preview_html_export(book, topics=topics)
                return {"ok": True, "preview": asdict(prev)}

            if target == "obsidian":
                resolution = resolve_notes_dir(
                    full_cfg,
                    vault_override=str(args.get("output_dir") or "").strip() or None,
                    fallback_dir=out_dir / "obsidian",
                )
                res = execute_obsidian_export(
                    book,
                    notes_dir=resolution.notes_dir,
                    canvas_folder=resolution.relative_folder,
                    topics=topics,
                    all_books=all_books,
                    cross_links=cross_links,
                    include_canvas=include_canvas,
                )
            elif target == "notion":
                res = execute_notion_export(
                    book,
                    token=str(cfg.get("notion_token") or ""),
                    database_id=str(cfg.get("notion_books_db_id") or ""),
                    repo=self.repo,
                    force_resend_uncertain=bool(args.get("force_resend_uncertain", False)),
                )
            elif target == "flomo":
                res = execute_flomo_export(
                    book,
                    webhook_url=str(cfg.get("flomo_webhook_url") or ""),
                    fallback_dir=out_dir / "flomo",
                    repo=self.repo,
                    skip_uncertain=bool(args.get("skip_uncertain", False)),
                    resend_uncertain=bool(args.get("resend_uncertain", False)),
                )
            elif target == "evernote_enex":
                res = execute_enex_export(book, output_dir=out_dir / "enex")
            elif target == "docx":
                res = export_book_to_docx(book, output_dir=out_dir / "word")
            else:
                res = execute_html_export(book, output_dir=out_dir / "html", topics=topics)
            return {"ok": res.ok, "result": asdict(res)}

        if name == "build_reading_gallery":
            cache_dir = self.paths.home / "cache" / "covers"
            fetch_covers = bool(args.get("fetch_covers", False))
            ignored_books = load_app_config(self.paths).get("ignored_books")
            vault_raw = str(args.get("vault_dir") or "").strip()
            if vault_raw:
                payload = build_gallery_from_vault(
                    Path(vault_raw),
                    cache_dir=cache_dir,
                    fetch_online=fetch_covers,
                    ignored_books=ignored_books,
                )
            else:
                payload = build_gallery_from_repo(
                    self.repo,
                    cache_dir=cache_dir,
                    fetch_online=fetch_covers,
                    source_label="本地书库",
                    ignored_books=ignored_books,
                )
            out_raw = str(args.get("output_path") or "").strip()
            out_file = (
                Path(out_raw).expanduser().resolve()
                if out_raw
                else (self.paths.exports_dir / "reading-gallery.html")
            )
            written = write_gallery_html(payload, out_file)
            return {
                "ok": True,
                "output": str(written),
                "source_mode": payload["source_mode"],
                "book_count": len(payload["books"]),
                "comparison_count": len(payload["comparisons"]),
                "extended_count": len(payload["extended_books"]),
            }

        raise ValueError(f"未知的 MCP 工具：{name}")

    @staticmethod
    def _ok(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    @staticmethod
    def _err(req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def run_stdio_mcp_server(*, home_override: str | Path | None = None, demo: bool = False) -> None:
    """运行标准 newline-delimited JSON-RPC 2.0 MCP stdio 服务。"""
    server = ReadingSynthesisMCPServer(home_override=home_override, demo=demo)
    stdin = sys.stdin
    stdout = sys.stdout

    for raw_line in stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError as exc:
            err_resp = server._err(None, -32700, f"Parse error: {exc}")
            stdout.write(json.dumps(err_resp, ensure_ascii=False) + "\n")
            stdout.flush()
            continue

        if not isinstance(msg, dict):
            continue
        response = server.handle_request(msg)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()
