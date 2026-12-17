"""L2 按需局部补段引擎：识别最易断章取义的 2–4 条关键划线，并挂载用户补充段落。"""

from __future__ import annotations

from typing import Any

from ..storage.repository import LibraryRepository


def identify_ambiguous_highlights(
    repo: LibraryRepository,
    book_id: str,
    *,
    limit: int = 4,
    min_score: float = 0.25,
) -> list[dict[str, Any]]:
    """找出当前书籍中缺乏上下文、最容易引起理解偏差的关键划线。"""
    book = repo.get_book(book_id)
    if not book:
        raise ValueError(f"未找到书籍：{book_id}")

    patched_ids = {
        str(block.get("evidence_id"))
        for block in (book.get("context_blocks") or [])
        if block.get("evidence_id")
    }
    candidates: list[dict[str, Any]] = []
    for item in book.get("evidence") or []:
        if item["id"] in patched_ids:
            continue
        score = float(item.get("ambiguity_score") or 0.0)
        if score >= min_score:
            reasons: list[str] = []
            quote = item.get("quote_text", "")
            if len(quote) < 24:
                reasons.append("摘录偏短，缺少论证前提")
            if any(quote.startswith(p) for p in ("它", "这", "那", "其", "前者", "后者", "上述", "因此", "但是", "然而")):
                reasons.append("句首含指代或转折词，强烈依赖前文")
            if not reasons:
                reasons.append("建议补充前后 1–2 段以核对适用边界")
            candidates.append(
                {
                    "evidence_id": item["id"],
                    "chapter_title": item.get("chapter_title") or "未分章节",
                    "quote_text": quote,
                    "thought_text": item.get("thought_text", ""),
                    "ambiguity_score": score,
                    "reason": "；".join(reasons),
                }
            )
    candidates.sort(key=lambda x: x["ambiguity_score"], reverse=True)
    return candidates[:limit]


def attach_context_snippet(
    repo: LibraryRepository,
    *,
    book_id: str,
    snippet_text: str,
    evidence_id: str | None = None,
    source_label: str = "用户阅读器局部补段",
) -> dict[str, Any]:
    """挂载用户从正版阅读器复制或截图识别的局部前后文，并将书籍升级为 L2 语境。"""
    clean = (snippet_text or "").strip()
    if not clean:
        raise ValueError("补充上下文内容不能为空。")
    return repo.add_context_block(
        book_id=book_id,
        evidence_id=evidence_id,
        context_level="L2_snippet",
        source_label=source_label,
        content_text=clean,
    )
