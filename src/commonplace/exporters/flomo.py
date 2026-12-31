"""flomo（浮墨笔记）导出器：提炼精炼原子卡片、保留延展研究提示，支持断点续传防重复推送。"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from .._http import http_request_json
from ..models import ExportPreview, ExportResult
from .base import (
    extract_research_markdown,
    is_timeout_or_ambiguous_error,
    load_export_checkpoint,
    safe_filename,
    save_export_checkpoint,
)

FLOMO_RESEARCH_FULL_LIMIT = 280


def _clean_tag(text: str) -> str:
    cleaned = re.sub(r"[^\w\u4e00-\u9fff]+", "", (text or "").strip())
    return cleaned[:20] or "阅读"


def _memo_digest(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:20]


def _build_research_memo(book: dict[str, Any], book_tag: str, research_md: str) -> str:
    clean = re.sub(r"\n{3,}", "\n\n", research_md.strip())
    if len(clean) <= FLOMO_RESEARCH_FULL_LIMIT:
        return f"【《{book['title']}》延展研究】\n{clean}\n\n{book_tag} #延展研究"
    excerpt = clean[:220].rstrip() + "…"
    return (
        f"【《{book['title']}》延展研究摘要】\n{excerpt}\n\n"
        "完整延展研究篇幅较长，请前往 Obsidian 笔记或 Commonplace 书斋看板单书详情页查看完整版。\n\n"
        f"{book_tag} #延展研究"
    )


def build_flomo_memos(book: dict[str, Any], *, max_cards: int = 5) -> list[str]:
    """将单书综合成果提炼为贴合 flomo 回顾习惯的短卡片列表（每条附双层标签，确保延展研究不被静默丢弃）。"""
    effective_max = max(1, int(max_cards or 5))
    book_tag = f"#阅读/{_clean_tag(book.get('title_clean') or book['title'])}"
    memos: list[str] = []

    threads = book.get("threads") or []
    conclusion = str(book.get("conclusion_markdown") or "").strip()
    research_md = extract_research_markdown(book)

    reserved_slots = (1 if conclusion else 0) + (1 if research_md else 0)
    thread_limit = max(0, effective_max - reserved_slots) if threads else 0
    if threads and thread_limit == 0 and effective_max >= 2:
        thread_limit = 1

    for thread in threads[:thread_limit]:
        title = str(thread.get("title") or "").strip()
        prose = str(thread.get("prose_markdown") or "").strip()
        first_para = prose.split("\n\n")[0].strip() if prose else ""
        if len(first_para) > 260:
            first_para = first_para[:257].rstrip() + "…"
        lines = [f"【{title}】", first_para]
        if thread.get("open_tension"):
            lines.append(f"仍需追问：{thread['open_tension']}")
        lines.append(f"\n{book_tag} #思考主线")
        memos.append("\n".join(line for line in lines if line))

    if research_md:
        memos.append(_build_research_memo(book, book_tag, research_md))

    if conclusion and len(memos) < effective_max:
        summary = conclusion
        if len(summary) > 320:
            summary = summary[:317].rstrip() + "…"
        memos.append(f"【《{book['title']}》阶段性综合】\n{summary}\n\n{book_tag} #阶段总结")

    if not memos:
        for ev in (book.get("evidence") or [])[:effective_max]:
            if not ev.get("quote_text"):
                continue
            body = f"「{ev['quote_text']}」"
            if ev.get("thought_text"):
                body += f"\n\n我的想法：{ev['thought_text']}"
            body += f"\n\n{book_tag}"
            memos.append(body)

    return memos[:effective_max]


def preview_flomo_export(book: dict[str, Any], *, webhook_url: str = "") -> ExportPreview:
    memos = build_flomo_memos(book)
    warnings: list[str] = []
    if not (webhook_url or "").strip():
        warnings.append("未配置 flomo PRO Webhook，执行导出将生成可直接复制粘贴的精炼卡片文本文件。")
    return ExportPreview(
        target="flomo",
        title=f"flomo 精炼卡片预览：《{book['title']}》",
        summary=f"共提炼 {len(memos)} 条短卡片（含 #阅读/书名 标签）",
        files=[
            {
                "path": f"flomo-{safe_filename(book['title'])}.txt",
                "kind": "text",
                "content": "\n\n====================\n\n".join(memos) + "\n",
            }
        ],
        warnings=warnings,
    )


def execute_flomo_export(
    book: dict[str, Any],
    *,
    webhook_url: str,
    fallback_dir: Path,
    checkpoint_dir: Path | None = None,
    repo: Any = None,
    skip_uncertain: bool = False,
    resend_uncertain: bool = False,
) -> ExportResult:
    memos = build_flomo_memos(book)
    if not memos:
        return ExportResult(ok=False, target="flomo", message="当前书籍尚无可供提炼的卡片内容。")

    hook = (webhook_url or "").strip()
    if hook:
        effective_ckpt_dir = checkpoint_dir if checkpoint_dir is not None else (
            None if repo is not None else (fallback_dir / ".export_checkpoints")
        )
        hook_hash = hashlib.sha256(hook.encode("utf-8")).hexdigest()[:12]
        scope_key = f"flomo:{book['id']}:{hook_hash}"

        prior = load_export_checkpoint(scope_key, repo=repo, checkpoint_dir=effective_ckpt_dir)
        if prior and prior.get("status") == "completed":
            prior = None

        prior_by_digest: dict[str, str] = {}
        if prior and isinstance(prior.get("items"), list):
            for entry in prior["items"]:
                if isinstance(entry, dict) and entry.get("digest"):
                    prior_by_digest[str(entry["digest"])] = str(entry.get("status") or "pending")

        items: list[dict[str, Any]] = []
        for idx, memo in enumerate(memos):
            dg = _memo_digest(memo)
            prev_status = prior_by_digest.get(dg, "pending")
            items.append(
                {
                    "index": idx,
                    "digest": dg,
                    "preview": memo.splitlines()[0][:60],
                    "status": prev_status if prev_status in {"confirmed", "uncertain", "failed"} else "pending",
                    "error": "",
                }
            )

        ckpt: dict[str, Any] = {
            "target": "flomo",
            "book_id": str(book["id"]),
            "webhook_hash": hook_hash,
            "status": "in_progress",
            "items": items,
        }

        def _persist() -> None:
            save_export_checkpoint(
                scope_key,
                target="flomo",
                book_id=str(book["id"]),
                checkpoint=ckpt,
                repo=repo,
                checkpoint_dir=effective_ckpt_dir,
            )

        sent_now = 0
        skipped_confirmed = 0
        skipped_uncertain_by_user = 0

        for idx, memo in enumerate(memos):
            rec = items[idx]
            if rec["status"] == "confirmed":
                skipped_confirmed += 1
                continue

            if rec["status"] == "uncertain":
                if skip_uncertain:
                    rec["status"] = "confirmed"
                    rec["error"] = ""
                    skipped_uncertain_by_user += 1
                    _persist()
                    continue
                if not resend_uncertain:
                    ckpt["status"] = "uncertain"
                    _persist()
                    uncertain_list = [r for r in items if r["status"] == "uncertain"]
                    return ExportResult(
                        ok=False,
                        target="flomo",
                        message=(
                            f"第 {idx + 1}/{len(memos)} 条卡片上次请求超时，送达结果未知，已暂停发送以避免重复卡片。"
                            "请先在 flomo 中人工核对是否已收到该卡片：若已收到请传 skip_uncertain=True 续传剩余卡片；"
                            "若确认未收到请传 resend_uncertain=True 重新发送。"
                        ),
                        warnings=["检测到上次发送超时的不确定卡片，已阻止静默重复发送。"],
                        details={
                            "needs_manual_check": True,
                            "uncertain_items": uncertain_list,
                            "sent_count": sent_now,
                            "skipped_confirmed_count": skipped_confirmed,
                            "total_count": len(memos),
                        },
                    )

            try:
                resp = http_request_json("POST", hook, payload={"content": memo}, timeout=20.0)
                resp.raise_for_status()
                rec["status"] = "confirmed"
                rec["error"] = ""
                sent_now += 1
                _persist()
            except Exception as exc:
                is_uncertain = is_timeout_or_ambiguous_error(exc)
                rec["status"] = "uncertain" if is_uncertain else "failed"
                rec["error"] = str(exc)
                ckpt["status"] = "uncertain" if is_uncertain else "failed"
                _persist()
                confirmed_total = sum(1 for r in items if r["status"] == "confirmed")
                if is_uncertain:
                    return ExportResult(
                        ok=False,
                        target="flomo",
                        message=(
                            f"第 {idx + 1}/{len(memos)} 条卡片发送超时，服务端可能已接收但未收到回执；"
                            "请先在 flomo 中人工核对，再决定跳过或重发。"
                        ),
                        warnings=["请求超时导致送达状态未知，已记录断点并停止后续发送。"],
                        details={
                            "needs_manual_check": True,
                            "uncertain_items": [rec],
                            "sent_count": sent_now,
                            "confirmed_count": confirmed_total,
                            "skipped_confirmed_count": skipped_confirmed,
                            "total_count": len(memos),
                        },
                    )
                return ExportResult(
                    ok=False,
                    target="flomo",
                    message=f"已确认发送 {confirmed_total}/{len(memos)} 条后发生错误（已记录断点，重试将跳过已送达条目）：{exc}",
                    details={
                        "failed_index": idx,
                        "failed_digest": rec["digest"],
                        "sent_count": sent_now,
                        "confirmed_count": confirmed_total,
                        "skipped_confirmed_count": skipped_confirmed,
                        "total_count": len(memos),
                    },
                )

        ckpt["status"] = "completed"
        _persist()
        return ExportResult(
            ok=True,
            target="flomo",
            message=(
                f"已通过 flomo Webhook 续传补发 {sent_now} 条卡片（跳过已确认 {skipped_confirmed} 条）。"
                if (skipped_confirmed or skipped_uncertain_by_user)
                else f"已通过 flomo Webhook 成功推送 {sent_now} 条精炼阅读卡片。"
            ),
            details={
                "sent_count": sent_now,
                "skipped_confirmed_count": skipped_confirmed,
                "skipped_uncertain_count": skipped_uncertain_by_user,
                "total_count": len(memos),
                "checkpoint_status": "completed",
            },
        )

    fallback_dir.mkdir(parents=True, exist_ok=True)
    out_file = fallback_dir / f"flomo-{safe_filename(book['title'])}.txt"
    out_file.write_text("\n\n====================\n\n".join(memos) + "\n", encoding="utf-8")
    return ExportResult(
        ok=True,
        target="flomo",
        message=f"未配置 Webhook，已导出 {len(memos)} 条卡片至本地文本文件，方便复制粘贴入 flomo。",
        written_paths=[str(out_file)],
    )
