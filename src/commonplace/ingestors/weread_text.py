"""微信读书 App / 网页端原生复制纯文本笔记解析器（零密钥、10 秒上手通道）。"""

from __future__ import annotations

import re

from ..models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
from .base import parse_flexible_date, stable_hash

THOUGHT_DATE_RE = re.compile(
    r"^[◆•·\-\*]\s*(\d{4}[/\-年]\d{1,2}[/\-月]\d{1,2}[^\n]*?)\s*(?:发表想法|想法|笔记)\s*$"
)
SUMMARY_LINE_RE = re.compile(r"^\d+\s*个笔记$")
REVIEW_HEADER_RE = re.compile(r"^(?:点评|书评)\s*$")
SOURCE_QUOTE_PREFIXES = (">> ", ">>", "> ", "原文：", "原文:")


def parse_weread_text(
    raw_text: str,
    *,
    title_hint: str = "",
    author_hint: str = "",
) -> NormalizedBookPayload:
    """
    解析微信读书原生「导出笔记 → 复制到剪贴板」生成的纯文本。
    兼容三种主流微信读书导出结构：
    1) 书名 / 作者 / N个笔记 / ◆ 章节 / >> 划线 / ◆ 日期发表想法
    2) 章节标题 / ◆ 划线 / 点评：...
    3) 网页端复制的 Markdown 风格块
    """
    lines = [line.rstrip() for line in (raw_text or "").replace("\r\n", "\n").splitlines()]
    non_empty = [(idx, line.strip()) for idx, line in enumerate(lines) if line.strip()]
    if not non_empty:
        raise ValueError("微信读书笔记文本为空。")

    # 提取书名与作者
    title = title_hint.strip()
    author = author_hint.strip()
    cursor = 0

    first_line = non_empty[0][1]
    if not title:
        title = re.sub(r"^[《#*\s]+|[》\s]+$", "", first_line).strip()
        cursor = 1

    if cursor < len(non_empty):
        second = non_empty[cursor][1]
        if not second.startswith(("◆", ">>", ">", "第", "#")) and not SUMMARY_LINE_RE.match(second) and len(second) <= 48:
            if not author:
                author = re.sub(r"^(?:作者[:：\s]*)", "", second).strip()
            cursor += 1

    if cursor < len(non_empty) and SUMMARY_LINE_RE.match(non_empty[cursor][1]):
        cursor += 1

    # 切入正文解析
    start_line_idx = non_empty[cursor][0] if cursor < len(non_empty) else len(lines)
    current_chapter = "未分章节"
    chapters_seen: list[str] = []
    evidence: list[NormalizedEvidence] = []

    i = start_line_idx
    n = len(lines)
    pending_thought_date: str | None = None
    pending_thought_lines: list[str] = []
    in_review_section = False

    def flush_thought(quote_override: str = "") -> None:
        nonlocal pending_thought_date, pending_thought_lines
        thought_body = "\n".join(line for line in pending_thought_lines if line.strip()).strip()
        if thought_body or quote_override:
            kind = "thought"
            uid = f"wrtxt:{stable_hash(title, current_chapter, quote_override[:64], thought_body[:64])}"
            evidence.append(
                NormalizedEvidence(
                    source_uid=uid,
                    kind=kind,
                    chapter_title=current_chapter,
                    quote_text=quote_override.strip(),
                    thought_text=thought_body,
                    created_at=pending_thought_date,
                )
            )
        pending_thought_date = None
        pending_thought_lines = []

    while i < n:
        stripped = lines[i].strip()
        if not stripped or stripped in ("-- 来自微信读书", "—— 来自微信读书"):
            i += 1
            continue

        if REVIEW_HEADER_RE.match(stripped):
            flush_thought()
            in_review_section = True
            current_chapter = "全书点评"
            if current_chapter not in chapters_seen:
                chapters_seen.append(current_chapter)
            i += 1
            continue

        # 模式：◆ 2026/07/10发表想法
        thought_match = THOUGHT_DATE_RE.match(stripped)
        if thought_match:
            flush_thought()
            in_review_section = False
            pending_thought_date = parse_flexible_date(thought_match.group(1))
            i += 1
            continue

        # 模式：◆ 章节标题（紧跟着 >> 或想法，或较短且不含句号）
        if stripped.startswith("◆"):
            flush_thought()
            in_review_section = False
            body = stripped.lstrip("◆").strip()
            # 判断是章节标题还是纯划线（微信读书某些版本直接用 ◆ 标章节、>> 标划线）
            next_non_empty = ""
            for j in range(i + 1, min(n, i + 5)):
                if lines[j].strip():
                    next_non_empty = lines[j].strip()
                    break
            looks_like_chapter = (
                len(body) <= 45
                and not body.endswith(("。", "！", "？", "”", ".", "!", "?"))
                and (
                    next_non_empty.startswith((">>", ">", "◆", "原文"))
                    or re.match(r"^(?:第[一二三四五六七八九十百千\d]+[章节篇回部]|序|前言|导言|引子|后记|跋|附录|Chapter\s+\d+)", body, re.I)
                )
            )
            if looks_like_chapter:
                current_chapter = body
                if current_chapter not in chapters_seen:
                    chapters_seen.append(current_chapter)
            else:
                uid = f"wrtxt:{stable_hash(title, current_chapter, body[:80])}"
                evidence.append(
                    NormalizedEvidence(
                        source_uid=uid,
                        kind="highlight",
                        chapter_title=current_chapter,
                        quote_text=body,
                    )
                )
            i += 1
            continue

        # 模式：>> 原文 / 原文：...
        matched_prefix = next((p for p in SOURCE_QUOTE_PREFIXES if stripped.startswith(p)), None)
        if matched_prefix is not None:
            quote_parts = [stripped[len(matched_prefix) :].strip()]
            j = i + 1
            while j < n:
                nxt = lines[j].strip()
                if not nxt:
                    break
                if nxt.startswith(("◆", ">>", ">", "原文：", "原文:", "想法：", "想法:", "点评：", "点评:")):
                    break
                if THOUGHT_DATE_RE.match(nxt) or REVIEW_HEADER_RE.match(nxt):
                    break
                quote_parts.append(nxt)
                j += 1
            quote_text = "\n".join(part for part in quote_parts if part).strip()

            if pending_thought_lines or pending_thought_date:
                # 微信读书格式中「发表想法」后紧跟「原文：...」
                flush_thought(quote_override=quote_text)
            else:
                uid = f"wrtxt:{stable_hash(title, current_chapter, quote_text[:80])}"
                evidence.append(
                    NormalizedEvidence(
                        source_uid=uid,
                        kind="highlight",
                        chapter_title=current_chapter,
                        quote_text=quote_text,
                    )
                )
            i = j
            continue

        # 模式：想法：... / 点评：...（紧跟在上一条划线后）
        if stripped.startswith(("想法：", "想法:", "笔记：", "笔记:", "点评：", "点评:")):
            note_text = re.sub(r"^(?:想法|笔记|点评)[:：]\s*", "", stripped).strip()
            if evidence and not evidence[-1].thought_text:
                evidence[-1].thought_text = note_text
                evidence[-1].kind = "thought"
            else:
                uid = f"wrtxt:{stable_hash(title, current_chapter, note_text[:80])}"
                evidence.append(
                    NormalizedEvidence(
                        source_uid=uid,
                        kind="thought",
                        chapter_title=current_chapter,
                        quote_text="",
                        thought_text=note_text,
                    )
                )
            i += 1
            continue

        # 如果正在收集「发表想法」正文
        if pending_thought_date is not None:
            pending_thought_lines.append(stripped)
            i += 1
            continue

        # 如果处于全书点评区
        if in_review_section:
            if stripped not in ("认为好看", "认为一般", "认为不行"):
                uid = f"wrtxt:{stable_hash(title, 'review', stripped[:80])}"
                evidence.append(
                    NormalizedEvidence(
                        source_uid=uid,
                        kind="thought",
                        chapter_title="全书点评",
                        quote_text="",
                        thought_text=stripped,
                    )
                )
            i += 1
            continue

        # 兜底：无前缀的明显章节标题行
        if (
            len(stripped) <= 42
            and not stripped.endswith(("。", "！", "？", "”"))
            and re.match(r"^(?:第[一二三四五六七八九十百千\d]+[章节篇回部]|序言?|前言|导言|后记|附录|Chapter\s+\d+)", stripped, re.I)
        ):
            current_chapter = stripped
            if current_chapter not in chapters_seen:
                chapters_seen.append(current_chapter)
            i += 1
            continue

        # 普通段落作为划线收录
        uid = f"wrtxt:{stable_hash(title, current_chapter, stripped[:80])}"
        evidence.append(
            NormalizedEvidence(
                source_uid=uid,
                kind="highlight",
                chapter_title=current_chapter,
                quote_text=stripped,
            )
        )
        i += 1

    flush_thought()

    chapters = [
        NormalizedChapter(chapter_uid=f"wrtxt_ch_{idx}", chapter_idx=idx, title=ch)
        for idx, ch in enumerate(chapters_seen, start=1)
    ]
    return NormalizedBookPayload(
        source_platform="weread_text",
        external_book_id=f"wrtxt:{stable_hash(title, author)}",
        title=title,
        author=author,
        chapters=chapters,
        evidence=evidence,
    )
