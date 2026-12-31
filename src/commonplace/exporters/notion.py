"""Notion 导出器：动态探测标题属性、统一分批切片、断点续传与远端核对防重复。"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .._http import http_get, http_request_json
from ..models import ExportPreview, ExportResult
from .base import (
    extract_research_markdown,
    is_timeout_or_ambiguous_error,
    load_export_checkpoint,
    save_export_checkpoint,
)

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


def _block_plain_text(block: dict[str, Any]) -> str:
    btype = str(block.get("type") or "")
    inner = block.get(btype)
    if not isinstance(inner, dict):
        return ""
    rich = inner.get("rich_text")
    if not isinstance(rich, list):
        return ""
    parts: list[str] = []
    for item in rich:
        if not isinstance(item, dict):
            continue
        if "plain_text" in item and isinstance(item["plain_text"], str):
            parts.append(item["plain_text"])
        else:
            txt = item.get("text")
            if isinstance(txt, dict):
                parts.append(str(txt.get("content") or ""))
    return "".join(parts)


def _block_fingerprint(block: dict[str, Any]) -> str:
    btype = str(block.get("type") or "")
    text = _block_plain_text(block)
    return f"{btype}:{hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]}"


def _batch_digest(blocks: list[dict[str, Any]]) -> str:
    canonical = json.dumps(blocks, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


def _notion_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token.strip()}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }


def detect_notion_title_property(
    database_id: str,
    *,
    token: str,
    timeout: float = 15.0,
) -> tuple[str, bool]:
    """动态查询目标 Notion 数据库 schema，定位 type == 'title' 的实际标题属性名。"""
    clean_db = (database_id or "").strip()
    clean_tok = (token or "").strip()
    if not clean_db or not clean_tok:
        return "Name", False
    try:
        resp = http_get(
            f"{NOTION_API_BASE}/databases/{clean_db}",
            headers=_notion_headers(clean_tok),
            timeout=timeout,
        )
        if resp.status_code != 200:
            return "Name", False
        data = resp.json()
        props = data.get("properties") if isinstance(data, dict) else None
        if isinstance(props, dict):
            for prop_name, prop_def in props.items():
                if isinstance(prop_def, dict) and prop_def.get("type") == "title":
                    return str(prop_name), True
    except Exception:
        pass
    return "Name", False


def _fetch_remote_page_children(
    page_id: str,
    *,
    headers: dict[str, str],
    timeout: float = 20.0,
) -> tuple[list[dict[str, Any]], bool]:
    blocks: list[dict[str, Any]] = []
    cursor: str | None = None
    try:
        for _ in range(50):
            params: dict[str, Any] = {"page_size": 100}
            if cursor:
                params["start_cursor"] = cursor
            resp = http_get(
                f"{NOTION_API_BASE}/blocks/{page_id}/children",
                params=params,
                headers=headers,
                timeout=timeout,
            )
            if resp.status_code != 200:
                return [], False
            data = resp.json()
            results = data.get("results") if isinstance(data, dict) else None
            if not isinstance(results, list):
                return [], False
            blocks.extend(b for b in results if isinstance(b, dict))
            if not data.get("has_more"):
                break
            cursor = str(data.get("next_cursor") or "").strip() or None
            if not cursor:
                break
        return blocks, True
    except Exception:
        return [], False


def _reconcile_remote_batches(
    remote_blocks: list[dict[str, Any]],
    batches: list[list[dict[str, Any]]],
) -> set[int]:
    """按顶层块顺序比对远端页面已有块，确认哪些批次已经完整落盘。"""
    remote_fps = [_block_fingerprint(b) for b in remote_blocks]
    confirmed: set[int] = set()
    offset = 0
    for idx, batch in enumerate(batches):
        batch_fps = [_block_fingerprint(b) for b in batch]
        if not batch_fps:
            confirmed.add(idx)
            continue
        end = offset + len(batch_fps)
        if end <= len(remote_fps) and remote_fps[offset:end] == batch_fps:
            confirmed.add(idx)
            offset = end
        else:
            break
    return confirmed


def _find_existing_pages_by_title(
    database_id: str,
    *,
    title_property: str,
    title_text: str,
    headers: dict[str, str],
    timeout: float = 20.0,
) -> tuple[list[tuple[str, str]], bool]:
    """在建页请求超时结果未知时，按标题检索数据库候选页面列表（按创建时间降序并过滤已归档页）。"""
    try:
        resp = http_request_json(
            "POST",
            f"{NOTION_API_BASE}/databases/{database_id}/query",
            headers=headers,
            payload={
                "filter": {"property": title_property, "title": {"equals": title_text}},
                "sorts": [{"timestamp": "created_time", "direction": "descending"}],
                "page_size": 10,
            },
            timeout=timeout,
        )
        if resp.status_code != 200:
            return [], False
        data = resp.json()
        results = data.get("results") if isinstance(data, dict) else None
        if not isinstance(results, list):
            return [], False
        raw_items = [
            item
            for item in results
            if isinstance(item, dict) and not item.get("archived") and not item.get("in_trash")
        ]
        if any(item.get("created_time") for item in raw_items):
            raw_items.sort(key=lambda item: str(item.get("created_time") or ""), reverse=True)
        pages = [
            (str(item.get("id") or "").strip(), str(item.get("url") or "").strip())
            for item in raw_items
            if str(item.get("id") or "").strip()
        ]
        return pages, True
    except Exception:
        return [], False


def _find_existing_page_by_title(
    database_id: str,
    *,
    title_property: str,
    title_text: str,
    headers: dict[str, str],
    timeout: float = 20.0,
) -> tuple[str, str, bool]:
    """兼容旧调用方：返回首个未归档同名候选页面。"""
    pages, query_ok = _find_existing_pages_by_title(
        database_id,
        title_property=title_property,
        title_text=title_text,
        headers=headers,
        timeout=timeout,
    )
    if pages:
        return pages[0][0], pages[0][1], True
    return "", "", query_ok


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


def build_notion_page_payload(
    book: dict[str, Any],
    *,
    database_id: str,
    title_property: str = "Name",
) -> dict[str, Any]:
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

    research_md = extract_research_markdown(book)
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

    prop_name = (title_property or "").strip() or "Name"
    return {
        "parent": {"database_id": database_id},
        "properties": {
            prop_name: {"title": _rich_text(book["title"])},
        },
        "children": children,
    }


def preview_notion_export(
    book: dict[str, Any],
    *,
    database_id: str = "",
    token: str = "",
    chunk_size: int = NOTION_MAX_BLOCKS_PER_REQUEST,
    title_property: str = "",
) -> ExportPreview:
    effective_chunk = max(1, min(int(chunk_size or NOTION_MAX_BLOCKS_PER_REQUEST), 100))
    resolved_title = (title_property or "").strip() or "Name"
    warnings: list[str] = []
    if not token.strip() or not database_id.strip():
        warnings.append("尚未配置 Notion Token 或数据库 ID；可先在设置页配置后再直接推送，或直接预览结构化区块。")
    elif not title_property.strip():
        detected, ok_detect = detect_notion_title_property(database_id, token=token)
        if ok_detect:
            resolved_title = detected

    payload = build_notion_page_payload(
        book,
        database_id=database_id or "<NOTION_BOOKS_DATABASE_ID>",
        title_property=resolved_title,
    )
    batches = _chunk_notion_blocks(list(payload["children"]), max_top_blocks=effective_chunk)
    total_blocks = len(payload["children"])
    chunk_count = len(batches)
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
    title_property: str = "",
    checkpoint_dir: Path | None = None,
    repo: Any = None,
    force_resend_uncertain: bool = False,
) -> ExportResult:
    clean_token = (token or "").strip()
    clean_db_id = (database_id or "").strip()
    if not clean_token or not clean_db_id:
        return ExportResult(
            ok=False,
            target="notion",
            message="请先在设置页填写 Notion Integration Token 与书库 Database ID。",
        )

    effective_chunk = max(1, min(int(chunk_size or NOTION_MAX_BLOCKS_PER_REQUEST), 100))
    headers = _notion_headers(clean_token)
    scope_key = f"notion:{book['id']}:{clean_db_id}"
    warnings: list[str] = []

    prior_ckpt = load_export_checkpoint(scope_key, repo=repo, checkpoint_dir=checkpoint_dir)
    if prior_ckpt and prior_ckpt.get("status") == "completed":
        prior_ckpt = None

    resolved_title_prop = (title_property or "").strip()
    if not resolved_title_prop:
        if prior_ckpt and str(prior_ckpt.get("title_property") or "").strip():
            resolved_title_prop = str(prior_ckpt["title_property"]).strip()
        else:
            detected, ok_detect = detect_notion_title_property(clean_db_id, token=clean_token)
            resolved_title_prop = detected
            if not ok_detect:
                warnings.append("未能自动读取目标数据库标题列名，已回退使用默认属性名 Name。")

    payload = build_notion_page_payload(book, database_id=clean_db_id, title_property=resolved_title_prop)
    all_children = list(payload.get("children") or [])
    batches = _chunk_notion_blocks(all_children, max_top_blocks=effective_chunk)
    batch_digests = [_batch_digest(batch) for batch in batches]
    content_digest = hashlib.sha256(
        json.dumps({"title_property": resolved_title_prop, "batches": batch_digests}, sort_keys=True).encode("utf-8")
    ).hexdigest()[:24]

    resumed = False
    if prior_ckpt and prior_ckpt.get("content_digest") == content_digest and len(prior_ckpt.get("batches") or []) == len(batches):
        ckpt = prior_ckpt
        resumed = True
    else:
        ckpt = {
            "target": "notion",
            "book_id": str(book["id"]),
            "database_id": clean_db_id,
            "title_property": resolved_title_prop,
            "page_id": "",
            "page_url": "",
            "content_digest": content_digest,
            "total_batches": len(batches),
            "status": "in_progress",
            "batches": [
                {"index": idx, "digest": dg, "block_count": len(batches[idx]), "status": "pending", "error": ""}
                for idx, dg in enumerate(batch_digests)
            ],
        }

    def _persist() -> None:
        save_export_checkpoint(
            scope_key,
            target="notion",
            book_id=str(book["id"]),
            checkpoint=ckpt,
            repo=repo,
            checkpoint_dir=checkpoint_dir,
        )

    page_id = str(ckpt.get("page_id") or "")
    page_url = str(ckpt.get("page_url") or "")
    batch_records: list[dict[str, Any]] = list(ckpt["batches"])

    reconciled_in_step1 = False
    # 1. 若建页请求（第 0 批）上次超时且无 page_id，先查询同名候选页并逐一核对第 0 批块指纹
    if not page_id and batch_records and batch_records[0]["status"] == "uncertain":
        candidates, query_ok = _find_existing_pages_by_title(
            clean_db_id,
            title_property=resolved_title_prop,
            title_text=str(book["title"]),
            headers=headers,
        )
        if not query_ok and not force_resend_uncertain:
            return ExportResult(
                ok=False,
                target="notion",
                message="上次新建 Notion 页面超时，且当前无法查询目标数据库核对是否已建页；为避免重复建页已暂停，请人工核对后再决定是否强制重发。",
                warnings=warnings,
                details={
                    "needs_manual_check": True,
                    "uncertain_batches": [0],
                    "total_batches": len(batches),
                    "title_property": resolved_title_prop,
                },
            )
        if query_ok and candidates:
            candidate_ids = [cid for cid, _ in candidates]
            for cand_id, cand_url in candidates:
                remote_blocks, fetch_ok = _fetch_remote_page_children(cand_id, headers=headers)
                if not fetch_ok:
                    if not force_resend_uncertain:
                        return ExportResult(
                            ok=False,
                            target="notion",
                            message="上次新建 Notion 页面超时，检索到同名候选页但无法读取子块核对内容；为避免污染无关页面已暂停，请人工核对后再决定是否强制重发。",
                            warnings=warnings,
                            details={
                                "needs_manual_check": True,
                                "uncertain_batches": [0],
                                "candidate_page_ids": candidate_ids,
                                "total_batches": len(batches),
                                "title_property": resolved_title_prop,
                            },
                        )
                    continue
                remote_confirmed = _reconcile_remote_batches(remote_blocks, batches)
                if bool(batches[0]) and 0 in remote_confirmed:
                    page_id = cand_id
                    page_url = cand_url
                    ckpt["page_id"] = page_id
                    ckpt["page_url"] = page_url
                    for idx in remote_confirmed:
                        batch_records[idx]["status"] = "confirmed"
                        batch_records[idx]["error"] = ""
                    _persist()
                    reconciled_in_step1 = True
                    break
            if not page_id and not force_resend_uncertain:
                return ExportResult(
                    ok=False,
                    target="notion",
                    message="目标数据库存在同名页面但内容与本次导出第 0 批不一致，已停止追加以防覆盖或污染；确认未重复建页后可传入 force_resend_uncertain=True 重新新建页面。",
                    warnings=warnings,
                    details={
                        "needs_manual_check": True,
                        "uncertain_batches": [0],
                        "candidate_page_ids": candidate_ids,
                        "total_batches": len(batches),
                        "title_property": resolved_title_prop,
                    },
                )

    # 2. 若已有 page_id 且处于续传状态，先核对远端页面现有内容块，识别已到达但未收到回执的批次
    if page_id and resumed and not reconciled_in_step1:
        has_uncertain = any(rec["status"] == "uncertain" for rec in batch_records)
        remote_blocks, fetch_ok = _fetch_remote_page_children(page_id, headers=headers)
        if fetch_ok:
            remote_confirmed = _reconcile_remote_batches(remote_blocks, batches)
            for idx in remote_confirmed:
                batch_records[idx]["status"] = "confirmed"
                batch_records[idx]["error"] = ""
            _persist()
        elif has_uncertain and not force_resend_uncertain:
            uncertain_idxs = [rec["index"] for rec in batch_records if rec["status"] == "uncertain"]
            return ExportResult(
                ok=False,
                target="notion",
                message="上次有批次超时结果未知，且无法读取远端页面块核对进度；为避免重复追加内容已暂停。",
                warnings=warnings,
                details={
                    "page_id": page_id,
                    "needs_manual_check": True,
                    "uncertain_batches": uncertain_idxs,
                    "total_batches": len(batches),
                    "title_property": resolved_title_prop,
                },
            )

    chunks_sent_now = 0
    skipped_confirmed = 0

    # 3. 处理第 0 批（新建页面）
    if not page_id:
        initial_body = {
            "parent": payload["parent"],
            "properties": payload["properties"],
            "children": batches[0],
        }
        _persist()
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
            if not page_id:
                raise RuntimeError("Notion 返回缺少 page_id，无法继续追加内容块。")
            page_url = str(data.get("url") or "")
            ckpt["page_id"] = page_id
            ckpt["page_url"] = page_url
            batch_records[0]["status"] = "confirmed"
            batch_records[0]["error"] = ""
            chunks_sent_now += 1
            _persist()
        except Exception as exc:
            is_uncertain = is_timeout_or_ambiguous_error(exc)
            batch_records[0]["status"] = "uncertain" if is_uncertain else "failed"
            batch_records[0]["error"] = str(exc)
            ckpt["status"] = "uncertain" if is_uncertain else "failed"
            _persist()
            return ExportResult(
                ok=False,
                target="notion",
                message=(
                    f"Notion 新建页面请求超时，服务端可能已写入（重试前会自动核对数据库）：{exc}"
                    if is_uncertain
                    else f"Notion 推送失败（第 1/{len(batches)} 批）：{exc}"
                ),
                warnings=warnings,
                details={
                    "page_id": page_id,
                    "title_property": resolved_title_prop,
                    "total_batches": len(batches),
                    "chunks_sent": chunks_sent_now,
                    "uncertain_batches": [0] if is_uncertain else [],
                    "failed_batch": None if is_uncertain else 0,
                    "needs_manual_check": is_uncertain,
                },
            )
    else:
        if batch_records[0]["status"] == "confirmed":
            skipped_confirmed += 1

    # 4. 逐批补发剩余未确认批次
    for idx in range(1, len(batches)):
        rec = batch_records[idx]
        if rec["status"] == "confirmed":
            skipped_confirmed += 1
            continue
        if rec["status"] == "uncertain" and not force_resend_uncertain:
            # 远端核对未找到该批次且调用方未要求强制重发时，先尝试补发仅当远端核对成功确认未落盘
            remote_blocks, fetch_ok = _fetch_remote_page_children(page_id, headers=headers)
            if not fetch_ok:
                return ExportResult(
                    ok=False,
                    target="notion",
                    message=f"第 {idx + 1}/{len(batches)} 批上次超时且无法核对远端块，已暂停避免重复写入。",
                    warnings=warnings,
                    details={
                        "page_id": page_id,
                        "title_property": resolved_title_prop,
                        "total_batches": len(batches),
                        "uncertain_batches": [idx],
                        "needs_manual_check": True,
                    },
                )
            if idx in _reconcile_remote_batches(remote_blocks, batches):
                rec["status"] = "confirmed"
                rec["error"] = ""
                skipped_confirmed += 1
                _persist()
                continue

        try:
            patch_resp = http_request_json(
                "PATCH",
                f"{NOTION_API_BASE}/blocks/{page_id}/children",
                headers=headers,
                payload={"children": batches[idx]},
                timeout=30.0,
            )
            patch_resp.raise_for_status()
            rec["status"] = "confirmed"
            rec["error"] = ""
            chunks_sent_now += 1
            _persist()
        except Exception as exc:
            is_uncertain = is_timeout_or_ambiguous_error(exc)
            rec["status"] = "uncertain" if is_uncertain else "failed"
            rec["error"] = str(exc)
            ckpt["status"] = "uncertain" if is_uncertain else "failed"
            _persist()
            confirmed_idxs = [r["index"] for r in batch_records if r["status"] == "confirmed"]
            return ExportResult(
                ok=False,
                target="notion",
                message=(
                    f"Notion 第 {idx + 1}/{len(batches)} 批请求超时，送达结果未知；重试时将先核对远端页面现有块再决定是否补发：{exc}"
                    if is_uncertain
                    else f"Notion 推送在第 {idx + 1}/{len(batches)} 批失败（已记录断点，重试将跳过已确认批次）：{exc}"
                ),
                warnings=warnings,
                details={
                    "page_id": page_id,
                    "title_property": resolved_title_prop,
                    "total_batches": len(batches),
                    "chunks_sent": chunks_sent_now,
                    "confirmed_batches": confirmed_idxs,
                    "uncertain_batches": [idx] if is_uncertain else [],
                    "failed_batch": None if is_uncertain else idx,
                    "needs_manual_check": is_uncertain,
                },
            )

    ckpt["status"] = "completed"
    _persist()

    personal_count = sum(
        1 for e in (book.get("evidence") or []) if e.get("kind") != "crowd_highlight"
    )
    return ExportResult(
        ok=True,
        target="notion",
        message=(
            "已从断点续传并完成写入 Notion 书库数据库。"
            if resumed
            else "已成功写入 Notion 书库数据库。"
        ),
        external_urls=[page_url] if page_url else [],
        warnings=warnings,
        details={
            "page_id": page_id,
            "title_property": resolved_title_prop,
            "total_blocks": len(all_children),
            "total_batches": len(batches),
            "chunks_sent": chunks_sent_now,
            "skipped_confirmed_batches": skipped_confirmed,
            "resumed": resumed,
            "evidence_exported": personal_count,
            "checkpoint_status": "completed",
        },
    )
