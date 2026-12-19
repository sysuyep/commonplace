"""Notion 导出器：构建按章节分组的原生折叠块与数据库属性，并通过官方 REST API 分批写入。"""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from .._http import http_request_json
from ..models import ExportPreview, ExportResult

NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
NOTION_MAX_BLOCKS_PER_REQUEST = 90
NOTION_MAX_TOTAL_BLOCKS_PER_REQUEST = 800
NOTION_MAX_TOGGLE_CHILDREN = 80


def _count_block_tree(block: dict[str, Any]) -> int:
    btype = str(block.get("type") or "")
    nested = (block.get(btype) or {}).get("children") if isinstance(block.get(btype), dict) else None
    if isinstance(nested, list):
        return 1 + sum(_count_block_tree(child) for child in nested)
    return 1


def _chunk_notion_blocks(
    blocks: list[dict[str, Any]],
    *,
    max_top_blocks: int = NOTION_MAX_BLOCKS_PER_REQUEST,
    max_total_blocks: int = NOTION_MAX_TOTAL_BLOCKS_PER_REQUEST,
) -> list[list[dict[str, Any]]]:
    """按顶层块数（<=90）与单请求总嵌套块数双上限安全切分 Notion 块批次。"""
    if not blocks:
        return [[]]
    chunks: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    current_total = 0
    for block in blocks:
        weight = _count_block_tree(block)
        if current and (
            len(current) >= max_top_blocks or current_total + weight > max_total_blocks
        ):
            chunks.append(current)
            current = []
            current_total = 0
        current.append(block)
        current_total += weight
    if current:
        chunks.append(current)
    return chunks


def _rich_text(text: str) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    raw = str(text or "")
    for start in range(0, len(raw), 1800):
        chunks.append({"type": "text", "text": {"content": raw[start : start + 1800]}})
    return chunks or [{"type": "text", "text": {"content": ""}}]


def _build_chapter_toggle_blocks(book: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """将全部个人划线按章节分组为原生 toggle 折叠块；单章超长时按 <=80 条自动分块，永不静默丢弃。"""
    personal_ev = [e for e in (book.get("evidence") or []) if e.get("kind") != "crowd_highlight"]
    if not personal_ev:
        return [], 0

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    chapter_order: list[str] = []
    for ch in book.get("chapters") or []:
        title = str(ch.get("title") or "").strip()
        if title and title not in chapter_order:
            chapter_order.append(title)
    for item in personal_ev:
        ch = str(item.get("chapter_title") or "未分章节").strip() or "未分章节"
        if ch not in chapter_order:
            chapter_order.append(ch)
        grouped[ch].append(item)

    blocks: list[dict[str, Any]] = [
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": _rich_text(f"原文索引（共 {len(personal_ev)} 条）")},
        }
    ]
    for ch in chapter_order:
        items = grouped.get(ch) or []
        if not items:
            continue
        total_in_ch = len(items)
        for start in range(0, total_in_ch, NOTION_MAX_TOGGLE_CHILDREN):
            chunk = items[start : start + NOTION_MAX_TOGGLE_CHILDREN]
            toggle_children: list[dict[str, Any]] = []
            for item in chunk:
                line = str(item.get("quote_text") or "").strip()
                if item.get("thought_text"):
                    thought = str(item["thought_text"]).strip()
                    line = f"{line}｜想法：{thought}" if line else f"想法：{thought}"
                toggle_children.append(
                    {
                        "object": "block",
                        "type": "bulleted_list_item",
                        "bulleted_list_item": {"rich_text": _rich_text(line)},
                    }
                )
            if total_in_ch <= NOTION_MAX_TOGGLE_CHILDREN:
                label = f"{ch}（{total_in_ch} 条）"
            else:
                end = min(start + len(chunk), total_in_ch)
                label = f"{ch}（第 {start + 1}–{end} 条 / 共 {total_in_ch} 条）"
            blocks.append(
                {
                    "object": "block",
                    "type": "toggle",
                    "toggle": {
                        "rich_text": _rich_text(label),
                        "children": toggle_children,
                    },
                }
            )
    return blocks, len(personal_ev)


def build_notion_page_payload(book: dict[str, Any], *, database_id: str) -> dict[str, Any]:
    """将单书整理成果构建为符合 Notion REST API 规范的完整页面载荷（按章节折叠原文，不截断块与划线）。"""
    children: list[dict[str, Any]] = []
    evidence_by_id = {e["id"]: e for e in (book.get("evidence") or [])}

    children.append({"object": "block", "type": "heading_2", "heading_2": {"rich_text": _rich_text("全书回顾")}})
    overview = str(book.get("overview_markdown") or f"已收录《{book['title']}》的个人阅读划线与思考。")
    for para in [p.strip() for p in overview.split("\n\n") if p.strip()]:
        children.append({"object": "block", "type": "paragraph", "paragraph": {"rich_text": _rich_text(para)}})

    threads = book.get("threads") or []
    if threads:
        children.append({"object": "block", "type": "heading_2", "heading_2": {"rich_text": _rich_text("重点内容与思考")}})
        for t in threads:
            heading = f"{int(t.get('order_no') or 1):02d}. {t['title']}"
            children.append({"object": "block", "type": "heading_3", "heading_3": {"rich_text": _rich_text(heading)}})
            for ev_id in t.get("evidence_ids") or []:
                ev = evidence_by_id.get(ev_id)
                if ev and ev.get("quote_text"):
                    label = f"{ev['quote_text']}（{ev.get('chapter_title') or '原文'}）"
                    children.append({"object": "block", "type": "quote", "quote": {"rich_text": _rich_text(label)}})
            if t.get("prose_markdown"):
                for para in [p.strip() for p in str(t["prose_markdown"]).split("\n\n") if p.strip()]:
                    children.append({"object": "block", "type": "paragraph", "paragraph": {"rich_text": _rich_text(para)}})

    research_md = str(
        book.get("research_markdown")
        or (book.get("metadata") or {}).get("research_markdown")
        or ""
    ).strip()
    if research_md:
        children.append({"object": "block", "type": "heading_2", "heading_2": {"rich_text": _rich_text("延展研究")}})
        for para in [p.strip() for p in research_md.split("\n\n") if p.strip()]:
            children.append({"object": "block", "type": "paragraph", "paragraph": {"rich_text": _rich_text(para)}})

    if book.get("conclusion_markdown"):
        children.append({"object": "block", "type": "heading_2", "heading_2": {"rich_text": _rich_text("当前综合")}})
        for para in [p.strip() for p in str(book["conclusion_markdown"]).split("\n\n") if p.strip()]:
            children.append({"object": "block", "type": "paragraph", "paragraph": {"rich_text": _rich_text(para)}})

    toggle_blocks, _ = _build_chapter_toggle_blocks(book)
    children.extend(toggle_blocks)

    return {
        "parent": {"database_id": database_id},
        "properties": {
            "Name": {"title": _rich_text(book["title"])},
        },
        "children": children,
    }


def preview_notion_export(book: dict[str, Any], *, database_id: str = "", token: str = "") -> ExportPreview:
    payload = build_notion_page_payload(book, database_id=database_id or "<NOTION_BOOKS_DATABASE_ID>")
    warnings: list[str] = []
    if not token.strip() or not database_id.strip():
        warnings.append("尚未配置 Notion Token 或数据库 ID；可先在设置页配置后再直接推送，或直接预览结构化区块。")
    total_blocks = len(payload["children"])
    chunk_count = max(1, (total_blocks + NOTION_MAX_BLOCKS_PER_REQUEST - 1) // NOTION_MAX_BLOCKS_PER_REQUEST)
    return ExportPreview(
        target="notion",
        title=f"Notion 数据库导出预览：《{book['title']}》",
        summary=f"生成 {total_blocks} 个 Notion 内容块（按章节折叠原文索引，写入时分 {chunk_count} 批提交）",
        files=[
            {
                "path": f"notion-{book['id']}.json",
                "kind": "json",
                "content": json.dumps(payload, ensure_ascii=False, indent=2),
            }
        ],
        warnings=warnings,
    )


def execute_notion_export(
    book: dict[str, Any],
    *,
    token: str,
    database_id: str,
    chunk_size: int = NOTION_MAX_BLOCKS_PER_REQUEST,
) -> ExportResult:
    if not (token or "").strip() or not (database_id or "").strip():
        return ExportResult(
            ok=False,
            target="notion",
            message="请先在设置页填写 Notion Integration Token 与书库 Database ID。",
        )
    effective_chunk = max(1, min(int(chunk_size or NOTION_MAX_BLOCKS_PER_REQUEST), 100))
    payload = build_notion_page_payload(book, database_id=database_id.strip())
    all_children = list(payload.get("children") or [])
    batches = _chunk_notion_blocks(all_children, max_top_blocks=effective_chunk)
    first_chunk = batches[0]
    overflow_batches = batches[1:]

    initial_body = {
        "parent": payload["parent"],
        "properties": payload["properties"],
        "children": first_chunk,
    }
    headers = {
        "Authorization": f"Bearer {token.strip()}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }
    chunks_sent = 1
    try:
        resp = http_request_json(
            "POST",
            f"{NOTION_API_BASE}/pages",
            headers=headers,
            payload=initial_body,
            timeout=30.0,
        )
        resp.raise_for_status()
        data = resp.json()
        page_id = str(data.get("id") or "")
        if overflow_batches:
            if not page_id:
                raise RuntimeError("Notion 返回缺少 page_id，无法追加后续内容块。")
            for batch in overflow_batches:
                patch_resp = http_request_json(
                    "PATCH",
                    f"{NOTION_API_BASE}/blocks/{page_id}/children",
                    headers=headers,
                    payload={"children": batch},
                    timeout=30.0,
                )
                patch_resp.raise_for_status()
                chunks_sent += 1
    except Exception as exc:
        return ExportResult(ok=False, target="notion", message=f"Notion 推送失败：{exc}")

    personal_count = sum(
        1 for e in (book.get("evidence") or []) if e.get("kind") != "crowd_highlight"
    )
    page_url = str(data.get("url") or "")
    return ExportResult(
        ok=True,
        target="notion",
        message="已成功写入 Notion 书库数据库。",
        external_urls=[page_url] if page_url else [],
        details={
            "page_id": page_id,
            "total_blocks": len(all_children),
            "chunks_sent": chunks_sent,
            "evidence_exported": personal_count,
        },
    )
