"""flomo（浮墨笔记）导出器：提炼 3–5 条精悍原子卡片，支持 PRO Webhook 推送与本地复制包。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import httpx

from ..models import ExportPreview, ExportResult
from .base import safe_filename


def _clean_tag(text: str) -> str:
    cleaned = re.sub(r"[^\w\u4e00-\u9fff]+", "", (text or "").strip())
    return cleaned[:20] or "阅读"


def build_flomo_memos(book: dict[str, Any], *, max_cards: int = 5) -> list[str]:
    """将单书综合成果提炼为贴合 flomo 回顾习惯的短卡片列表（每条附双层标签）。"""
    book_tag = f"#阅读/{_clean_tag(book.get('title_clean') or book['title'])}"
    memos: list[str] = []

    threads = book.get("threads") or []
    for thread in threads[: max_cards - 1]:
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

    if book.get("conclusion_markdown"):
        summary = str(book["conclusion_markdown"]).strip()
        if len(summary) > 320:
            summary = summary[:317].rstrip() + "…"
        memos.append(f"【《{book['title']}》阶段性综合】\n{summary}\n\n{book_tag} #阶段总结")

    if not memos:
        for ev in (book.get("evidence") or [])[:max_cards]:
            if not ev.get("quote_text"):
                continue
            body = f"「{ev['quote_text']}」"
            if ev.get("thought_text"):
                body += f"\n\n我的想法：{ev['thought_text']}"
            body += f"\n\n{book_tag}"
            memos.append(body)

    return memos[:max_cards]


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


def execute_flomo_export(book: dict[str, Any], *, webhook_url: str, fallback_dir: Path) -> ExportResult:
    memos = build_flomo_memos(book)
    if not memos:
        return ExportResult(ok=False, target="flomo", message="当前书籍尚无可供提炼的卡片内容。")

    hook = (webhook_url or "").strip()
    if hook:
        sent = 0
        try:
            with httpx.Client(timeout=20.0) as client:
                for memo in memos:
                    resp = client.post(hook, json={"content": memo})
                    resp.raise_for_status()
                    sent += 1
        except Exception as exc:
            return ExportResult(ok=False, target="flomo", message=f"已发送 {sent}/{len(memos)} 条后发生错误：{exc}")
        return ExportResult(
            ok=True,
            target="flomo",
            message=f"已通过 flomo Webhook 成功推送 {sent} 条精炼阅读卡片。",
            details={"sent_count": sent},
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
